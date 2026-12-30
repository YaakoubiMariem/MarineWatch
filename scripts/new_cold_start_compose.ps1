param([string] $Output = (Join-Path (Split-Path $PSScriptRoot -Parent) 'docker-compose.cold-start.yml'))
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$source = Join-Path $root 'docker-compose.yml'
if (-not (Test-Path -LiteralPath $source)) { throw "Compose source missing: $source" }
if (Test-Path -LiteralPath $Output) {
  $existing = Get-Content -LiteralPath $Output -Raw
  if ($existing -notmatch '(?m)^name: marinewatch-coldstart\s*$') {
    throw "Refusing to overwrite a file that is not the generated cold-start Compose: $Output"
  }
}
$content = Get-Content -LiteralPath $source -Raw
$content = [regex]::Replace($content, '(?m)^name: marinewatch\s*$', 'name: marinewatch-coldstart')
$content = $content.Replace('marinewatch-net', 'marinewatch-coldstart-net')
$content = $content.Replace('marinewatch-codex_', 'marinewatch-coldstart_')
$content = $content.Replace('marinewatch_sqoop_metadata', 'marinewatch-coldstart_sqoop_metadata')
$content = $content.Replace('marinewatch-codex', 'marinewatch-coldstart')
$content = $content.Replace('./state:/opt/marinewatch/state', './tmp/cold-start-state:/opt/marinewatch/state')
$content = $content.Replace('./tmp:/opt/marinewatch/tmp', './tmp/cold-start-tmp:/opt/marinewatch/tmp')
$content = $content.Replace('./warehouse:/opt/marinewatch/warehouse', './tmp/cold-start-warehouse:/opt/marinewatch/warehouse')
$content = $content.Replace('./warehouse:/opt/hive/data/warehouse', './tmp/cold-start-warehouse:/opt/hive/data/warehouse')
$content = $content.Replace('MkU3OEVBNTcwNTJENDM2Qk', 'MarineWatchColdStart22')
$content = $content.Replace('HOST://localhost:19092', 'HOST://localhost:29092')
$content = [regex]::Replace($content, '(?m)^([ \t]*-[ \t]*")([0-9]+)(:([0-9]+)")$', {
    param($match)
    $hostPort = [int]$match.Groups[2].Value + 10000
    return $match.Groups[1].Value + $hostPort + $match.Groups[3].Value
})
Set-Content -LiteralPath $Output -Value $content -Encoding utf8
Write-Output "Created isolated Compose file: $Output"
Write-Output 'All six physical volume names, Kafka Cluster ID, network and published host ports are distinct from MarineWatch.'
