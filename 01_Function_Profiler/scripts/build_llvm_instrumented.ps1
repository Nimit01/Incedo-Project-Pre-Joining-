$ErrorActionPreference = 'Stop'
$moduleRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$projectRoot = if ([string]::IsNullOrWhiteSpace($env:AUTOPROF_PROJECT_ROOT)) {
    (Resolve-Path (Join-Path $moduleRoot '..')).Path
} else {
    (Resolve-Path $env:AUTOPROF_PROJECT_ROOT).Path
}
$clang = Join-Path $projectRoot 'tools\llvm-mingw-20261104-ucrt-x86_64\bin\clang.exe'
if (-not (Test-Path $clang)) { throw "LLVM-MinGW clang is missing: $clang" }
$buildDir = Join-Path $moduleRoot 'build\llvm'
$distDir = Join-Path $moduleRoot 'dist'
New-Item -ItemType Directory -Force $buildDir, $distDir | Out-Null
Push-Location $moduleRoot
try {
    & $clang -O0 -g -shared -DAUTOPROF_BUILD -I include src\autoprof.c src\autoprof_llvm_hooks.c -o build\llvm\autoprof_llvm.dll '-Wl,--out-implib,build/llvm/libautoprof_llvm.dll.a'
    if ($LASTEXITCODE -ne 0) { throw "LLVM-MinGW DLL build failed: $LASTEXITCODE" }
    & $clang -O0 -g -finstrument-functions -I include -c examples\automatic_hooks_llvm\workload.c -o build\llvm\workload_instrumented.o
    if ($LASTEXITCODE -ne 0) { throw "Instrumented workload compile failed: $LASTEXITCODE" }
    & $clang -O0 -g -I include -c examples\automatic_hooks_llvm\main.c -o build\llvm\main.o
    if ($LASTEXITCODE -ne 0) { throw "Demo driver compile failed: $LASTEXITCODE" }
    & $clang build\llvm\main.o build\llvm\workload_instrumented.o build\llvm\libautoprof_llvm.dll.a -o build\llvm\auto_profile_llvm.exe
    if ($LASTEXITCODE -ne 0) { throw "LLVM-instrumented demo link failed: $LASTEXITCODE" }
    Copy-Item -Force build\llvm\autoprof_llvm.dll dist\autoprof_llvm.dll
    Copy-Item -Force build\llvm\libautoprof_llvm.dll.a dist\libautoprof_llvm.dll.a
    Copy-Item -Force build\llvm\auto_profile_llvm.exe dist\auto_profile_llvm.exe
    Copy-Item -Force include\autoprof.h dist\autoprof.h
    Write-Output 'LLVM-MinGW automatic-instrumentation build complete.'
}
finally {
    Pop-Location
}
