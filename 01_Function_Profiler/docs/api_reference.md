# AutoProf C API reference

## Build products

The Windows x64 build scripts produce two DLL variants:

- `dist/autoprof.dll` for explicit `autoprof_enter` / `autoprof_exit` calls.
- `dist/autoprof_llvm.dll` for compiler-inserted `__cyg_profile_func_enter` / `__cyg_profile_func_exit` hooks.

Include `include/autoprof.h` and link the matching import library. The application must load the matching DLL at runtime. The automatic variant requires the target C source to be compiled with LLVM-MinGW/Clang `-finstrument-functions` and linked to the profiler import library.

## Function APIs

```c
void autoprof_enter(const char *function_name);
void autoprof_exit(const char *function_name);
void autoprof_hook_enter(const void *function_address);
void autoprof_hook_exit(void);
int autoprof_register_function_name(const void *function_address,
                                    const char *function_name);
```

The explicit API brackets a function body. The compiler hooks are called automatically for instrumented functions. `autoprof_register_function_name` lets a compatible application map a hook address to a readable name before that function runs. Unregistered addresses are retained as `addr_...` identifiers. Name registration is capped at 64 entries.

## Supported allocation APIs

```c
void *autoprof_malloc(size_t size);
void *autoprof_calloc(size_t count, size_t size);
void *autoprof_realloc(void *pointer, size_t size);
void autoprof_free(void *pointer);
```

Only operations routed through these wrappers are attributed by AutoProf. Ordinary `malloc`/`free` calls are not intercepted. At most 1,024 live allocation pointers are tracked; if the table is full, a new wrapped allocation is freed and the wrapper returns `NULL`.

## Reporting APIs

```c
int autoprof_export_json(const char *output_path);
void autoprof_print_summary(void);
```

The JSON file has a `functions` array with name, call count, total, average, minimum and maximum elapsed milliseconds, plus a `memory` object with wrapped allocation counts and byte totals. `outstanding_bytes` means wrapped allocations not yet freed through AutoProf; it does not by itself prove a leak.

The sample checks `AUTOPROF_REPORT_PATH` and sends the report there when set. `scripts/run_profiled.ps1` uses this convention to launch the sample. A target program must itself call the export API at a safe point; the launcher does not inject instrumentation or force an unrelated application to produce profiler data.

## Timing and concurrency behavior

Elapsed time uses `QueryPerformanceCounter`. Per-thread call stacks support recursion to depth 256. Aggregated function statistics and allocation tables are protected with Windows SRW locks. Automatic hook time is inclusive: a caller's duration includes time spent in child functions. Instrumentation and lock overhead affect measured durations.

The current API collects from process start until exit; it does not expose a separate init/start/stop/reset session lifecycle. Restart the process for a fresh sample.
