$ErrorActionPreference = 'Stop'
$moduleRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$demo = Join-Path $moduleRoot 'build\profiler_demo.exe'
$buildDir = Split-Path $demo -Parent
$reportPath = Join-Path $moduleRoot 'reports\sample_runs\latest_profile.json'
if (-not (Test-Path $demo)) { throw "Build the demo first: $demo" }
$env:PATH = $buildDir + ';' + $env:PATH
Push-Location $moduleRoot
try {
    $output = & $demo
    $exitCode = $LASTEXITCODE
    $output | ForEach-Object { Write-Output $_ }
    if ($exitCode -ne 0) { throw "Demo exited with code $exitCode" }
    $text = $output -join "`n"
    if ($text -notmatch 'fast_work: calls=3 total_ms=\d+(\.\d+)?') { throw 'fast_work timing record missing' }
    if ($text -notmatch 'slow_work: calls=2 total_ms=\d+(\.\d+)?') { throw 'slow_work timing record missing' }
    if ($text -notmatch 'recursive_work: calls=3 total_ms=\d+(\.\d+)?') { throw 'recursive_work timing record missing' }
    if ($text -notmatch 'threaded_work: calls=10 total_ms=\d+(\.\d+)?') { throw 'threaded_work timing record missing or lost concurrent calls' }
    if ($text -notmatch 'Memory: alloc_calls=12 realloc_calls=1 free_calls=12 allocated_bytes=240 freed_bytes=240 outstanding_bytes=0 peak_bytes=64') {
        throw 'Tracked memory counters did not match expected values'
    }
    if (-not (Test-Path $reportPath)) { throw "JSON report not created: $reportPath" }
    $report = Get-Content -Raw $reportPath | ConvertFrom-Json
    if ($report.functions.Count -ne 4) { throw 'JSON report should contain four function records' }
    if (($report.functions.name -join ',') -ne 'fast_work,slow_work,recursive_work,threaded_work') {
        throw 'JSON function names did not match'
    }
    if ($report.functions[0].calls -ne 3 -or $report.functions[0].average_ms -le 0 -or
        $report.functions[0].min_ms -le 0 -or $report.functions[0].min_ms -gt $report.functions[0].average_ms -or
        $report.functions[0].max_ms -lt $report.functions[0].average_ms) {
        throw 'JSON fast_work timing statistics did not match'
    }
    if ($report.functions[1].calls -ne 2 -or $report.functions[1].min_ms -lt 100 -or
        $report.functions[1].min_ms -gt $report.functions[1].average_ms -or
        $report.functions[1].max_ms -lt $report.functions[1].average_ms) {
        throw 'JSON slow_work timing statistics did not match'
    }
    # QueryPerformanceCounter may return the same tick around an ultra-short
    # recursive call on some systems, so a zero minimum is valid. Require a
    # positive observed maximum and keep the min/max ordering check.
    if ($report.functions[2].calls -ne 3 -or $report.functions[2].min_ms -lt 0 -or
        $report.functions[2].max_ms -le 0 -or $report.functions[2].max_ms -lt $report.functions[2].min_ms) {
        throw 'JSON recursive timing statistics did not match'
    }
    if ($report.functions[3].calls -ne 10 -or $report.functions[3].min_ms -le 0 -or
        $report.functions[3].max_ms -lt $report.functions[3].min_ms) {
        throw 'JSON threaded timing statistics did not match concurrent calls'
    }
    if ($report.memory.alloc_calls -ne 12 -or $report.memory.realloc_calls -ne 1 -or $report.memory.free_calls -ne 12 -or
        $report.memory.allocated_bytes -ne 240 -or $report.memory.freed_bytes -ne 240 -or
        $report.memory.outstanding_bytes -ne 0 -or $report.memory.peak_bytes -ne 64) {
        throw 'JSON memory values did not match the controlled sample'
    }
    Write-Output 'PASS: timing statistics, recursion, concurrent calls, allocation counters, and JSON matched.'
}
finally {
    Pop-Location
}

