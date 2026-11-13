# Function profiler architecture

## Automatic-instrumentation path

```text
Instrumented application code
  -finstrument-functions
        |
        +--> __cyg_profile_func_enter/exit (no-instrument hook module)
                 |
                 +--> profiler DLL: per-thread call stack + monotonic timestamps
                          |
                          +--> synchronized per-function aggregates
                          +--> wrapped allocation totals
                                   |
                                   +--> console summary and JSON export
```

`autoprof_llvm_hooks.c` contains the compiler callback entry points and is not itself instrumented. The callbacks pass function addresses to the DLL. The application can register readable names with `autoprof_register_function_name`; unknown functions retain address identifiers. Timing aggregation is inclusive.

## Explicit-API path

The MSVC example calls `autoprof_enter` and `autoprof_exit` around selected functions. It demonstrates recursion and concurrent calls without compiler-inserted callbacks. Allocation accounting is explicit in both paths through `autoprof_malloc`, `autoprof_calloc`, `autoprof_realloc` and `autoprof_free`.

## External memory diagnostics

The DLL's allocation counters cover only its wrappers. Test-only fixtures use independent platform tools for defects those counters cannot prove: the LLVM-MinGW AddressSanitizer fixture reports a use-after-free, and the MSVC CRT debug heap reports an intentional leak. C4700 reports an uninitialized local at compile time. A runtime uninitialized-read diagnostic was not obtained because the available Dr. Memory Windows runner crashed on this host build; see the diagnostic attempt report.

## Execution boundary

`scripts/run_profiled.ps1` launches an already compatible executable, provides the profiler DLL directory on `PATH`, and sets `AUTOPROF_REPORT_PATH`. The target must have been built with instrumentation, linked to the matching DLL, and programmed to export JSON. The launcher does not inject code into a closed-source or otherwise uninstrumented application.
