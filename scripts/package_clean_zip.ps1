param([string] $ArchiveName = 'MarineWatch_submission_preliminary.zip')
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$dist = Join-Path $root 'dist'
$archive = Join-Path $dist $ArchiveName
$stage = Join-Path $env:TEMP ('marinewatch_zip_stage_' + [guid]::NewGuid().ToString('N'))
if (Test-Path -LiteralPath $archive) { throw "Archive already exists: $archive" }
New-Item -ItemType Directory -Path $stage -Force | Out-Null
try {
  $singleFiles = @('README.md', '.env.example', '.gitignore', 'docker-compose.yml')
  foreach ($relative in $singleFiles) {
    Copy-Item -LiteralPath (Join-Path $root $relative) -Destination (Join-Path $stage $relative)
  }
  foreach ($directory in @('config','docs','jobs','services','scripts')) {
    $from = Join-Path $root $directory
    Get-ChildItem -LiteralPath $from -Recurse -File | Where-Object {
      $_.FullName -notmatch '[\\/](target|node_modules|__pycache__|\.pytest_cache|\.mypy_cache)[\\/]' -and
      $_.Extension -notin @('.pyc','.class','.jar','.log')
    } | ForEach-Object {
      $relative = $_.FullName.Substring($root.Length).TrimStart('\','/')
      $to = Join-Path $stage $relative
      New-Item -ItemType Directory -Path (Split-Path $to -Parent) -Force | Out-Null
      Copy-Item -LiteralPath $_.FullName -Destination $to
    }
  }
  foreach ($relative in @(
      'reports/acquisition_validation.json',
      'reports/data_acquisition_report.md',
      'reports/data_quality_report.md',
      'reports/obis_dataset_review_required.csv',
      'reports/obis_dataset_exclusions.md',
      'reports/rapport_academique_marinewatch.md',
      'reports/demo_soutenance_marinewatch.md',
      'preflight/OBIS_pilot_occurrences.csv',
      'preflight/OBIS_pilot_query.json',
      'data/samples/noaa_42001_2004_sample.txt')) {
    $from = Join-Path $root $relative
    if (-not (Test-Path -LiteralPath $from)) { throw "Required delivery file missing: $relative" }
    $to = Join-Path $stage $relative
    New-Item -ItemType Directory -Path (Split-Path $to -Parent) -Force | Out-Null
    Copy-Item -LiteralPath $from -Destination $to
  }
  $pdfSource = Join-Path $root 'reports\rapport_academique_marinewatch.pdf'
  $markdownSource = Join-Path $root 'reports\rapport_academique_marinewatch.md'
  $pdfFresh = (Test-Path -LiteralPath $pdfSource) -and
              ((Get-Item -LiteralPath $pdfSource).LastWriteTimeUtc -gt (Get-Item -LiteralPath $markdownSource).LastWriteTimeUtc)
  if ($pdfFresh) {
    Copy-Item -LiteralPath $pdfSource -Destination (Join-Path $stage 'reports\rapport_academique_marinewatch.pdf')
  }
  $pending = @'
# PDF de soutenance à régénérer

 Le rapport académique Markdown est inclus. Le PDF du workspace est antérieur à cette mise à jour et n’a pas été remplacé : la génération automatisée a échoué et l’enregistrement via la boîte d’impression graphique n’a pas abouti. Régénérer et contrôler le PDF avec `scripts/render_academic_report.ps1` avant la remise finale.
'@
  if (-not $pdfFresh) {
    $pendingPath = Join-Path $stage 'reports\PDF_PENDING.md'
    Set-Content -LiteralPath $pendingPath -Value $pending -Encoding utf8
  }
  New-Item -ItemType Directory -Path $dist -Force | Out-Null
  Compress-Archive -Path (Join-Path $stage '*') -DestinationPath $archive -CompressionLevel Optimal
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  $zip = [System.IO.Compression.ZipFile]::OpenRead($archive)
  try {
    $entries = @($zip.Entries | ForEach-Object { $_.FullName.Replace('\','/') })
    $forbidden = $entries | Where-Object {
      $_ -match '^(backup|tp-labs|state|tmp|warehouse|data/raw|reports/audit|reports/plan_correction|reports/final_validation|reports/dashboard)/' -or
      $_ -match '(^|/)(__pycache__|node_modules|target|\.pytest_cache)/' -or
      $_ -match '\.(pyc|class|jar|log)$'
    }
    if ($forbidden) { throw "Forbidden archive contents: $($forbidden -join ', ')" }
    [pscustomobject]@{Archive=$archive;Entries=$entries.Count;Bytes=(Get-Item -LiteralPath $archive).Length;PDFIncluded=($entries -contains 'reports/rapport_academique_marinewatch.pdf');ForbiddenEntries=$forbidden.Count} | Format-List
  } finally { $zip.Dispose() }
} finally {
  $tempRoot = [System.IO.Path]::GetFullPath($env:TEMP).TrimEnd('\') + '\'
  $stageFull = [System.IO.Path]::GetFullPath($stage)
  if ($stageFull.StartsWith($tempRoot, [System.StringComparison]::OrdinalIgnoreCase) -and (Test-Path -LiteralPath $stageFull)) {
    Remove-Item -LiteralPath $stageFull -Recurse -Force
  }
}

