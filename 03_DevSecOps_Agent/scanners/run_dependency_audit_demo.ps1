$ErrorActionPreference = 'Stop'

$moduleRoot = Split-Path -Parent $PSScriptRoot
$auditor = Join-Path $moduleRoot '.venv\Scripts\pip-audit.exe'
$manifest = Join-Path $moduleRoot 'test_repository\requirements-vulnerable.txt'
$reportDir = Join-Path $moduleRoot 'reports\scanner_runs'
$jsonReport = Join-Path $reportDir 'pip_audit_vulnerable.json'
$textReport = Join-Path $reportDir 'pip_audit_vulnerable.txt'

if (-not (Test-Path -LiteralPath $auditor)) { throw "pip-audit not installed: $auditor" }
New-Item -ItemType Directory -Force -Path $reportDir | Out-Null

$output = & $auditor -r $manifest --disable-pip --no-deps --vulnerability-service osv `
    --timeout 10 --desc off --aliases off --progress-spinner off `
    --format json --output $jsonReport 2>&1
$scannerExit = $LASTEXITCODE
$output | Out-File -LiteralPath $textReport -Encoding utf8

if ($scannerExit -notin @(0, 1)) {
    throw "pip-audit failed unexpectedly with exit code $scannerExit. See $textReport"
}
if (-not (Test-Path -LiteralPath $jsonReport)) { throw "pip-audit did not create JSON: $jsonReport" }

$parsed = Get-Content -Raw -LiteralPath $jsonReport | ConvertFrom-Json
$vulnerablePackages = @($parsed.dependencies | Where-Object { @($_.vulns).Count -gt 0 })
$uniqueVulns = @($parsed.dependencies | ForEach-Object { $_.vulns } | Sort-Object -Property id -Unique)
if ($uniqueVulns.Count -lt 1) { throw 'Expected the intentionally old dependency fixture to produce a vulnerability finding.' }

@(
    "pip-audit version: $(& $auditor --version 2>&1 | Select-Object -First 1)"
    "Manifest: $manifest"
    "JSON report: $jsonReport"
    "Vulnerable package records: $($vulnerablePackages.Count)"
    "Unique advisory IDs: $($uniqueVulns.Count)"
    "Scanner exit code: $scannerExit (pip-audit uses 1 when vulnerabilities are found)"
    ''
    'Finding summary:'
    ($uniqueVulns | ForEach-Object { "  $($_.id) - $($_.fix_versions -join ', ')" })
) | Set-Content -LiteralPath (Join-Path $reportDir 'pip_audit_vulnerable_summary.txt') -Encoding utf8

Write-Output "pip-audit found $($uniqueVulns.Count) unique advisory ID(s) across $($vulnerablePackages.Count) vulnerable package record(s)."
Write-Output "JSON: $jsonReport"
Write-Output "Text: $textReport"
