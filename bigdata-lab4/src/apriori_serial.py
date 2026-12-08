#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Apriori 频繁项集挖掘与关联规则生成的串行（单机）实现。"""

import argparse
import itertools
import json
import math
import os
import time
from collections import Counter


def load_transactions(path):
    transactions = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            transactions.append(frozenset(x for x in line.split(",") if x))
    return transactions


def apriori_gen(prev_level, k):
    """由频繁 (k-1)-项集连接生成候选 k-项集，并做子集剪枝。"""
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


def count_support(transactions, candidates):
    counts = Counter()
    for txn in transactions:
        for cand in candidates:
            if all(item in txn for item in cand):
                counts[cand] += 1
    return counts


def mine_frequent_itemsets(transactions, min_count):
    n = len(transactions)
    item_counts = Counter(item for txn in transactions for item in txn)
    level = sorted((item,) for item, cnt in item_counts.items() if cnt >= min_count)
    levels = {1: level}
    all_frequent = {itemset: item_counts[itemset[0]] for itemset in level}

    k = 2
    while level:
        candidates = apriori_gen(level, k)
        if not candidates:
            break
        counts = count_support(transactions, candidates)
        level = sorted(c for c in candidates if counts[c] >= min_count)
        for c in level:
            all_frequent[c] = counts[c]
        levels[k] = level
        k += 1

    print(f"事务数={n}, 最小支持度计数={min_count}")
    for k in sorted(levels):
        print(f"  频繁 {k}-项集: {len(levels[k])} 个")
    return all_frequent, levels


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
    parser = argparse.ArgumentParser(description="串行 Apriori 算法")
    parser.add_argument("--input", default="data/transactions.txt")
    parser.add_argument("--output-dir", default="results")
    parser.add_argument("--min-support", type=float, default=0.04,
                        help="最小支持度（占事务总数的比例）")
    parser.add_argument("--min-confidence", type=float, default=0.80,
                        help="最小置信度")
    args = parser.parse_args()

    start = time.time()
    os.makedirs(args.output_dir, exist_ok=True)
    transactions = load_transactions(args.input)
    min_count = math.ceil(args.min_support * len(transactions))

    frequent_itemsets, levels = mine_frequent_itemsets(transactions, min_count)
    rules = generate_rules(frequent_itemsets, args.min_confidence)

    itemsets_path = os.path.join(args.output_dir, "serial_itemsets.txt")
    rules_path = os.path.join(args.output_dir, "serial_rules.txt")
    write_itemsets(itemsets_path, frequent_itemsets)
    write_rules(rules_path, rules)

    elapsed = time.time() - start
    summary = {
        "implementation": "serial",
        "transactions": len(transactions),
        "distinct_items": len({i for t in transactions for i in t}),
        "min_support": args.min_support,
        "min_count": min_count,
        "min_confidence": args.min_confidence,
        "frequent_itemsets": len(frequent_itemsets),
        "rules": len(rules),
        "level_counts": {str(k): len(v) for k, v in levels.items()},
        "runtime_sec": round(elapsed, 3),
        "itemsets_file": itemsets_path,
        "rules_file": rules_path,
    }
    summary_path = os.path.join(args.output_dir, "serial_summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"频繁项集总数: {len(frequent_itemsets)}")
    print(f"关联规则总数: {len(rules)}")
    print(f"串行运行时间: {elapsed:.3f} s")
    print(f"结果已写入: {itemsets_path}, {rules_path}")


if __name__ == "__main__":
    main()
