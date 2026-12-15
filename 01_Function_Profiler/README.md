# Function Profiler

## In plain English

This is a C library for measuring functions in a program built with the required instrumentation. The bundled sample workloads write call counts and timings to JSON. Allocation totals include only calls made through the profiler wrappers.

## Purpose and scope

This module provides reusable Windows x64 DLL builds for function timing and supported allocation tracking. The primary demo uses compiler-inserted function-entry/exit callbacks from LLVM-MinGW/Clang; a separate sample uses explicit API calls. Both operate on applications built with compatible instrumentation. They do not inspect arbitrary closed-source applications.

## Toolchains

- **Open-source x64 path:** portable LLVM-MinGW/Clang toolchain 2026-11-04, stored locally under the ignored `tools/` folder. The build and test scripts use it for compiler-inserted x64 hooks and AddressSanitizer.
- **MSVC path:** Visual Studio 2022 Build Tools are used for the explicit API sample and Windows CRT debug-heap/C4700 checks. These are optional Windows-specific checks; the x64 automatic-instrumentation path uses LLVM-MinGW.

## Build and run

From the repository root:

```powershell
Set-Location .\01_Function_Profiler
.\scripts\bootstrap_llvm_mingw.ps1
.\scripts\build_llvm_instrumented.ps1
.\tests\run_llvm_instrumentation_test.ps1
.\tests\run_launcher_test.ps1
.\tests\run_clean_copy_validation.ps1
```

The portable LLVM-MinGW build creates `dist\autoprof_llvm.dll`, its import library, and `dist\auto_profile_llvm.exe`. The workload is compiled with `-finstrument-functions`; the app does not call the profiler at every function boundary. A compatible target can register an address/name mapping with `autoprof_register_function_name` before running the instrumented functions. Registered names appear in JSON; unregistered functions fall back to runtime-address identifiers. The sample writes `reports/sample_runs/latest_profile_llvm.json`.

The instrumented sample calls its compute function four times, its delay and allocation functions twice each, and its workload driver twice. It also routes two 24-byte allocations through the library wrappers. The test checks live call counts, JSON timing statistics, and memory totals. It marks two-call entries with a maximum duration of at least 75 ms as slow; in this fixture, those are the delayed function and its inclusive-timing caller.

To launch the packaged demo and choose the JSON output path through the environment, run:

```powershell
.\scripts\run_profiled.ps1 -ProgramPath .\dist\auto_profile_llvm.exe -ReportPath .\reports\sample_runs\manual_launch.json
```

This controller works for compatible instrumented targets that load the profiler DLL and export their profiler report to `AUTOPROF_REPORT_PATH`. It does not inject hooks into arbitrary binaries or provide internal function data for uninstrumented applications.

For the explicit MSVC DLL sample, open **Developer PowerShell for VS 2022** and run:

```powershell
.\scripts\build.ps1
.\tests\run_milestone_tests.ps1
```

This sample validates nested and concurrent calls, plus allocation counters. The distribution directory includes the DLL, import library, public header, and demo.

## Memory diagnostic checks

The open-source LLVM-MinGW/AddressSanitizer check is reproducible with:

```powershell
.\tests\run_asan_use_after_free.ps1
```

It builds and runs an intentionally faulty test-only program. The actual run reported `heap-use-after-free` at line 16 of `examples/memory_errors/use_after_free.c`; the full sanitizer output is saved under `reports/diagnostics/`.

The MSVC-only checks are separate:

```powershell
.\tests\run_crt_leak_test.ps1
.\tests\run_uninitialized_compile_check.ps1
```

The CRT debug-heap fixture reports an intentional 148-byte allocation and source line. C4700 reports an uninitialized local at compile time; it is a compiler warning, not a runtime memory-check result. Its actual output is saved in `reports/diagnostics/uninitialized_compile_2026-11-12.txt`. Dr. Memory was also tried for runtime uninitialized-read detection, but its 32-bit runner crashed before the fixture started, and its bundled 64-bit runner does not support that check. The user subsequently ran the intentional uninitialized-local fixture in an Ubuntu VirtualBox guest with Valgrind 3.18.1 Memcheck. Memcheck reported five errors from five contexts and traced the value to the stack allocation in `main`; the full user-provided output is preserved in `reports/diagnostics/valgrind_uninitialized_runtime_2026-11-12.txt`. This is runtime evidence for detection of the seeded defect, not a clean-memory result or proof of profiler memory safety. Earlier Dr. Memory and host-integration attempts are recorded in `reports/diagnostics/drmemory_uninitialized_attempt_2026-11-12.txt`. See `reports/diagnostics/windows_memory_diagnostics_2026-11-11.txt` and Microsoft's [CRT debug heap documentation](https://learn.microsoft.com/en-us/visualstudio/debugger/crt-debug-heap-details).

The first ASan attempt with MSVC lacked the sanitizer runtime and the installer modification returned code 5007. That failed attempt is retained in `reports/sample_runs/milestone_runs_2026-11-11_to_2026-11-12.txt`; the later LLVM-MinGW ASan run succeeded and is the current diagnostic evidence.

## API and limitations

See [the API reference](docs/api_reference.md) and [architecture note](docs/architecture.md) for the exported C functions and data flow.

- `autoprof_enter(name)` / `autoprof_exit(name)` explicitly bracket a function body.
- `autoprof_malloc`, `autoprof_calloc`, `autoprof_realloc`, and `autoprof_free` track operations routed through these wrappers. Ordinary allocation calls are not intercepted.
- `autoprof_export_json(path)` writes function totals, averages, minimums, maximums, and tracked-memory totals.
- Stats are synchronized across threads. Function call stacks are thread-local and support recursion up to depth 256.
- Fixed-size limits are 64 unique function identifiers and 1,024 tracked allocations. If full, new function entries are ignored and new tracked allocations fail.
- Automatic function hooks require a compatible instrumented build. Function names require explicit address/name registration; otherwise reports retain runtime addresses.
- Timing includes instrumentation overhead; demo timings are not benchmark claims.
