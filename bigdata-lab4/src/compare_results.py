#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""逐字节比较串行与 Spark 并行 Apriori 的输出，并生成对比报告。"""

import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(ROOT, "results")


def file_info(path):
    with open(path, "rb") as f:
        data = f.read()
    return hashlib.md5(data).hexdigest(), data.count(b"\n")


def main():
    pairs = [
        ("频繁项集", "serial_itemsets.txt", "spark_itemsets.txt"),
        ("关联规则", "serial_rules.txt", "spark_rules.txt"),
    ]
    lines = ["实验四 串行实现与 Spark 并行实现结果对比", "=" * 52]
    all_same = True

    for name, serial_file, spark_file in pairs:
        serial_path = os.path.join(RESULTS, serial_file)
        spark_path = os.path.join(RESULTS, spark_file)
        serial_md5, serial_lines = file_info(serial_path)
        spark_md5, spark_lines = file_info(spark_path)
        same = serial_md5 == spark_md5 and serial_lines == spark_lines
        all_same = all_same and same
        lines += [
            f"{name}:",
            f"  串行文件 {serial_file}: {serial_lines} 行, MD5={serial_md5}",
            f"  并行文件 {spark_file}: {spark_lines} 行, MD5={spark_md5}",
            f"  对比结果: {'完全一致' if same else '不一致'}",
            "",
        ]

    with open(os.path.join(RESULTS, "serial_summary.json"), encoding="utf-8") as f:
        serial_summary = json.load(f)
    with open(os.path.join(RESULTS, "spark_summary.json"), encoding="utf-8") as f:
        spark_summary = json.load(f)

    fields = [
        ("事务数", "transactions"),
        ("最小支持度计数", "min_count"),
        ("频繁项集总数", "frequent_itemsets"),
        ("关联规则总数", "rules"),
    ]
    lines.append("关键指标对比:")
    for label, key in fields:
        lines.append(f"  {label}: 串行={serial_summary[key]}, 并行={spark_summary[key]}")

    lines += [
        "",
        f"串行运行时间: {serial_summary['runtime_sec']} s",
        f"并行运行时间: {spark_summary['runtime_sec']} s "
        f"(master={spark_summary['master']}, {spark_summary['partitions']} 个分区)",
        "",
        "总体结论: " + ("两种实现结果完全一致" if all_same else "结果存在差异，请检查"),
    ]

    report = "\n".join(lines) + "\n"
    with open(os.path.join(RESULTS, "comparison.txt"), "w", encoding="utf-8") as f:
        f.write(report)
    print(report)

    if not all_same:
        sys.exit(1)


if __name__ == "__main__":
    main()
