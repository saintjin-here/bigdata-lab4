#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成实验用的超市购物篮事务数据集。

每条事务由若干商品组成，数据中刻意设置了 10 类共现性较强的商品组合，
并混入长尾随机商品，使频繁项集挖掘结果具有清晰的业务含义，便于验证
串行实现与并行实现的结果是否完全一致。
"""

import argparse
import random

CATEGORIES = {
    "乳制品": ["牛奶", "酸奶", "奶酪", "黄油", "奶油", "炼乳"],
    "烘焙": ["面包", "吐司", "蛋糕", "饼干", "蛋挞", "甜甜圈"],
    "饮料": ["可乐", "果汁", "矿泉水", "咖啡", "茶", "啤酒"],
    "生鲜": ["鸡蛋", "猪肉", "牛肉", "鸡肉", "鱼", "虾"],
    "果蔬": ["苹果", "香蕉", "橙子", "白菜", "土豆", "西红柿"],
    "调味品": ["酱油", "醋", "盐", "糖", "食用油", "胡椒"],
    "零食": ["薯片", "巧克力", "糖果", "坚果", "果冻", "冰淇淋"],
    "日化": ["洗发水", "沐浴露", "牙膏", "纸巾", "洗衣液", "香皂"],
    "文具": ["铅笔", "圆珠笔", "笔记本", "橡皮", "尺子", "文件夹"],
    "数码配件": ["耳机", "充电器", "数据线", "鼠标", "键盘", "U盘"],
}


def build_noise_items(count):
    return [f"长尾商品{i:03d}" for i in range(1, count + 1)]


def generate(num_transactions, noise_items, seed):
    rng = random.Random(seed)
    category_names = list(CATEGORIES)
    noise = build_noise_items(noise_items)
    lines = []

    for _ in range(num_transactions):
        items = set()
        primary = rng.choice(category_names)
        for item in CATEGORIES[primary]:
            if rng.random() < 0.90:
                items.add(item)

        # 少量事务会跨类购买，但跨类商品对的支持度仍低于最小支持度阈值
        if rng.random() < 0.03:
            secondary = rng.choice([c for c in category_names if c != primary])
            for item in CATEGORIES[secondary]:
                if rng.random() < 0.50:
                    items.add(item)

        # 混入长尾商品，模拟真实购物篮中的随机购买行为
        noise_count = rng.choices([0, 1, 2, 3], weights=[0.30, 0.40, 0.20, 0.10])[0]
        items.update(rng.sample(noise, noise_count))

        if not items:
            items.add(rng.choice(CATEGORIES[primary]))

        lines.append(",".join(sorted(items)))

    return lines


def main():
    parser = argparse.ArgumentParser(description="生成购物篮事务数据集")
    parser.add_argument("--transactions", type=int, default=20000)
    parser.add_argument("--noise-items", type=int, default=60)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", default="data/transactions.txt")
    args = parser.parse_args()

    lines = generate(args.transactions, args.noise_items, args.seed)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"已生成 {len(lines)} 条事务 -> {args.output}")
    print(f"商品种类数: {len(CATEGORIES) * 6 + args.noise_items}")


if __name__ == "__main__":
    main()
