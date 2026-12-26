param(
    [Parameter(Mandatory=$true)][string] $InputFile,
    [ValidateSet('marital-status','education')][string] $Group = 'marital-status'
)
$ErrorActionPreference = 'Stop'
$docker = Join-Path $env:LOCALAPPDATA 'Programs\DockerDesktop\resources\bin\docker.exe'
if (-not (Test-Path -LiteralPath $docker)) { throw "Docker CLI not found at $docker" }
$file = (Resolve-Path $InputFile).Path
$name = Split-Path $file -Leaf
$container = 'marinewatch-resourcemanager-1'
$inputHdfs = "/tp-labs/tp1/census/$name"
$outputHdfs = "/tp-labs/tp1/census/output-$Group-" + (Get-Date -Format 'yyyyMMddHHmmss')
$jar = Join-Path $PSScriptRoot '..\census\target\census-income-average-1.0.0.jar'
if (-not (Test-Path -LiteralPath $jar)) { throw 'Build the Census Maven jar first.' }
& $docker cp $jar "${container}:/tmp/tp1-census.jar"
if ($LASTEXITCODE -ne 0) { throw 'Could not copy TP jar into the Hadoop container.' }
& $docker cp $file "${container}:/tmp/$name"
if ($LASTEXITCODE -ne 0) { throw 'Could not copy the supplied official Census file into the Hadoop container.' }
& $docker compose -p marinewatch exec -T resourcemanager hdfs dfs -mkdir -p /tp-labs/tp1/census
& $docker compose -p marinewatch exec -T resourcemanager hdfs dfs -test -e $inputHdfs
if ($LASTEXITCODE -eq 0) { throw "HDFS input already exists at $inputHdfs; refusing to overwrite it." }
& $docker compose -p marinewatch exec -T resourcemanager hdfs dfs -put "/tmp/$name" $inputHdfs
if ($LASTEXITCODE -ne 0) { throw 'Could not copy Census data into the isolated HDFS TP path.' }
& $docker compose -p marinewatch exec -T resourcemanager hadoop jar /tmp/tp1-census.jar org.marinewatch.tp1.census.CensusIncomeAverage $inputHdfs $outputHdfs $Group
if ($LASTEXITCODE -ne 0) { throw 'Census MapReduce job failed.' }
& $docker compose -p marinewatch exec -T resourcemanager hdfs dfs -cat "$outputHdfs/part-r-*"
