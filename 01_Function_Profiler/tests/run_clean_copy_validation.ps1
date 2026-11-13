$ErrorActionPreference = 'Stop'
$moduleRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$projectRoot = (Resolve-Path (Join-Path $moduleRoot '..')).Path
$validationId = Get-Date -Format 'yyyy-MM-dd_HHmmss'
$validationRoot = Join-Path $projectRoot "work\module1_clean_validation_$validationId"
$cleanModule = Join-Path $validationRoot '01_Function_Profiler'
$transcriptPath = Join-Path $moduleRoot "reports\sample_runs\clean_copy_validation_$validationId.txt"
if (Test-Path -LiteralPath $validationRoot) {
    throw "Refusing to overwrite an existing validation folder: $validationRoot"
}
New-Item -ItemType Directory -Force $cleanModule, (Split-Path $transcriptPath -Parent) | Out-Null

Start-Transcript -LiteralPath $transcriptPath -Force | Out-Null
try {
    & robocopy.exe $moduleRoot $cleanModule /E /XD build dist reports /XF *.obj *.pdb *.ilk
    if ($LASTEXITCODE -ge 8) { throw "Source-only copy failed with robocopy exit code $LASTEXITCODE" }
    New-Item -ItemType Directory -Force `
        (Join-Path $cleanModule 'reports\sample_runs'), `
        (Join-Path $cleanModule 'reports\diagnostics') | Out-Null

    $env:AUTOPROF_PROJECT_ROOT = $projectRoot
    Push-Location $cleanModule
    try {
        Write-Output 'Building the copied module from source-only files.'
        & .\scripts\build_llvm_instrumented.ps1
        & .\tests\run_llvm_instrumentation_test.ps1
        & .\tests\run_launcher_test.ps1
        & .\tests\run_asan_use_after_free.ps1
    Write-Output 'PASS: clean source copy built and passed instrumentation, launcher, and ASan checks.'
    }
    finally {
        Pop-Location
        Remove-Item Env:\AUTOPROF_PROJECT_ROOT -ErrorAction SilentlyContinue
    }
    Write-Output "Clean validation copy: $cleanModule"
}
finally {
    Stop-Transcript | Out-Null
}
