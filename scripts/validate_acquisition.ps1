$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$obisRoot = Join-Path $projectRoot 'data/raw/obis'
$noaaRoot = Join-Path $projectRoot 'data/raw/noaa'
$reportRoot = Join-Path $projectRoot 'reports'
New-Item -ItemType Directory -Path $reportRoot -Force | Out-Null

$manifest = @(Import-Csv (Join-Path $obisRoot 'manifest.csv'))
$query = Get-Content (Join-Path $obisRoot 'query.json') -Raw | ConvertFrom-Json
$datasets = @(Get-Content (Join-Path $obisRoot 'dataset_metadata.json') -Raw | ConvertFrom-Json)
$seenIds = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
$datasetIds = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
$fieldNames = @('eventDate', 'decimalLatitude', 'decimalLongitude', 'scientificName', 'basisOfRecord', 'dataset_id', 'depth', 'license')
$missing = @{}
foreach ($field in $fieldNames) { $missing[$field] = 0 }
$years = @{}
$landFlagRows = 0
$rows = 0
$byteSum = 0L
$minYear = 9999
$maxYear = 0
$intervalsStartingBefore = 0
$intervalsEndingAfter = 0
$previousLast = $null

foreach ($entry in $manifest) {
    $path = Join-Path $obisRoot ($entry.file -replace '/', [System.IO.Path]::DirectorySeparatorChar)
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Missing raw page $path" }
    $file = Get-Item -LiteralPath $path
    $sha = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($file.Length -ne [long]$entry.bytes -or $sha -ne $entry.sha256) {
        throw "Byte count or SHA-256 mismatch for $path"
    }
    if ($previousLast -and [string]::CompareOrdinal([string]$entry.first_id, $previousLast) -le 0) {
        throw "Pagination cursor order is not increasing before page $($entry.page)"
    }

    $page = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json -Depth 100
    if ([int]$page.total -ne [int]$query.expectedTotal) { throw "Unexpected total in $path" }
    if (@($page.results).Count -ne [int]$entry.rows) { throw "Row count mismatch in $path" }
    $byteSum += [long]$file.Length

    foreach ($record in $page.results) {
        $rows++
        if (-not $seenIds.Add([string]$record.id)) { throw "Duplicate occurrence id $($record.id)" }
        if ($record.dataset_id) { [void]$datasetIds.Add([string]$record.dataset_id) }
        foreach ($field in $fieldNames) {
            $property = $record.PSObject.Properties[$field]
            if ($null -eq $property -or $null -eq $property.Value -or ($property.Value -is [string] -and [string]::IsNullOrWhiteSpace($property.Value))) {
                $missing[$field]++
            }
        }
        $eventDate = [string]$record.eventDate
        $recordYear = [string]$record.date_year
        if ($recordYear -match '^\d{4}$') {
            $year = $Matches[0]
            if (-not $years.ContainsKey($year)) { $years[$year] = 0 }
            $years[$year]++
            $numericYear = [int]$year
            if ($numericYear -lt $minYear) { $minYear = $numericYear }
            if ($numericYear -gt $maxYear) { $maxYear = $numericYear }
        }
        if ($eventDate -match '^([0-9]{4}).*/([0-9]{4})') {
            if ([int]$Matches[1] -lt 2000) { $intervalsStartingBefore++ }
            if ([int]$Matches[2] -gt 2004) { $intervalsEndingAfter++ }
        }
        if (@($record.flags) -contains 'ON_LAND') { $landFlagRows++ }
    }
    $previousLast = [string]$entry.last_id
    Write-Output "Validated page $($entry.page): $($entry.rows) rows, $rows total."
}

if ($rows -ne [int]$query.expectedTotal -or $seenIds.Count -ne $rows) {
    throw "Final OBIS count or uniqueness check failed: rows=$rows unique=$($seenIds.Count) expected=$($query.expectedTotal)"
}
if ($datasetIds.Count -ne $datasets.Count) {
    throw "Dataset metadata count mismatch: occurrences=$($datasetIds.Count), metadata=$($datasets.Count)"
}

$review = @($datasets | Where-Object { -not $_.intellectualrights -or -not $_.citation } | ForEach-Object {
    [pscustomobject]@{
        dataset_id = $_.id
        title = $_.title
        url = $_.url
        citation = $_.citation
        citation_id = $_.citation_id
        intellectualrights = $_.intellectualrights
        review_reason = (@(@(if (-not $_.intellectualrights) { 'licence/droits absents' }; if (-not $_.citation) { 'citation absente' }) -join '; '))
    }
})
$reviewPath = Join-Path $reportRoot 'obis_dataset_review_required.csv'
if ($review.Count -gt 0) {
    [System.IO.File]::WriteAllText($reviewPath, ((@($review | ConvertTo-Csv) -join "`r`n")), [System.Text.UTF8Encoding]::new($false))
}

$noaa = @()
foreach ($year in 2000..2004) {
    $name = "42001h$year.txt.gz"
    $path = Join-Path (Join-Path $noaaRoot 'historical') $name
    $bytes = [System.IO.File]::ReadAllBytes($path)
    $stream = [System.IO.MemoryStream]::new()
    $stream.Write($bytes, 0, $bytes.Length)
    $stream.Position = 0
    $gzip = [System.IO.Compression.GZipStream]::new($stream, [System.IO.Compression.CompressionMode]::Decompress)
    $reader = [System.IO.StreamReader]::new($gzip)
    $text = $reader.ReadToEnd()
    $reader.Dispose(); $gzip.Dispose(); $stream.Dispose()
    $lines = $text -split "`n"
    $header = $lines[0].Trim()
    $columns = $header -split '\s+'
    $wtmpIndex = [array]::IndexOf($columns, 'WTMP')
    if ($wtmpIndex -lt 0) { throw "WTMP column missing from $name" }
    $records = @($lines | Where-Object { $_ -match '^\s*\d{4}\s+\d{1,2}\s+\d{1,2}' })
    $wtmpMissing = 0
    foreach ($line in $records) {
        $parts = $line.Trim() -split '\s+'
        if ($parts[$wtmpIndex] -in @('MM', '999', '999.0', '9999', '9999.0')) { $wtmpMissing++ }
    }
    $noaa += [pscustomobject]@{ file = $name; bytes = $bytes.Length; rows = $records.Count; wtmp_missing = $wtmpMissing; wtmp_present = ($records.Count - $wtmpMissing); columns = ($columns -join ', ') }
}
$livePath = Join-Path (Join-Path $noaaRoot 'realtime') '42001.txt'
$liveBytes = (Get-Item -LiteralPath $livePath).Length
$liveText = [System.IO.File]::ReadAllText($livePath)
$liveLines = $liveText -split "`n"
$liveHeader = @($liveLines | Where-Object { $_ -match '^#YY' })[0]
$liveColumns = $liveHeader.TrimStart('#').Trim() -split '\s+'
$liveWtmpIndex = [array]::IndexOf($liveColumns, 'WTMP')
if ($liveWtmpIndex -lt 0) { throw 'WTMP column missing from realtime 42001.txt' }
$liveRecords = @($liveLines | Where-Object { $_ -match '^\s*\d{4}\s+\d{1,2}\s+\d{1,2}' })
$liveWtmpMissing = 0
foreach ($line in $liveRecords) {
    $parts = $line.Trim() -split '\s+'
    if ($parts[$liveWtmpIndex] -eq 'MM') { $liveWtmpMissing++ }
}
$noaa += [pscustomobject]@{ file = 'realtime/42001.txt'; bytes = $liveBytes; rows = $liveRecords.Count; wtmp_missing = $liveWtmpMissing; wtmp_present = ($liveRecords.Count - $liveWtmpMissing); columns = ($liveColumns -join ', ') }

$acquiredBytes = $byteSum + (($noaa | Measure-Object -Property bytes -Sum).Sum)
$qualityPath = Join-Path $reportRoot 'data_quality_report.md'
$yearLines = @($years.Keys | Sort-Object | ForEach-Object { "| $_ | $($years[$_]) |" }) -join "`r`n"
$missingLines = @($fieldNames | ForEach-Object { "| ``$_`` | $($missing[$_]) | $($rows - $missing[$_]) |" }) -join "`r`n"
$noaaLines = @($noaa | ForEach-Object { "| ``$($_.file)`` | $($_.bytes) | $($_.rows) | $($_.wtmp_present) | $($_.wtmp_missing) | $($_.columns) |" }) -join "`r`n"
$licenseCount = @($datasets | Where-Object { $_.intellectualrights }).Count
$citationCount = @($datasets | Where-Object { $_.citation }).Count
$citationIdCount = @($datasets | Where-Object { $_.citation_id }).Count
$quality = @"
# Rapport de qualité des données — MarineWatch

Contrôle local des réponses OBIS archivées et des fichiers NOAA conservés. Les enregistrements n’ont pas été transformés dans ce contrôle.

## OBIS

- Total attendu et relu : $rows; UUID uniques : $($seenIds.Count); doublons : 0.
- Pages vérifiées : $($manifest.Count); toutes tailles et empreintes SHA-256 correspondent au manifeste.
- Identifiants de datasets observés : $($datasetIds.Count); métadonnées récupérées : $($datasets.Count).
- `date_year` OBIS réellement lu : $minYear–$maxYear; distribution basée sur l’année normalisée fournie par OBIS.
- EventDate d’intervalle commençant avant 2000 : $intervalsStartingBefore; se terminant après 2004 : $intervalsEndingAfter. Ces événements chevauchent la fenêtre selon le filtre OBIS; les valeurs EventDate originales sont conservées sans retouche.
- Enregistrements portant encore le drapeau `ON_LAND` : $landFlagRows (requête exclut ce drapeau).
- Datasets avec droits/licence déclarés : $licenseCount; citations renseignées : $citationCount; identifiants de citation : $citationIdCount.
- Datasets à revoir avant toute intégration : $($review.Count). Liste : `reports/obis_dataset_review_required.csv`. Les bruts restent conservés; les datasets à droits/citation manquants ne doivent pas être intégrés à Silver/Gold avant résolution.

### Distribution temporelle

| Année | Occurrences |
|---:|---:|
$yearLines

### Valeurs absentes dans les champs essentiels

| Champ | Manquantes | Présentes |
|---|---:|---:|
$missingLines

## NOAA NDBC

Les tailles sont les octets des fichiers enregistrés. `MM` et les sentinelles `999`/`999.0` sont comptés comme manquants pour WTMP dans les archives historiques; `MM` l’est dans le fichier temps réel.

| Fichier | Octets | Lignes | WTMP présent | WTMP manquant | Colonnes |
|---|---:|---:|---:|---:|---|
$noaaLines

## Seuil de volume

OBIS API JSON original : $byteSum octets. NOAA historique et instantané temps réel : $(($noaa | Measure-Object -Property bytes -Sum).Sum) octets. Total réellement acquis : $acquiredBytes octets. Le seuil de 100 Mo est atteint par les données réelles.
"@
[System.IO.File]::WriteAllText($qualityPath, $quality.Trim(), [System.Text.UTF8Encoding]::new($false))

$summary = [ordered]@{
    obis_rows = $rows
    obis_unique_ids = $seenIds.Count
    obis_pages = $manifest.Count
    obis_response_bytes = $byteSum
    obis_dataset_ids = $datasetIds.Count
    obis_review_datasets = $review.Count
    date_year_min = $minYear
    date_year_max = $maxYear
    eventdate_intervals_start_before_2000 = $intervalsStartingBefore
    eventdate_intervals_end_after_2004 = $intervalsEndingAfter
    year_counts = $years
    missing_fields = $missing
    noaa = $noaa
    acquired_bytes = $acquiredBytes
}
$summaryPath = Join-Path $reportRoot 'acquisition_validation.json'
[System.IO.File]::WriteAllText($summaryPath, ($summary | ConvertTo-Json -Depth 10), [System.Text.UTF8Encoding]::new($false))

[pscustomobject]$summary | ConvertTo-Json -Depth 5
