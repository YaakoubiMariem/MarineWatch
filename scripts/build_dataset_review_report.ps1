$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$csvPath = Join-Path $projectRoot 'reports/obis_dataset_review_required.csv'
$reportPath = Join-Path $projectRoot 'reports/obis_dataset_exclusions.md'
$rows = @(Import-Csv -LiteralPath $csvPath)
foreach ($row in $rows) {
    $noRights = [string]::IsNullOrWhiteSpace([string]$row.intellectualrights)
    $noCitation = [string]::IsNullOrWhiteSpace([string]$row.citation)
    if ($noRights -and $noCitation) { $reason = 'Droits/licence absents; citation absente' }
    elseif ($noRights) { $reason = 'Droits/licence absents' }
    elseif ($noCitation) { $reason = 'Citation absente' }
    else { $reason = 'Droits/licence et citation présents mais à vérifier sur la page source' }
    $row.review_reason = $reason
}
$csvText = @($rows | ConvertTo-Csv -NoTypeInformation) -join "`r`n"
[System.IO.File]::WriteAllText($csvPath, $csvText + "`r`n", [System.Text.UTF8Encoding]::new($false))

$counts = @($rows | Group-Object review_reason | Sort-Object Name | ForEach-Object { "- **$($_.Name)** : $($_.Count)" }) -join "`r`n"
$details = @($rows | Sort-Object title | ForEach-Object {
    "| $($_.dataset_id) | $($_.title -replace '\|','\\|') | [$($_.url)]($($_.url)) | $($_.review_reason) |"
}) -join "`r`n"
$report = @"
# Datasets OBIS exclus des tables organisées en attente de revue

Ce rapport est construit depuis `reports/obis_dataset_review_required.csv` et les champs de métadonnées réellement acquis. Aucun droit ou texte de citation n’est déduit ou inventé. Ces jeux restent conservés dans les réponses brutes OBIS mais sont exclus des tables Silver/Gold jusqu’à vérification des pages source.

## Synthèse

- Datasets concernés : **$($rows.Count)**.
$counts

## Liste et provenance

| dataset_id | Jeu | Page source | Motif |
|---|---|---|---|
$details
"@
[System.IO.File]::WriteAllText($reportPath, $report.Trim() + "`r`n", [System.Text.UTF8Encoding]::new($false))
Write-Output "Mis à jour : $csvPath"
Write-Output "Créé : $reportPath"
Write-Output "Jeux à revoir : $($rows.Count)"
