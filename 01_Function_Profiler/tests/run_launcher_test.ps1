$ErrorActionPreference = 'Stop'
$moduleRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$demo = Join-Path $moduleRoot 'dist\auto_profile_llvm.exe'
$reportPath = Join-Path $moduleRoot 'reports\sample_runs\latest_profile_from_launcher.json'
if (-not (Test-Path -LiteralPath $demo)) {
    throw 'Build the LLVM-instrumented demo first with scripts\build_llvm_instrumented.ps1.'
}

& (Join-Path $moduleRoot 'scripts\run_profiled.ps1') -ProgramPath $demo -ReportPath $reportPath
$report = Get-Content -Raw $reportPath | ConvertFrom-Json
if ($report.functions.Count -ne 4) { throw 'Launcher report should contain four named functions.' }
if (($report.functions.name | Sort-Object) -join ',' -ne 'compute_task,delay_task,memory_task,run_workload') {
    throw 'Launcher report function names did not match the instrumented workload.'
}
if ($report.memory.outstanding_bytes -ne 0 -or $report.memory.peak_bytes -ne 24) {
    throw 'Launcher report allocation totals did not match the sample workload.'
}
Write-Output 'PASS: launcher started the instrumented sample and verified its named-function JSON report.'
