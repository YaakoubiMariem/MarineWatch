param([Parameter(Mandatory=$true)][string] $InputFile)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path (Join-Path $PSScriptRoot '..\wordcount-java')).Path
$inputPath = (Resolve-Path $InputFile).Path
$outputPath = Join-Path $env:TEMP ('marinewatch-tp1-wordcount-' + (Get-Date -Format 'yyyyMMddHHmmss'))
Push-Location $project
try {
    mvn -o package
    if ($LASTEXITCODE -ne 0) { throw 'Maven package failed. Check the official Hadoop 3.2.1 dependency cache.' }
    mvn -o exec:java "-Dexec.args=-Dmapreduce.framework.name=local -Dfs.defaultFS=file:/// `"$inputPath`" `"$outputPath`""
    if ($LASTEXITCODE -ne 0) { throw 'Local Hadoop job failed.' }
    Get-Content (Join-Path $outputPath 'part-r-00000') -TotalCount 20
    Write-Output "Output: $outputPath"
}
finally { Pop-Location }
