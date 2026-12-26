$ErrorActionPreference = 'Stop'
$dockerExe = Join-Path $env:LOCALAPPDATA 'Programs\DockerDesktop\resources\bin\docker.exe'
if (-not (Test-Path -LiteralPath $dockerExe)) { throw "Docker CLI not found: $dockerExe" }
& $dockerExe compose -p marinewatch exec -T spark-master /opt/spark/bin/spark-submit `
  --master spark://spark-master:7077 `
  --driver-memory 512m `
  --executor-memory 768m `
  --conf spark.jars.ivy=/tmp/marinewatch-ivy `
  --packages org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.5.2 `
  /opt/marinewatch/jobs/export_dashboard_metrics.py
if ($LASTEXITCODE -ne 0) { throw "Dashboard metrics export failed with exit code $LASTEXITCODE" }
