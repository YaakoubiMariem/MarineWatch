$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$noaaRoot = Join-Path $projectRoot 'data/raw/noaa'
$historicalRoot = Join-Path $noaaRoot 'historical'
$realtimeRoot = Join-Path $noaaRoot 'realtime'
New-Item -ItemType Directory -Path $historicalRoot, $realtimeRoot -Force | Out-Null

$files = @()
foreach ($year in 2000..2004) {
    $name = "42001h$year.txt.gz"
    $uri = "https://www.ndbc.noaa.gov/data/historical/stdmet/$name"
    $path = Join-Path $historicalRoot $name
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        $partial = "$path.partial"
        Invoke-WebRequest -Uri $uri -OutFile $partial
        Move-Item -LiteralPath $partial -Destination $path
    }
    $item = Get-Item -LiteralPath $path
    $files += [pscustomobject]@{ file = "historical/$name"; source_url = $uri; bytes = $item.Length; sha256 = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
}

$liveName = '42001.txt'
$liveUri = 'https://www.ndbc.noaa.gov/data/realtime2/42001.txt'
$livePath = Join-Path $realtimeRoot $liveName
if (-not (Test-Path -LiteralPath $livePath -PathType Leaf)) {
    $partial = "$livePath.partial"
    Invoke-WebRequest -Uri $liveUri -OutFile $partial
    Move-Item -LiteralPath $partial -Destination $livePath
}
$liveItem = Get-Item -LiteralPath $livePath
$files += [pscustomobject]@{ file = 'realtime/42001.txt'; source_url = $liveUri; bytes = $liveItem.Length; sha256 = (Get-FileHash -LiteralPath $livePath -Algorithm SHA256).Hash.ToLowerInvariant() }

$manifestPath = Join-Path $noaaRoot 'manifest.csv'
if (Test-Path -LiteralPath $manifestPath) { throw "Refusing to overwrite existing NOAA manifest: $manifestPath" }
[System.IO.File]::WriteAllText($manifestPath, ((@($files | ConvertTo-Csv) -join "`r`n")), [System.Text.UTF8Encoding]::new($false))
Write-Output "NOAA manifest written: $manifestPath"
