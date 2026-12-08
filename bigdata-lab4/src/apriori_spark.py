#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""基于 Spark RDD 的并行 Apriori 频繁项集挖掘与关联规则生成。

并行策略：候选生成在 Driver 端完成（与串行 Apriori 一致），支持度计数
通过广播候选集 + mapPartitions 在各分区并行统计，再用 reduceByKey 汇总，
因此最终支持度为整数，结果与串行实现严格一致。
"""

import argparse
import itertools
import json
import math
import os
import time
from operator import add

from pyspark import SparkConf, SparkContext


def parse_line(line):
    line = line.strip()
    if not line:
        return None
    return frozenset(x for x in line.split(",") if x)


def apriori_gen(prev_level, k):
    """由频繁 (k-1)-项集生成候选 k-项集（与串行实现相同的连接与剪枝规则）。"""
    prev_list = sorted(prev_level)
    prev_set = set(prev_list)
    candidates = set()
    prefix_len = k - 2

    for i in range(len(prev_list)):
        a = prev_list[i]
        for j in range(i + 1, len(prev_list)):
            b = prev_list[j]
            if a[:prefix_len] != b[:prefix_len]:
                if a[:prefix_len] < b[:prefix_len]:
                    break
                continue
            cand = a + (b[-1],)
            if all(cand[:p] + cand[p + 1:] in prev_set for p in range(k)):
                candidates.add(cand)
    return sorted(candidates)


def count_partition(iterator, candidates):
    """在每个分区内统计候选集的支持度（局部计数）。"""
    for txn in iterator:
        for cand in candidates:
            if all(item in txn for item in cand):
                yield cand, 1


def generate_rules(frequent_itemsets, min_conf):
    rules = []
    for itemset in sorted(frequent_itemsets, key=lambda x: (len(x), x)):
        support = frequent_itemsets[itemset]
        for r in range(1, len(itemset)):
            for antecedent in itertools.combinations(itemset, r):
                confidence = support / frequent_itemsets[antecedent]
                if confidence + 1e-12 >= min_conf:
                    consequent = tuple(i for i in itemset if i not in antecedent)
                    rules.append((antecedent, consequent, support, confidence))
    rules.sort(key=lambda x: (x[0], x[1]))
    return rules


def write_itemsets(path, frequent_itemsets):
    with open(path, "w", encoding="utf-8") as f:
        for itemset in sorted(frequent_itemsets, key=lambda x: (len(x), x)):
            f.write(f"{frequent_itemsets[itemset]}\t{','.join(itemset)}\n")


def write_rules(path, rules):
    with open(path, "w", encoding="utf-8") as f:
        for antecedent, consequent, support, confidence in rules:
            f.write(
                f"{support}\t{confidence:.6f}\t"
                f"{','.join(antecedent)} => {','.join(consequent)}\n"
            )


def main():
    parser = argparse.ArgumentParser(description="Spark 并行 Apriori 算法")
    parser.add_argument("--input", default="data/transactions.txt")
    parser.add_argument("--output-dir", default="results")
    parser.add_argument("--min-support", type=float, default=0.04)
    parser.add_argument("--min-confidence", type=float, default=0.80)
    parser.add_argument("--partitions", type=int, default=4)
    args = parser.parse_args()

    start = time.time()
    os.makedirs(args.output_dir, exist_ok=True)

    conf = SparkConf().setAppName("AprioriSpark")
    sc = SparkContext(conf=conf)
    sc.setLogLevel("WARN")

    transactions = (
        sc.textFile(args.input)
        .map(parse_line)
        .filter(lambda t: t is not None and len(t) > 0)
        .repartition(args.partitions)
        .cache()
    )

    n = transactions.count()
    min_count = math.ceil(args.min_support * n)
    print(f"事务数={n}, 最小支持度计数={min_count}, 分区数={transactions.getNumPartitions()}")
    print(f"Spark master={sc.master}")

    # 第 1 层：直接统计单项支持度
    item_counts = (
        transactions.flatMap(lambda t: ((item, 1) for item in t))
        .reduceByKey(add)
        .filter(lambda kv: kv[1] >= min_count)
        .collect()
    )
    level = sorted((item,) for item, _ in item_counts)
    frequent_itemsets = {(item,): cnt for item, cnt in item_counts}
    levels = {1: level}
    print(f"  频繁 1-项集: {len(level)} 个")

    # 第 k 层：广播候选集，各分区并行计数，reduceByKey 汇总整数支持度
    k = 2
    while level:
        candidates = apriori_gen(level, k)
        if not candidates:
            break
        broadcast_candidates = sc.broadcast(candidates)

        counts = (
            transactions.mapPartitions(
                lambda it: count_partition(it, broadcast_candidates.value)
            )
            .reduceByKey(add)
            .filter(lambda kv: kv[1] >= min_count)
            .collect()
        )
        counts = dict(counts)
        level = sorted(counts)
        for c in level:
            frequent_itemsets[c] = counts[c]
        levels[k] = level
        broadcast_candidates.unpersist()
        print(f"  频繁 {k}-项集: {len(level)} 个")
        k += 1

    rules = generate_rules(frequent_itemsets, args.min_confidence)

    itemsets_path = os.path.join(args.output_dir, "spark_itemsets.txt")
    rules_path = os.path.join(args.output_dir, "spark_rules.txt")
    write_itemsets(itemsets_path, frequent_itemsets)
    write_rules(rules_path, rules)

    elapsed = time.time() - start
    summary = {
        "implementation": "spark",
        "master": sc.master,
        "app_id": sc.applicationId,
        "partitions": transactions.getNumPartitions(),
        "transactions": n,
        "distinct_items": len({i for t in transactions.collect() for i in t}),
        "min_support": args.min_support,
        "min_count": min_count,
        "min_confidence": args.min_confidence,
        "frequent_itemsets": len(frequent_itemsets),
        "rules": len(rules),
        "level_counts": {str(kk): len(v) for kk, v in levels.items()},
        "runtime_sec": round(elapsed, 3),
        "itemsets_file": itemsets_path,
        "rules_file": rules_path,
    }
    summary_path = os.path.join(args.output_dir, "spark_summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"频繁项集总数: {len(frequent_itemsets)}")
    print(f"关联规则总数: {len(rules)}")
    print(f"并行运行时间: {elapsed:.3f} s")
    print(f"结果已写入: {itemsets_path}, {rules_path}")

    transactions.unpersist()
    sc.stop()


if __name__ == "__main__":
    main()
