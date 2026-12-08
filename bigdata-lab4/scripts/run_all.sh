#!/usr/bin/env bash
# 一键完成：生成数据 -> 串行挖掘 -> 启动 Spark 伪分布式集群 -> 并行挖掘 -> 对比 -> 停止集群
set -e
cd "$(dirname "$0")/.."

if [ ! -f data/transactions.txt ]; then
  python3 data/generate_dataset.py --transactions 20000 --output data/transactions.txt
fi

bash scripts/run_serial.sh
bash scripts/start_spark_cluster.sh
trap 'bash scripts/stop_spark_cluster.sh' EXIT
bash scripts/run_spark_cluster.sh
python3 src/compare_results.py
