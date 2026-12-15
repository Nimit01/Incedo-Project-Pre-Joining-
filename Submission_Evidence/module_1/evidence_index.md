# Module 1 evidence index

All evidence listed below comes from an actual build or run. Timing values vary between executions.

## Live profiler outputs

- `../../01_Function_Profiler/reports/sample_runs/latest_profile_llvm.json` — compiler-instrumented x64 run with registered C function names.
- `../../01_Function_Profiler/reports/sample_runs/latest_profile_from_launcher.json` — fresh run started by the PowerShell launch controller.
- `../../01_Function_Profiler/reports/sample_runs/clean_copy_validation_2026-11-30_230059.txt` — source-only validation transcript with instrumentation, launcher, and ASan checks.
- `../../01_Function_Profiler/reports/sample_runs/milestone_runs_2026-11-11_to_2026-11-12.txt` — accumulated milestone results and test observations.

## Memory diagnostic outputs

- `../../01_Function_Profiler/reports/diagnostics/asan_use_after_free_2026-11-11.txt` — actual AddressSanitizer use-after-free report.
- `../../01_Function_Profiler/reports/diagnostics/windows_memory_diagnostics_2026-11-11.txt` — actual MSVC CRT debug-heap leak and C4700 compile-warning checks.
- `../../01_Function_Profiler/reports/diagnostics/uninitialized_compile_2026-11-12.txt` — latest actual C4700 compile-time warning; it is not a runtime finding.
- `../../01_Function_Profiler/reports/diagnostics/drmemory_uninitialized_attempt_2026-11-12.txt` — failed runtime-tool compatibility attempt; it is explicitly not a positive finding.
- `../../01_Function_Profiler/reports/diagnostics/valgrind_uninitialized_runtime_2026-11-12.txt` — user-run Ubuntu Memcheck output for an intentional uninitialized stack read.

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

The project-wide screen recording is available at `../../PROJECT_WORKING_VIDEO.mp4`; it demonstrates saved results from all three modules and the Module 3 review path. Per the user-confirmed submission decision, the video serves as visual evidence and separate screenshots from the same recording are omitted as redundant.
