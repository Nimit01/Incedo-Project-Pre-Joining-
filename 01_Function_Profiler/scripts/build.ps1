$ErrorActionPreference = 'Stop'
$moduleRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
if (-not (Get-Command cl -ErrorAction SilentlyContinue)) {
    throw 'Open Developer PowerShell for VS 2022 before running this build.'
}
New-Item -ItemType Directory -Force (Join-Path $moduleRoot 'build'), (Join-Path $moduleRoot 'dist') | Out-Null
Push-Location $moduleRoot
try {
    & cl /nologo /W4 /TC /LD /D AUTOPROF_BUILD src\autoprof.c /I include /link /OUT:build\autoprof.dll /IMPLIB:build\autoprof.lib
    if ($LASTEXITCODE -ne 0) { throw "DLL build failed: $LASTEXITCODE" }
    & cl /nologo /W4 /TC examples\normal_app\main.c /I include /link /LIBPATH:build autoprof.lib /OUT:build\profiler_demo.exe
    if ($LASTEXITCODE -ne 0) { throw "Demo build failed: $LASTEXITCODE" }
    Copy-Item -Force build\autoprof.dll dist\autoprof.dll
    Copy-Item -Force build\autoprof.lib dist\autoprof.lib
    Copy-Item -Force build\profiler_demo.exe dist\profiler_demo.exe
    Copy-Item -Force include\autoprof.h dist\autoprof.h
    Write-Output 'Build complete. DLL, import library, public header, and demo are in dist\.'
}
finally {
    Pop-Location
}
