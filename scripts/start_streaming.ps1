$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$dockerExe = Join-Path $env:LOCALAPPDATA 'Programs\DockerDesktop\resources\bin\docker.exe'
if (-not (Test-Path -LiteralPath $dockerExe)) { throw "Docker CLI not found: $dockerExe" }
Push-Location $projectRoot
try {
    & $dockerExe compose -p marinewatch --profile streaming config --quiet
    if ($LASTEXITCODE -ne 0) { throw 'Compose configuration check failed.' }
    & $dockerExe compose -p marinewatch --profile streaming up -d --build noaa-producer noaa-consumer structured-streaming
    if ($LASTEXITCODE -ne 0) { throw 'Streaming services did not start.' }
    & $dockerExe compose -p marinewatch ps noaa-producer noaa-consumer structured-streaming
}
finally { Pop-Location }
