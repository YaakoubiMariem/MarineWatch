param([switch] $LeaveRunning)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$docker = Join-Path $env:LOCALAPPDATA 'Programs\DockerDesktop\resources\bin\docker.exe'
$composeFile = Join-Path $root 'docker-compose.cold-start.yml'
if (-not (Test-Path -LiteralPath $composeFile)) { & (Join-Path $PSScriptRoot 'new_cold_start_compose.ps1') }
if (-not (Test-Path -LiteralPath $docker)) { throw "Docker CLI missing or denied: $docker" }
$base = @('compose', '-f', $composeFile, '-p', 'marinewatch-coldstart')
$profiles = @('--profile', 'mapreduce', '--profile', 'batch', '--profile', 'streaming', '--profile', 'simulation', '--profile', 'sqoop')
Push-Location $root
try {
  Write-Output '1/8 Validate the isolated Compose definition; this does not create services or volumes.'
  & $docker @base @profiles config
  if ($LASTEXITCODE -ne 0) { throw 'Cold-start Compose config failed; no services were started.' }

  Write-Output '2/8 Start the separate project with its new volumes, network, ports and Kafka Cluster ID.'
  & $docker @base @profiles up -d --build
  if ($LASTEXITCODE -ne 0) { throw 'Cold-start Compose up failed. No cleanup or volume removal will be attempted.' }

  Write-Output '3/8 Wait for API and create the batch warehouse directory in the new HDFS volume.'
  $ready = $false
  for ($i=0; $i -lt 60; $i++) {
    try { if ((Invoke-RestMethod 'http://localhost:28001/health' -TimeoutSec 3).status -eq 'ok') { $ready = $true; break } } catch { Start-Sleep -Seconds 5 }
  }
  if (-not $ready) { throw 'Cold-start API did not become healthy within five minutes.' }
  & $docker @base exec -T namenode hdfs dfs -mkdir -p /warehouse
  if ($LASTEXITCODE -ne 0) { throw 'Could not create /warehouse in the new cold-start HDFS.' }

  & $docker @base exec -T namenode hdfs dfs -chmod 777 /warehouse
  if ($LASTEXITCODE -ne 0) { throw 'Could not open /warehouse to Spark.' }
  # The single Spark worker has 2 cores: streaming must be paused while batch jobs run.
  & $docker @base @profiles stop structured-streaming simulated-structured-streaming
  if ($LASTEXITCODE -ne 0) { throw 'Could not pause streaming.' }

  Write-Output '4/8 Import OBIS metadata through isolated PostgreSQL, Sqoop, HDFS and Iceberg.'
  & (Join-Path $PSScriptRoot 'run_sqoop_metadata_import.ps1') -Docker $docker -ComposeFile $composeFile
  if ($LASTEXITCODE -ne 0) { throw 'Cold-start Sqoop metadata import failed; test volumes are preserved for diagnosis.' }

  Write-Output '5/8 Run additive batch against the new project only.'
  & $docker @base exec -T spark-master /opt/spark/bin/spark-submit `
    --master spark://spark-master:7077 --driver-memory 512m --executor-memory 1536m `
    --conf spark.jars.ivy=/tmp/marinewatch-coldstart-ivy `
    --packages org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.5.2 `
    /opt/marinewatch/jobs/spark_batch.py
  if ($LASTEXITCODE -ne 0) { throw 'Cold-start Spark batch failed; test volumes are preserved for diagnosis.' }

  Write-Output '6/8 Rerun the same batch to check MERGE idempotence and create a second snapshot.'
  & $docker @base exec -T spark-master /opt/spark/bin/spark-submit `
    --master spark://spark-master:7077 --driver-memory 512m --executor-memory 1536m `
    --conf spark.jars.ivy=/tmp/marinewatch-coldstart-ivy `
    --packages org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.5.2 `
    /opt/marinewatch/jobs/spark_batch.py
  if ($LASTEXITCODE -ne 0) { throw 'Cold-start batch rerun failed; test volumes are preserved for diagnosis.' }

  & $docker @base exec -T spark-master /opt/spark/bin/spark-submit `
    --master spark://spark-master:7077 --driver-memory 512m `
    --conf spark.jars.ivy=/tmp/marinewatch-coldstart-ivy `
    --packages org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.5.2 `
    /opt/marinewatch/jobs/verify_batch_quality.py
  if ($LASTEXITCODE -ne 0) { throw 'Read-only Silver/Bronze quality assertions failed.' }
  & $docker @base exec -T spark-master /opt/spark/bin/spark-submit `
    --master spark://spark-master:7077 --driver-memory 512m `
    --conf spark.jars.ivy=/tmp/marinewatch-coldstart-ivy `
    --packages org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.5.2 `
    /opt/marinewatch/jobs/verify_iceberg_timetravel.py
  if ($LASTEXITCODE -ne 0) { throw 'Read-only Iceberg snapshot/Time Travel verification failed.' }

  & $docker @base @profiles start structured-streaming simulated-structured-streaming
  if ($LASTEXITCODE -ne 0) { throw 'Could not start streaming after the batch.' }

  Write-Output '7/8 Check Cassandra batch serving, simulation path, and Iceberg snapshots.'
  $analytics = Invoke-RestMethod 'http://localhost:28001/api/dashboard/analytics' -TimeoutSec 15
  if (-not $analytics.available) { throw 'Batch summary was not available from Cassandra through the API.' }
  if ((Invoke-WebRequest 'http://localhost:28501' -UseBasicParsing -TimeoutSec 15).StatusCode -ne 200) {
    throw 'Cold-start dashboard did not return HTTP 200.'
  }
  $simReady = $false
  for ($i=0; $i -lt 30; $i++) {
    $sim = Invoke-RestMethod 'http://localhost:28001/api/noaa/simulation' -TimeoutSec 10
    if ($sim.available -and $sim.rows.Count -gt 0) { $simReady = $true; break }
    Start-Sleep -Seconds 2
  }
  if (-not $simReady) { throw 'No marked simulator event reached the isolated Cassandra/API path.' }
  $simStreamReady = $false
  for ($i=0; $i -lt 180; $i++) {
    $simWindows = Invoke-RestMethod 'http://localhost:28001/api/noaa/simulation/windows' -TimeoutSec 10
    $simAlerts = Invoke-RestMethod 'http://localhost:28001/api/noaa/simulation/alerts' -TimeoutSec 10
    if ($simWindows.available -and $simWindows.rows.Count -gt 0 -and $simAlerts.available -and $simAlerts.rows.Count -gt 0) {
      $simStreamReady = $true; break
    }
    Start-Sleep -Seconds 2
  }
  if (-not $simStreamReady) { throw 'The isolated Spark simulator path did not produce Cassandra windows and alerts.' }
  Write-Output '8/9 Stop and restart Structured Streaming without removing its new HDFS checkpoints.'
  & $docker @base @profiles stop structured-streaming simulated-structured-streaming
  if ($LASTEXITCODE -ne 0) { throw 'Could not stop the cold-start Structured Streaming service.' }
  & $docker @base @profiles start structured-streaming simulated-structured-streaming
  if ($LASTEXITCODE -ne 0) { throw 'Could not restart cold-start Structured Streaming.' }
  & $docker @base exec -T namenode hdfs dfs -test -d /warehouse/marinewatch/checkpoints/bronze_stream
  if ($LASTEXITCODE -ne 0) { throw 'Expected Bronze streaming checkpoint directory was not found.' }
  & $docker @base exec -T namenode hdfs dfs -test -d /warehouse/marinewatch-simulation/checkpoints/bronze
  if ($LASTEXITCODE -ne 0) { throw 'Expected simulated Bronze checkpoint directory was not found.' }
  & $docker @base @profiles stop structured-streaming simulated-structured-streaming
  & $docker @base exec -T spark-master /opt/spark/bin/spark-submit `
    --master spark://spark-master:7077 --driver-memory 512m `
    --conf spark.jars.ivy=/tmp/marinewatch-coldstart-ivy `
    --packages org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.5.2 `
    /opt/marinewatch/jobs/verify_batch_quality.py
  if ($LASTEXITCODE -ne 0) { throw 'Read-only duplicate/marker checks after streaming restart failed.' }

  & $docker @base @profiles start structured-streaming simulated-structured-streaming

  Write-Output '9/9 Report state; stop the isolated services without deleting their volumes unless -LeaveRunning was supplied.'
  & $docker @base @profiles ps
  if ($LASTEXITCODE -ne 0) { throw 'Could not inspect cold-start service state.' }
  if (-not $LeaveRunning) {
    & $docker @base @profiles stop
    if ($LASTEXITCODE -ne 0) { throw 'Cold-start services could not be stopped; volumes remain untouched.' }
  }
  Write-Output 'PASS: cold-start batch, Cassandra serving, marked simulator, Iceberg snapshots, and checkpoint-preserving restart completed.'
} finally { Pop-Location }



