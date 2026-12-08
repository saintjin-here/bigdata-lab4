#!/usr/bin/env bash
# 以 Spark Standalone 伪分布式模式提交并行 Apriori 作业
set -e
cd "$(dirname "$0")/.."
source scripts/env.sh

MASTER_URL="${MASTER_URL:-spark://127.0.0.1:7077}"

"$SPARK_HOME/bin/spark-submit" \
  --master "$MASTER_URL" \
  --name AprioriSpark \
  --conf spark.driver.memory=512m \
  --conf spark.executor.memory=512m \
  --conf spark.cores.max=1 \
  --conf spark.ui.enabled=false \
  src/apriori_spark.py \
  --input data/transactions.txt \
  --output-dir results \
  --min-support "${MIN_SUPPORT:-0.04}" \
  --min-confidence "${MIN_CONFIDENCE:-0.80}" \
  --partitions "${PARTITIONS:-4}"
