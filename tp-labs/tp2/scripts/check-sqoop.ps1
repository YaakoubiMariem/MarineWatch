param([string] $Csv = (Join-Path $PSScriptRoot '..\data\order_detail.csv'))
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath $Csv)) { throw "Course CSV missing: $Csv. No import attempted." }
$docker = Get-Command docker -ErrorAction SilentlyContinue
if (-not $docker) { throw 'Docker CLI unavailable; no import attempted.' }
$container = 'marinewatch-hive-server-1'
& $docker.Source exec $container sh -lc 'command -v sqoop && sqoop version'
if ($LASTEXITCODE -ne 0) { throw 'Sqoop is unavailable in the Hive container; no database or project data was changed.' }
Write-Output 'Preflight passed only. Review the official schema and credentials before importing.'
