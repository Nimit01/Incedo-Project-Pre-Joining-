$ErrorActionPreference = 'Stop'

$moduleRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $moduleRoot
$transcriptPath = Join-Path $moduleRoot 'reports\processed\cisco_pipeline_run_2026-11-12.txt'
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $transcriptPath) | Out-Null
Set-Content -LiteralPath $transcriptPath -Value "Cisco telemetry analytics run $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz')`r`nPowerShell: $($PSVersionTable.PSVersion)`r`n" -Encoding utf8

function Invoke-PythonStep {
    param(
        [Parameter(Mandatory)][string]$Title,
        [Parameter(Mandatory)][string[]]$CommandArgs
    )
    "== $Title ==" | Tee-Object -FilePath $transcriptPath -Append
    & py -3.13 @CommandArgs 2>&1 | Tee-Object -FilePath $transcriptPath -Append
    $stepExitCode = $LASTEXITCODE
    if ($stepExitCode -ne 0) { throw "$Title failed with exit code $stepExitCode" }
}

Invoke-PythonStep 'Unit and integration tests' @('-m', 'unittest', 'discover', '-s', 'tests', '-v')
Invoke-PythonStep 'Stream and normalize Cisco source telemetry' @(
    '.\src\cisco_telemetry.py',
    '--input', '.\data\raw\cisco_ie\bgpclear.csv.zip',
    '--events', '.\data\raw\cisco_ie\bgpclear_ground_truth.txt',
    '--output', '.\data\processed\cisco_bgpclear_metrics.csv',
    '--summary', '.\reports\processed\cisco_bgpclear_summary.json'
)
Invoke-PythonStep 'Detect candidates and compare source event windows' @(
    '.\src\cisco_anomaly.py',
    '--input', '.\data\processed\cisco_bgpclear_metrics.csv',
    '--output', '.\reports\processed\cisco_bgpclear_anomalies.json',
    '--threshold', '3.5'
)
Invoke-PythonStep 'Generate HTML report' @(
    '.\src\cisco_report_builder.py',
    '--metrics', '.\data\processed\cisco_bgpclear_metrics.csv',
    '--summary', '.\reports\processed\cisco_bgpclear_summary.json',
    '--anomalies', '.\reports\processed\cisco_bgpclear_anomalies.json',
    '--output', '.\reports\processed\cisco_bgpclear_report.html'
)
'== Cisco analytics pipeline completed ==' | Tee-Object -FilePath $transcriptPath -Append

