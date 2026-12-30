param(
  [Parameter(Mandatory=$true)][string] $Docker,
  [Parameter(Mandatory=$true)][string] $ComposeFile
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$project = 'marinewatch-coldstart'
$base = @('compose','-f',$ComposeFile,'-p',$project)
$csvName = 'obis_dataset_metadata.csv'
$hdfsPath = '/marinewatch-coldstart/sqoop/obis_dataset_metadata'
Push-Location $root
try {
  & $Docker @base exec -T spark-master python3 /opt/marinewatch/jobs/export_obis_metadata_csv.py "/tmp/$csvName"
  if ($LASTEXITCODE -ne 0) { throw 'Could not export compact OBIS metadata CSV in the cold-start Spark container.' }
  & $Docker @base cp "spark-master:/tmp/$csvName" (Join-Path $env:TEMP $csvName)
  if ($LASTEXITCODE -ne 0) { throw 'Could not copy temporary metadata CSV from cold-start container.' }
  & $Docker @base cp (Join-Path $env:TEMP $csvName) "sqoop-postgres:/tmp/$csvName"
  if ($LASTEXITCODE -ne 0) { throw 'Could not copy temporary metadata CSV into the isolated PostgreSQL container.' }
  $password = 'marinewatch_sqoop_local_only'
  & $Docker @base exec -T sqoop-postgres psql -U marinewatch -d obis_metadata -c 'TRUNCATE public.obis_dataset_metadata'
  if ($LASTEXITCODE -ne 0) { throw 'Could not empty the isolated metadata table.' }
  & $Docker @base exec -T -e PGPASSWORD=$password sqoop-postgres psql -U marinewatch -d obis_metadata -c "COPY public.obis_dataset_metadata(dataset_id,title,rights,citation,has_rights,has_citation) FROM '/tmp/$csvName' WITH (FORMAT csv, HEADER true)"
  if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL metadata COPY failed.' }
  & $Docker @base cp (Join-Path $root 'services\sqoop\import.sh') 'sqoop-client:/tmp/import.sh'
  if ($LASTEXITCODE -ne 0) { throw 'Could not copy the Sqoop import script.' }
  & $Docker @base exec -T sqoop-client bash /tmp/import.sh $hdfsPath
  if ($LASTEXITCODE -ne 0) { throw 'Sqoop import to the isolated HDFS path failed.' }
  & $Docker @base exec -T -e SQOOP_HDFS_PATH=$hdfsPath spark-master /opt/spark/bin/spark-submit --master spark://spark-master:7077 --driver-memory 512m --conf spark.jars.ivy=/tmp/marinewatch-coldstart-ivy --packages org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.5.2 /opt/marinewatch/jobs/import_obis_metadata_iceberg.py
  if ($LASTEXITCODE -ne 0) { throw 'Iceberg Bronze load of Sqoop metadata failed.' }
  Write-Output "PASS: isolated Sqoop metadata import reached $hdfsPath and Iceberg Bronze."
} finally {
  $tempCsv = Join-Path $env:TEMP $csvName
  if (Test-Path -LiteralPath $tempCsv) { Remove-Item -LiteralPath $tempCsv -Force }
  Pop-Location
}

