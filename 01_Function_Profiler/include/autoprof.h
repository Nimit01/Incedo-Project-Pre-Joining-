#ifndef AUTOPROF_H
#define AUTOPROF_H

#include <stddef.h>

#ifdef AUTOPROF_BUILD
#define AUTOPROF_API __declspec(dllexport)
#else
#define AUTOPROF_API __declspec(dllimport)
#endif

#ifdef __cplusplus
extern "C" {
#endif

/* Explicitly bracket a function call to record its elapsed time. */
AUTOPROF_API void autoprof_enter(const char *function_name);
AUTOPROF_API void autoprof_exit(const char *function_name);

/* Internal hooks for compatible compiler-instrumented targets. */
AUTOPROF_API void autoprof_hook_enter(const void *call_site);
AUTOPROF_API void autoprof_hook_exit(void);

/* Optionally map compiler-hook addresses to source-level names before execution. */
AUTOPROF_API int autoprof_register_function_name(const void *function_address,
                                                  const char *function_name);

/* Track allocations made through this API; ordinary malloc is not intercepted. */
AUTOPROF_API void *autoprof_malloc(size_t size);
AUTOPROF_API void *autoprof_calloc(size_t count, size_t size);
AUTOPROF_API void *autoprof_realloc(void *pointer, size_t size);
AUTOPROF_API void autoprof_free(void *pointer);

/* Export accumulated timing and tracked-memory totals as JSON. Returns 1 on success. */
AUTOPROF_API int autoprof_export_json(const char *output_path);

/* Print function timing and supported-allocation totals to stdout. */
AUTOPROF_API void autoprof_print_summary(void);

#ifdef __cplusplus
}
#endif
#endif

