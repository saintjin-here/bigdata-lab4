#!/usr/bin/env bash
# 运行串行 Apriori
set -e
cd "$(dirname "$0")/.."
source scripts/env.sh
python3 src/apriori_serial.py \
  --input data/transactions.txt \
  --output-dir results \
  --min-support "${MIN_SUPPORT:-0.04}" \
  --min-confidence "${MIN_CONFIDENCE:-0.80}"
