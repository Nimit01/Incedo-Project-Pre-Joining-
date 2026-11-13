$ErrorActionPreference = 'Stop'
$moduleRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$buildDir = Join-Path $moduleRoot 'build\llvm'
$demo = Join-Path $buildDir 'auto_profile_llvm.exe'
$reportPath = Join-Path $moduleRoot 'reports\sample_runs\latest_profile_llvm.json'
if (-not (Test-Path $demo)) { throw 'Build the LLVM-instrumented demo first with scripts\build_llvm_instrumented.ps1.' }
$env:PATH = $buildDir + ';' + $env:PATH
Push-Location $moduleRoot
try {
    $output = & $demo
    $exitCode = $LASTEXITCODE
    $output | ForEach-Object { Write-Output $_ }
    if ($exitCode -ne 0) { throw "LLVM-instrumented demo exited with code $exitCode" }
    $text = $output -join "`n"
    if ($text -notmatch 'compute_task: calls=4 total_ms=') { throw 'Expected four automatic compute_task calls were not recorded' }
    $oneCalls = [regex]::Matches($text, '(delay_task|memory_task|run_workload): calls=2 total_ms=')
    if ($oneCalls.Count -ne 3) { throw 'Expected two automatic calls for each of three other functions' }
    if ($text -notmatch 'Memory: alloc_calls=2 realloc_calls=0 free_calls=2 allocated_bytes=48 freed_bytes=48 outstanding_bytes=0 peak_bytes=24') {
        throw 'Automatic hook demo memory totals did not match'
    }
    if (-not (Test-Path $reportPath)) { throw "LLVM-instrumented JSON report not created: $reportPath" }
    $report = Get-Content -Raw $reportPath | ConvertFrom-Json
    if ($report.functions.Count -ne 4) { throw 'Automatic JSON should contain four instrumented functions' }
    $callCounts = @($report.functions | ForEach-Object { [int]$_.calls } | Sort-Object)
    if (($callCounts -join ',') -ne '2,2,2,4') { throw 'Automatic JSON call counts did not match expected instrumentation' }
    if (($report.functions.name | Sort-Object) -join ',' -ne 'compute_task,delay_task,memory_task,run_workload') {
        throw 'Automatic JSON function names did not match the registered symbol map'
    }
    $slowFunctions = @($report.functions | Where-Object { [int]$_.calls -eq 2 -and [double]$_.max_ms -ge 75.0 })
    if ($slowFunctions.Count -ne 2) { throw 'Expected the delayed function and its caller to exceed the documented 75 ms slow-call threshold' }
    if (($slowFunctions.name | Sort-Object) -join ',' -ne 'delay_task,run_workload') {
        throw 'Slow-call attribution did not identify delay_task and run_workload'
    }
    foreach ($function in $slowFunctions) {
        Write-Output ("SLOW: {0} max_ms={1:N3} threshold_ms=75.000" -f $function.name, [double]$function.max_ms)
    }
    if ($report.memory.outstanding_bytes -ne 0 -or $report.memory.peak_bytes -ne 24) {
        throw 'Automatic JSON memory values did not match'
    }
    Write-Output 'PASS: compiler-inserted x64 hooks, slow-call threshold, JSON, and memory totals matched.'
}
finally {
    Pop-Location
}
