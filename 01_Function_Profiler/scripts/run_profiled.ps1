param(
    [string]$ProgramPath,
    [string[]]$Arguments = @(),
    [string]$ReportPath = 'reports\sample_runs\latest_profile_from_launcher.json'
)

$ErrorActionPreference = 'Stop'
$moduleRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$distributionDir = Join-Path $moduleRoot 'dist'
if ([string]::IsNullOrWhiteSpace($ProgramPath)) {
    $ProgramPath = Join-Path $distributionDir 'auto_profile_llvm.exe'
}
if (-not [System.IO.Path]::IsPathRooted($ProgramPath)) {
    $ProgramPath = Join-Path $moduleRoot $ProgramPath
}
$ProgramPath = (Resolve-Path -LiteralPath $ProgramPath).Path
if (-not [System.IO.Path]::IsPathRooted($ReportPath)) {
    $ReportPath = Join-Path $moduleRoot $ReportPath
}
$ReportPath = [System.IO.Path]::GetFullPath($ReportPath)
$reportDirectory = Split-Path -Parent $ReportPath
New-Item -ItemType Directory -Force $reportDirectory | Out-Null

$startInfo = [System.Diagnostics.ProcessStartInfo]::new()
$startInfo.FileName = $ProgramPath
$startInfo.WorkingDirectory = $moduleRoot
$startInfo.UseShellExecute = $false
$startInfo.EnvironmentVariables['AUTOPROF_REPORT_PATH'] = $ReportPath
$startInfo.EnvironmentVariables['PATH'] = $distributionDir + ';' + $startInfo.EnvironmentVariables['PATH']
if ($Arguments.Count -gt 0) {
    $startInfo.Arguments = ($Arguments -join ' ')
}

Write-Output "Launching instrumented target: $ProgramPath"
Write-Output "Profiler report destination: $ReportPath"
$process = [System.Diagnostics.Process]::Start($startInfo)
$process.WaitForExit()
if ($process.ExitCode -ne 0) {
    throw "Profiled target exited with code $($process.ExitCode)."
}
if (-not (Test-Path -LiteralPath $ReportPath)) {
    throw 'Target exited successfully but did not write AUTOPROF_REPORT_PATH. The target must export its profiler report.'
}
Write-Output "Profiler report created: $ReportPath"
