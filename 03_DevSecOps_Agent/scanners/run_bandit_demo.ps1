$ErrorActionPreference = 'Stop'

$moduleRoot = Split-Path -Parent $PSScriptRoot
$projectRoot = Split-Path -Parent $moduleRoot
$bandit = Join-Path $moduleRoot '.venv\Scripts\bandit.exe'
$target = Join-Path $moduleRoot 'test_repository'
$reportDir = Join-Path $moduleRoot 'reports\scanner_runs'
$jsonReport = Join-Path $reportDir 'bandit_sast.json'
$textReport = Join-Path $reportDir 'bandit_sast.txt'

if (-not (Test-Path -LiteralPath $bandit)) { throw "Bandit not installed: $bandit" }
New-Item -ItemType Directory -Force -Path $reportDir | Out-Null

$output = & $bandit -r $target -f json -o $jsonReport 2>&1
$scannerExit = $LASTEXITCODE
$output | Out-File -LiteralPath $textReport -Encoding utf8

if ($scannerExit -notin @(0, 1)) {
    throw "Bandit failed unexpectedly with exit code $scannerExit. See $textReport"
}
if (-not (Test-Path -LiteralPath $jsonReport)) { throw "Bandit did not create JSON: $jsonReport" }

$parsed = Get-Content -Raw -LiteralPath $jsonReport | ConvertFrom-Json
$count = @($parsed.results).Count
if ($count -lt 1) { throw 'Expected the intentionally unsafe fixture to produce findings.' }

@(
    "Bandit version: $(& $bandit --version 2>&1 | Select-Object -First 1)"
    "Target: $target"
    "JSON report: $jsonReport"
    "Findings: $count"
    "Scanner exit code: $scannerExit (Bandit uses 1 when findings are present)"
    ''
    'Finding summary:'
    ($parsed.results | ForEach-Object { "  $($_.test_id) $($_.issue_severity): $($_.issue_text) at $($_.filename):$($_.line_number)" })
) | Set-Content -LiteralPath (Join-Path $reportDir 'bandit_sast_summary.txt') -Encoding utf8

Write-Output "Bandit found $count expected fixture finding(s)."
Write-Output "JSON: $jsonReport"
Write-Output "Text: $textReport"
