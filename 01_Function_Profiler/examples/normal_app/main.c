#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include "autoprof.h"

static void fast_work(void)
{
    volatile unsigned long value = 0;
    unsigned long i;
    autoprof_enter("fast_work");
    for (i = 0; i < 1000000UL; ++i) value += i;
    (void)value;
    autoprof_exit("fast_work");
}

static void slow_work(void)
{
    autoprof_enter("slow_work");
    Sleep(120);
    autoprof_exit("slow_work");
}

static void recursive_work(unsigned int depth)
{
    autoprof_enter("recursive_work");
    if (depth > 0) recursive_work(depth - 1);
    autoprof_exit("recursive_work");
}

static void threaded_work(void)
{
    void *block;
    autoprof_enter("threaded_work");
    block = autoprof_malloc(16);
    Sleep(2);
    if (block != NULL) autoprof_free(block);
    autoprof_exit("threaded_work");
}
static DWORD WINAPI worker_thread(LPVOID parameter)
{
    unsigned int i;
    (void)parameter;
    for (i = 0; i < 5; ++i) threaded_work();
    return 0;
}

static int run_worker_threads(void)
{
    HANDLE threads[2];
    DWORD wait_result;
    threads[0] = CreateThread(NULL, 0, worker_thread, NULL, 0, NULL);
    if (threads[0] == NULL) return 0;
    threads[1] = CreateThread(NULL, 0, worker_thread, NULL, 0, NULL);
    if (threads[1] == NULL) {
        WaitForSingleObject(threads[0], INFINITE);
        CloseHandle(threads[0]);
        return 0;
    }
    wait_result = WaitForMultipleObjects(2, threads, TRUE, INFINITE);
    CloseHandle(threads[0]);
    CloseHandle(threads[1]);
    return wait_result == WAIT_OBJECT_0;
}
static int tracked_memory_work(void)
{
    unsigned char *block = (unsigned char *)autoprof_calloc(32, sizeof(unsigned char));
    unsigned char *grown;
    if (block == NULL) return 0;
    block[0] = 0x2a;
    grown = (unsigned char *)autoprof_realloc(block, 64);
    if (grown == NULL) {
        autoprof_free(block);
        return 0;
    }
    block = grown;
    autoprof_free(block);
    {
        void *plain = autoprof_malloc(16);
        if (plain == NULL) return 0;
        autoprof_free(plain);
    }
    return 1;
}

int main(void)
{
    const char *report_path = "reports/sample_runs/latest_profile.json";
    fast_work();
    fast_work();
    fast_work();
    slow_work();
    slow_work();
    recursive_work(2);
    if (!run_worker_threads()) return 1;
    if (!tracked_memory_work()) {
        fputs("Tracked allocation failed\n", stderr);
        return 1;
    }
    autoprof_print_summary();
    fflush(stdout);
    if (!autoprof_export_json(report_path)) {
        fprintf(stderr, "Could not write JSON report: %s\n", report_path);
        return 1;
    }
    printf("JSON report: %s\n", report_path);
    return 0;
}






