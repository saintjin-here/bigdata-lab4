#!/usr/bin/env bash
# 停止 Spark Standalone 伪分布式集群
cd "$(dirname "$0")/.."
for role in worker master; do
  pid_file="run/spark-$role.pid"
  if [ -f "$pid_file" ]; then
    pid="$(cat "$pid_file")"
    if kill -0 "$pid" 2>/dev/null; then
      kill "$pid"
      echo "已停止 Spark ${role^} (PID $pid)"
    fi
    rm -f "$pid_file"
  fi
done
