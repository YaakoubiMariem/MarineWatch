$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$source = Join-Path $root 'reports\rapport_academique_marinewatch.md'
$target = Join-Path $root 'reports\rapport_academique_marinewatch.pdf'
$converter = Join-Path $PSScriptRoot 'render_academic_report.js'
$node = (Get-Command node -ErrorAction Stop).Source
$edge = 'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
if (-not (Test-Path -LiteralPath $edge)) { throw "Headless Edge is missing: $edge" }
$html = Join-Path $env:TEMP 'marinewatch_academic_report_render.html'
$candidate = Join-Path $env:TEMP ('marinewatch_academic_report_' + [guid]::NewGuid().ToString('N') + '.pdf')
$profile = Join-Path $env:TEMP ('marinewatch_edge_pdf_profile_' + [guid]::NewGuid().ToString('N'))
& $node $converter $source $html
if ($LASTEXITCODE -ne 0) { throw 'Markdown-to-HTML conversion failed.' }
$uri = ([System.Uri]$html).AbsoluteUri
& $edge --headless=new --disable-gpu --disable-extensions --disable-background-networking --no-first-run `
  "--user-data-dir=$profile" --no-pdf-header-footer "--print-to-pdf=$candidate" $uri
if (-not (Test-Path -LiteralPath $candidate) -or (Get-Item -LiteralPath $candidate).Length -lt 5000) {
  throw 'Headless Edge did not create a fresh PDF. The existing PDF was preserved.'
}
Move-Item -LiteralPath $candidate -Destination $target -Force
Write-Output "PDF rendered: $target"
