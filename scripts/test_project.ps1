$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$dockerExe = Join-Path $env:LOCALAPPDATA 'Programs\DockerDesktop\resources\bin\docker.exe'
if (-not (Test-Path -LiteralPath $dockerExe)) { throw "Docker CLI not found: $dockerExe" }
Push-Location $projectRoot
try {
    Write-Output '1/5 Compose configuration'
    & $dockerExe compose -p marinewatch --profile streaming config --quiet
    if ($LASTEXITCODE -ne 0) { throw 'Compose config failed.' }

    Write-Output '2/5 Kafka producer/consumer acknowledgement unit tests'
    & $dockerExe compose -p marinewatch exec -T api python -m unittest discover -s /opt/marinewatch/tests -p test_kafka_delivery.py -v
    if ($LASTEXITCODE -ne 0) { throw 'Kafka unit tests failed.' }

    Write-Output '3/5 Spark anomaly unit tests (TEST-labeled rows only)'
    & $dockerExe compose -p marinewatch exec -T spark-master /opt/spark/bin/spark-submit --master 'local[2]' --driver-memory 512m /opt/marinewatch/tests/test_anomaly_detection_spark.py
    if ($LASTEXITCODE -ne 0) { throw 'Spark anomaly unit tests failed.' }

    Write-Output '4/5 API and streaming service checks'
    function Get-ApiJson([string] $uri) {
        $response = Invoke-RestMethod $uri
        if ($response -is [string]) { return ConvertFrom-Json -InputObject $response -AsHashtable }
        return $response
    }
    $health = Get-ApiJson http://localhost:18001/health
    if ($health.status -ne 'ok') { throw 'API health endpoint failed.' }
    $summary = Get-ApiJson http://localhost:18001/api/summary
    if ($summary.acquisition.obis_rows -ne 538039 -or $summary.total_raw_bytes -ne 1084128465) { throw 'Acquisition summary does not match the validated source report.' }
    $kafka = Get-ApiJson http://localhost:18001/api/kafka/status
    if (-not $kafka.connected -or $kafka.topics -notcontains 'noaa-42001-observations') { throw 'Kafka topic health check failed.' }
    $live = Get-ApiJson http://localhost:18001/api/noaa/live
    if (-not $live.available) { throw 'Cassandra live observation check failed.' }
    if ((Invoke-WebRequest http://localhost:18501 -UseBasicParsing).StatusCode -ne 200) { throw 'Dashboard HTTP check failed.' }

    Write-Output '5/5 Existing batch table counts (read-only Hive queries)'
    & $dockerExe compose -p marinewatch exec -T hive-server /opt/hive/bin/beeline -u 'jdbc:hive2://hive-server:10000/default' --silent=true --showHeader=true -e 'SELECT COUNT(*) AS silver_obis FROM silver.obis_occurrences; SELECT COUNT(*) AS gold_species_year FROM gold.obis_species_year; SELECT COUNT(*) AS silver_noaa FROM silver.noaa_42001_hourly;'
    if ($LASTEXITCODE -ne 0) { throw 'Hive/Iceberg verification failed.' }
    Write-Output 'PASS: all checks completed. No data or volume cleanup was run.'
}
finally { Pop-Location }
