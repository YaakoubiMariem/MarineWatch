$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$dockerExe = Join-Path $env:LOCALAPPDATA 'Programs\DockerDesktop\resources\bin\docker.exe'
if (-not (Test-Path $dockerExe)) { throw "Docker CLI not found: $dockerExe" }
& $dockerExe compose -p marinewatch exec namenode hdfs dfs -mkdir -p /warehouse
& $dockerExe compose -p marinewatch exec namenode hdfs dfs -chmod 777 /warehouse
& $dockerExe compose -p marinewatch exec spark-master /opt/spark/bin/spark-submit `
  --master spark://spark-master:7077 `
  --driver-memory 512m `
  --executor-memory 1536m `
  --conf spark.jars.ivy=/tmp/marinewatch-ivy `
  --packages org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.5.2 `
  /opt/marinewatch/jobs/spark_batch.py
if ($LASTEXITCODE -ne 0) { throw "Spark batch failed with exit code $LASTEXITCODE" }


