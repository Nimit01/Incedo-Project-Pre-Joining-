$ErrorActionPreference = 'Stop'
$moduleRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$projectRoot = if ([string]::IsNullOrWhiteSpace($env:AUTOPROF_PROJECT_ROOT)) {
    (Resolve-Path (Join-Path $moduleRoot '..')).Path
} else {
    (Resolve-Path $env:AUTOPROF_PROJECT_ROOT).Path
}
$toolchain = Join-Path $projectRoot 'tools\llvm-mingw-20261104-ucrt-x86_64'
$clang = Join-Path $toolchain 'bin\clang.exe'
$runtimeDir = Join-Path $toolchain 'lib\clang\23\lib\windows'
$buildDir = Join-Path $moduleRoot 'build\llvm'
$exe = Join-Path $buildDir 'asan_use_after_free.exe'
$logPath = Join-Path $moduleRoot 'reports\diagnostics\asan_use_after_free_2026-11-11.txt'
if (-not (Test-Path $clang)) { throw "LLVM-MinGW clang is missing: $clang" }
New-Item -ItemType Directory -Force $buildDir, (Split-Path $logPath -Parent) | Out-Null
Push-Location $moduleRoot
try {
    & $clang -g -O0 -fsanitize=address examples\memory_errors\use_after_free.c -o build\llvm\asan_use_after_free.exe
    if ($LASTEXITCODE -ne 0) { throw "ASan fixture build failed: $LASTEXITCODE" }
    $env:PATH = $runtimeDir + ';' + (Join-Path $toolchain 'bin') + ';' + $buildDir + ';' + $env:PATH
    $previousErrorActionPreference = $ErrorActionPreference
    try {
        # The expected AddressSanitizer report is written to stderr. In Windows PowerShell 5.1,
        # ErrorActionPreference=Stop turns redirected native stderr into a terminating error.
        $ErrorActionPreference = 'Continue'
        $diagnostic = & $exe 2>&1
        $exitCode = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $previousErrorActionPreference
    }
    $diagnostic | Set-Content -Encoding utf8 $logPath
    $diagnostic | ForEach-Object { Write-Output $_ }
    if ($exitCode -eq 0) { throw 'ASan fixture unexpectedly exited successfully.' }
    $text = $diagnostic -join "`n"
    if ($text -notmatch 'heap-use-after-free' -or $text -notmatch 'use_after_free.c:16') {
        throw "Expected ASan heap-use-after-free report was not observed. Full output: $logPath"
    }
    Write-Output "PASS: AddressSanitizer reported the intentional use-after-free. Exit code: $exitCode"
}
finally {
    Pop-Location
}
