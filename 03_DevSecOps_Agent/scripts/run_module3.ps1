$ErrorActionPreference = 'Stop'
$moduleRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $moduleRoot
$logPath = Join-Path $moduleRoot ("reports\validation\module3_validation_{0}.txt" -f (Get-Date -Format 'yyyy-MM-dd_HHmmss'))
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $logPath) | Out-Null
Set-Content -LiteralPath $logPath -Value "Module 3 verification $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz')`r`nPowerShell: $($PSVersionTable.PSVersion)`r`n" -Encoding utf8

function Invoke-PythonStep {
    param([Parameter(Mandatory)][string]$Title, [Parameter(Mandatory)][string[]]$CommandArgs)
    "== $Title ==" | Tee-Object -FilePath $logPath -Append
    & py -3.13 @CommandArgs 2>&1 | Tee-Object -FilePath $logPath -Append
    $stepExitCode = $LASTEXITCODE
    if ($stepExitCode -ne 0) { throw "$Title failed with exit code $stepExitCode" }
}

Invoke-PythonStep 'Module 3 unit tests' @('-m', 'unittest', 'discover', '-s', 'tests', '-v')
Invoke-PythonStep 'Local scanner orchestration' @('.\agent\scanner_agent.py', '--module-root', $moduleRoot)

'Module 3 verification finished; findings are expected in the deliberately vulnerable fixture.' | Tee-Object -FilePath $logPath -Append
