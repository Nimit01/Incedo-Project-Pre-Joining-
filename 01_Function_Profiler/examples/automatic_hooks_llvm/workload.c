#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include "autoprof.h"

#if defined(__clang__) || defined(__GNUC__)
#define SAMPLE_NO_INSTRUMENT __attribute__((no_instrument_function))
#else
#define SAMPLE_NO_INSTRUMENT
#endif

static void compute_task(void)
{
    volatile unsigned long total = 0;
    unsigned long i;
    for (i = 0; i < 500000UL; ++i) total += i;
    (void)total;
}

static void delay_task(void)
{
    Sleep(80);
}

static void memory_task(void)
{
    void *block = autoprof_malloc(24);
    if (block != NULL) autoprof_free(block);
}

void run_workload(void)
{
    compute_task();
    compute_task();
    delay_task();
    memory_task();
}

SAMPLE_NO_INSTRUMENT int register_workload_function_names(void)
{
    return autoprof_register_function_name((const void *)compute_task, "compute_task")
        && autoprof_register_function_name((const void *)delay_task, "delay_task")
        && autoprof_register_function_name((const void *)memory_task, "memory_task")
        && autoprof_register_function_name((const void *)run_workload, "run_workload");
}
