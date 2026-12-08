#!/usr/bin/env bash
# 启动 Spark Standalone 伪分布式集群（1 个 Master + 1 个 Worker，均在本机）
# 说明：PySpark 的 pip 安装包未附带 sbin/start-master.sh，这里直接通过 spark-class 启动。
set -e
cd "$(dirname "$0")/.."
source scripts/env.sh

MASTER_HOST="${MASTER_HOST:-127.0.0.1}"
MASTER_PORT="${MASTER_PORT:-7077}"
mkdir -p logs run
export SPARK_DAEMON_MEMORY="${SPARK_DAEMON_MEMORY:-512m}"

if [ -f run/spark-master.pid ] && kill -0 "$(cat run/spark-master.pid)" 2>/dev/null; then
  echo "Spark Master 已在运行 (PID $(cat run/spark-master.pid))"
else
  nohup "$SPARK_HOME/bin/spark-class" org.apache.spark.deploy.master.Master \
    --host "$MASTER_HOST" --port "$MASTER_PORT" --webui-port 8081 \
    > logs/spark-master.log 2>&1 &
  echo $! > run/spark-master.pid
  sleep 2
fi

if [ -f run/spark-worker.pid ] && kill -0 "$(cat run/spark-worker.pid)" 2>/dev/null; then
  echo "Spark Worker 已在运行 (PID $(cat run/spark-worker.pid))"
else
  nohup "$SPARK_HOME/bin/spark-class" org.apache.spark.deploy.worker.Worker \
    "spark://$MASTER_HOST:$MASTER_PORT" --cores 1 --memory 1g --webui-port 8082 \
    > logs/spark-worker.log 2>&1 &
  echo $! > run/spark-worker.pid
  sleep 3
fi

python3 - <<'PY'
import json, time, urllib.request
url = "http://127.0.0.1:8081/json/"
for _ in range(20):
    try:
        data = json.load(urllib.request.urlopen(url, timeout=2))
        alive = [w for w in data.get("workers", []) if w.get("state") == "ALIVE"]
        if alive:
            print(f"集群就绪: Master={data['url']}, ALIVE Worker={len(alive)}, "
                  f"可用核数={sum(w['cores'] for w in alive)}")
            break
    except Exception:
        pass
    time.sleep(1)
else:
    raise SystemExit("等待 Spark Worker 注册超时，请查看 logs/spark-worker.log")
PY
