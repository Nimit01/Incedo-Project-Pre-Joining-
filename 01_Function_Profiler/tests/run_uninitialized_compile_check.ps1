$ErrorActionPreference = 'Stop'
$moduleRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$buildDir = Join-Path $moduleRoot 'build'
$source = Join-Path $moduleRoot 'examples\memory_errors\uninitialized_local.c'
$object = Join-Path $buildDir 'uninitialized_local.obj'
$reportPath = Join-Path $moduleRoot 'reports\diagnostics\uninitialized_compile_2026-11-12.txt'
if (-not (Get-Command cl -ErrorAction SilentlyContinue)) {
    throw 'Open Developer PowerShell for VS 2022 before running this check.'
}
New-Item -ItemType Directory -Force $buildDir, (Split-Path $reportPath -Parent) | Out-Null
Push-Location $moduleRoot
try {
    $compilerOutput = & cl /nologo /W4 /TC /c $source "/Fo:$object" 2>&1
    $exitCode = $LASTEXITCODE
    $compilerOutput | ForEach-Object { Write-Output $_ }
    $compilerOutput | Set-Content -Encoding UTF8 $reportPath
    if ($exitCode -ne 0) { throw "Uninitialized-value fixture compile failed: $exitCode" }
    $text = $compilerOutput -join "`n"
    if ($text -notmatch 'warning C4700') {
        throw 'Expected MSVC C4700 uninitialized-local warning was not observed.'
    }
    Write-Output "PASS: MSVC emitted C4700 for the intentional uninitialized local. Output: $reportPath"
}
finally {
    Pop-Location
}
