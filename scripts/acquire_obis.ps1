param(
    [int]$PageSize = 10000
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$projectRoot = Split-Path -Parent $PSScriptRoot
$queryPath = Join-Path $projectRoot 'preflight/OBIS_pilot_query.json'
$rawRoot = Join-Path $projectRoot 'data/raw/obis'
$pagesRoot = Join-Path $rawRoot 'api_pages'
$manifestPath = Join-Path $rawRoot 'manifest.csv'
$datasetMetadataPath = Join-Path $rawRoot 'dataset_metadata.json'
$queryOutPath = Join-Path $rawRoot 'query.json'

if (-not (Test-Path -LiteralPath $queryPath -PathType Leaf)) {
    throw "Missing preflight query: $queryPath"
}
if (Test-Path -LiteralPath $rawRoot) {
    $existing = @(Get-ChildItem -LiteralPath $rawRoot -Force -Recurse -ErrorAction Stop)
    if ($existing.Count -gt 0) {
        throw "Refusing to overwrite existing OBIS raw data under $rawRoot"
    }
}

$query = Get-Content -LiteralPath $queryPath -Raw | ConvertFrom-Json
$baseUrl = $query.requestUrl -replace '&size=100$', ''
if ($baseUrl -eq $query.requestUrl) {
    throw 'The preflight request URL did not end with the expected pilot size.'
}

New-Item -ItemType Directory -Path $pagesRoot -Force | Out-Null
$queryOut = [ordered]@{
    source = 'OBIS API v3 GET /occurrence'
    startdate = $query.startdate
    enddate = $query.enddate
    geometrySource = $query.geometrySource
    geometryMethod = $query.geometryMethod
    exclude = $query.exclude
    pagination = 'after=<last occurrence UUID>; size=10000'
    pageSize = $PageSize
    expectedTotal = [int]$query.totalMatches
    baseRequestUrl = $baseUrl
    responseFormat = 'Unmodified API JSON response bodies are retained page by page.'
}
[System.IO.File]::WriteAllText($queryOutPath, ($queryOut | ConvertTo-Json -Depth 6), [System.Text.UTF8Encoding]::new($false))

$http = [System.Net.Http.HttpClient]::new()
$http.Timeout = [TimeSpan]::FromMinutes(3)
$allIds = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
$datasetIds = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
$manifest = [System.Collections.Generic.List[object]]::new()
$cursor = $null
$downloaded = 0
$pageNumber = 0
$expectedTotal = [int]$query.totalMatches

try {
    while ($downloaded -lt $expectedTotal) {
        $pageNumber++
        $url = "$baseUrl&size=$PageSize"
        if ($cursor) {
            $url += '&after=' + [System.Uri]::EscapeDataString($cursor)
        }

        $body = $null
        $response = $null
        $lastError = $null
        for ($attempt = 1; $attempt -le 4; $attempt++) {
            try {
                $response = $http.GetAsync($url).GetAwaiter().GetResult()
                if (-not $response.IsSuccessStatusCode) {
                    $status = [int]$response.StatusCode
                    $responseBody = $response.Content.ReadAsStringAsync().GetAwaiter().GetResult()
                    throw "OBIS HTTP $status on page $pageNumber. $responseBody"
                }
                $body = $response.Content.ReadAsByteArrayAsync().GetAwaiter().GetResult()
                break
            }
            catch {
                $lastError = $_
                if ($attempt -lt 4) {
                    Start-Sleep -Seconds ([Math]::Min(30, [Math]::Pow(2, $attempt)))
                }
            }
            finally {
                if ($response) {
                    $response.Dispose()
                    $response = $null
                }
            }
        }
        if (-not $body) {
            throw "Could not retrieve page $pageNumber after retries: $lastError"
        }

        $jsonText = [System.Text.Encoding]::UTF8.GetString($body)
        $page = $jsonText | ConvertFrom-Json -Depth 100
        if ([int]$page.total -ne $expectedTotal) {
            throw "Total changed on page ${pageNumber}: expected $expectedTotal, got $($page.total)"
        }
        $records = @($page.results)
        if ($records.Count -eq 0) {
            throw "OBIS returned an empty page before $expectedTotal records were retrieved."
        }

        $firstId = [string]$records[0].id
        $lastId = [string]$records[-1].id
        foreach ($record in $records) {
            if (-not $record.id) {
                throw "Missing occurrence UUID on page $pageNumber."
            }
            if (-not $allIds.Add([string]$record.id)) {
                throw "Duplicate occurrence UUID $($record.id) on page $pageNumber."
            }
            if ($record.dataset_id) {
                [void]$datasetIds.Add([string]$record.dataset_id)
            }
        }

        $pageFile = 'page_{0:D4}.json' -f $pageNumber
        $pagePath = Join-Path $pagesRoot $pageFile
        if (Test-Path -LiteralPath $pagePath) {
            throw "Refusing to overwrite existing page $pagePath"
        }
        [System.IO.File]::WriteAllBytes($pagePath, $body)
        $sha = (Get-FileHash -LiteralPath $pagePath -Algorithm SHA256).Hash.ToLowerInvariant()
        $manifest.Add([pscustomobject]@{
            page = $pageNumber
            file = "api_pages/$pageFile"
            after = $cursor
            first_id = $firstId
            last_id = $lastId
            rows = $records.Count
            bytes = $body.Length
            sha256 = $sha
        })
        $downloaded += $records.Count
        $cursor = $lastId
        Write-Output "Page ${pageNumber}: $($records.Count) rows, $($body.Length) bytes; total $downloaded/$expectedTotal"
    }
}
finally {
    $http.Dispose()
}

if ($downloaded -ne $expectedTotal) {
    throw "Downloaded $downloaded rows, expected $expectedTotal."
}

$manifestCsv = @($manifest | ConvertTo-Csv -NoTypeInformation)
[System.IO.File]::WriteAllText($manifestPath, ($manifestCsv -join "`r`n"), [System.Text.UTF8Encoding]::new($false))

$datasetUrl = 'https://api.obis.org/v3/dataset?datasetid=' + [System.Uri]::EscapeDataString((@($datasetIds) -join ',')) + '&size=' + $datasetIds.Count
$datasetResponse = Invoke-RestMethod -Uri $datasetUrl -TimeoutSec 120
if (@($datasetResponse.results).Count -ne $datasetIds.Count) {
    throw "Expected metadata for $($datasetIds.Count) datasets, got $(@($datasetResponse.results).Count)."
}
[System.IO.File]::WriteAllText($datasetMetadataPath, ($datasetResponse.results | ConvertTo-Json -Depth 30), [System.Text.UTF8Encoding]::new($false))

$rawBytes = 0L
foreach ($entry in $manifest) {
    $rawBytes += [long]$entry.bytes
}

[pscustomobject]@{
    expected = $expectedTotal
    downloaded = $downloaded
    unique_occurrence_ids = $allIds.Count
    pages = $manifest.Count
    raw_response_bytes = $rawBytes
    dataset_ids = $datasetIds.Count
    raw_root = $rawRoot
    manifest = $manifestPath
    dataset_metadata = $datasetMetadataPath
} | Format-List
