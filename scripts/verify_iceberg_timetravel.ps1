$ErrorActionPreference = 'Stop'
$docker = Join-Path $env:LOCALAPPDATA 'Programs\DockerDesktop\resources\bin\docker.exe'
& $docker compose -p marinewatch exec -T spark-master /opt/spark/bin/spark-submit `
  --master spark://spark-master:7077 `
  --packages org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.5.2 `
  /opt/marinewatch/jobs/verify_iceberg_timetravel.py
if ($LASTEXITCODE -ne 0) { throw "Iceberg snapshot verification failed with exit code $LASTEXITCODE" }
