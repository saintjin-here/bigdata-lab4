#!/usr/bin/env bash
# 配置实验所需的环境变量（JDK 与 PySpark 均为本地解压/用户级安装）
export JAVA_HOME="${JAVA_HOME:-$HOME/.local/opt/jdk-17.0.2}"
export SPARK_HOME="${SPARK_HOME:-$(python3 -c 'import pyspark, os; print(os.path.dirname(pyspark.__file__))')}"
export PATH="$JAVA_HOME/bin:$SPARK_HOME/bin:$SPARK_HOME/sbin:$PATH"
export PYSPARK_PYTHON="${PYSPARK_PYTHON:-python3}"
# 本机 hostname 解析到回环地址，显式指定 Spark 通信地址
export SPARK_LOCAL_IP="${SPARK_LOCAL_IP:-127.0.0.1}"
