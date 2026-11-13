# Module 1 evidence index

All evidence listed below comes from an actual build or run. Timing values vary between executions.

## Live profiler outputs

- `../../01_Function_Profiler/reports/sample_runs/latest_profile_llvm.json` — compiler-instrumented x64 run with registered C function names.
- `../../01_Function_Profiler/reports/sample_runs/latest_profile_from_launcher.json` — fresh run started by the PowerShell launch controller.
- `../../01_Function_Profiler/reports/sample_runs/clean_copy_validation_2026-11-12_003839.txt` — latest transcript of source-only build, instrumentation test, launcher test and ASan test.
- `../../01_Function_Profiler/reports/sample_runs/milestone_runs_2026-11-11_to_2026-11-12.txt` — accumulated milestone results and test observations.

## Memory diagnostic outputs

- `../../01_Function_Profiler/reports/diagnostics/asan_use_after_free_2026-11-11.txt` — actual AddressSanitizer use-after-free report.
- `../../01_Function_Profiler/reports/diagnostics/windows_memory_diagnostics_2026-11-11.txt` — actual MSVC CRT debug-heap leak and C4700 compile-warning checks.
- `../../01_Function_Profiler/reports/diagnostics/uninitialized_compile_2026-11-12.txt` — latest actual C4700 compile-time warning; it is not a runtime finding.
- `../../01_Function_Profiler/reports/diagnostics/drmemory_uninitialized_attempt_2026-11-12.txt` — failed runtime-tool compatibility attempt; it is explicitly not a positive finding.

## Reproduction commands

From the project root in PowerShell:

```powershell
Set-Location .\01_Function_Profiler
.\scripts\build_llvm_instrumented.ps1
.\tests\run_llvm_instrumentation_test.ps1
.\tests\run_launcher_test.ps1
.\tests\run_asan_use_after_free.ps1
.\tests\run_clean_copy_validation.ps1
```

For MSVC checks, run from Developer PowerShell for Visual Studio 2022:

```powershell
.\scripts\build.ps1
.\tests\run_milestone_tests.ps1
.\tests\run_crt_leak_test.ps1
.\tests\run_uninitialized_compile_check.ps1
```

## Visual evidence

Screenshots and the screen-recorded module demonstration have not been captured yet. They remain outstanding; no illustrative images are presented as actual run evidence.
