$ErrorActionPreference = 'Stop'
$moduleRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$buildDir = Join-Path $moduleRoot 'build'
$source = Join-Path $moduleRoot 'examples\memory_errors\crt_debug_heap_leak.c'
$exe = Join-Path $buildDir 'crt_debug_heap_leak.exe'
if (-not (Get-Command cl -ErrorAction SilentlyContinue)) {
    throw 'Open Developer PowerShell for VS 2022 before running this check.'
}
New-Item -ItemType Directory -Force $buildDir | Out-Null
Push-Location $moduleRoot
try {
    & cl /nologo /W4 /TC /Zi /MDd $source "/Fe:$exe"
    if ($LASTEXITCODE -ne 0) { throw "Leak fixture build failed: $LASTEXITCODE" }
    $commandLine = '"' + $exe + '" 2>&1'
    $diagnostic = & cmd.exe /d /c $commandLine
    $exitCode = $LASTEXITCODE
    $diagnostic | ForEach-Object { Write-Output $_ }
    if ($exitCode -ne 0) { throw "Leak fixture exited unexpectedly: $exitCode" }
    $text = $diagnostic -join "`n"
    if ($text -notmatch 'Detected memory leaks!' -or $text -notmatch '148 bytes long') {
        throw 'Expected 148-byte CRT debug heap leak evidence was not present.'
    }
    if ($text -notmatch 'crt_debug_heap_leak.c\(\d+\)') {
        throw 'CRT leak output did not identify the fixture source line.'
    }
    Write-Output 'PASS: CRT debug heap reported the intentional 148-byte leak and source line.'
}
finally {
    Pop-Location
}
