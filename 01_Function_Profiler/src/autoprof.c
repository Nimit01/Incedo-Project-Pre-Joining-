#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "autoprof.h"

#define MAX_FUNCTIONS 64
#define NAME_CAPACITY 96
#define MAX_ALLOCATIONS 1024
#define MAX_CALL_DEPTH 256

#if defined(_MSC_VER)
#define AUTOPROF_THREAD_LOCAL __declspec(thread)
#else
#define AUTOPROF_THREAD_LOCAL _Thread_local
#endif

typedef struct FunctionStat {
    char name[NAME_CAPACITY];
    unsigned long calls;
    double total_ms;
    double min_ms;
    double max_ms;
} FunctionStat;

typedef struct FunctionNameBinding {
    const void *address;
    char name[NAME_CAPACITY];
} FunctionNameBinding;

typedef struct AllocationRecord {
    void *pointer;
    size_t size;
} AllocationRecord;

typedef struct FunctionFrame {
    int stat_index;
    LARGE_INTEGER started_at;
} FunctionFrame;

static SRWLOCK g_lock = SRWLOCK_INIT;
static INIT_ONCE g_clock_once = INIT_ONCE_STATIC_INIT;
static LARGE_INTEGER g_frequency;
static FunctionStat g_stats[MAX_FUNCTIONS];
static int g_count;
static FunctionNameBinding g_name_bindings[MAX_FUNCTIONS];
static int g_name_binding_count;
static AllocationRecord g_allocations[MAX_ALLOCATIONS];
static unsigned long g_allocation_calls;
static unsigned long g_realloc_calls;
static unsigned long g_free_calls;
static size_t g_allocated_bytes;
static size_t g_freed_bytes;
static size_t g_outstanding_bytes;
static size_t g_peak_bytes;
static AUTOPROF_THREAD_LOCAL FunctionFrame g_call_stack[MAX_CALL_DEPTH];
static AUTOPROF_THREAD_LOCAL unsigned int g_call_depth;

static BOOL CALLBACK initialize_clock(PINIT_ONCE once, PVOID parameter, PVOID *context)
{
    (void)once;
    (void)parameter;
    (void)context;
    return QueryPerformanceFrequency(&g_frequency);
}

static int ensure_clock(void)
{
    return InitOnceExecuteOnce(&g_clock_once, initialize_clock, NULL, NULL)
        && g_frequency.QuadPart > 0;
}

/* Caller holds g_lock exclusively. */
static int find_or_add_function(const char *name)
{
    int i;
    if (name == NULL) return -1;
    for (i = 0; i < g_count; ++i) {
        if (strcmp(g_stats[i].name, name) == 0) return i;
    }
    if (g_count >= MAX_FUNCTIONS) return -1;
    {
        size_t length = strlen(name);
        if (length >= NAME_CAPACITY) length = NAME_CAPACITY - 1;
        memcpy(g_stats[g_count].name, name, length);
        g_stats[g_count].name[length] = '\0';
    }
    return g_count++;
}

/* Caller holds g_lock exclusively. */
static int find_allocation(void *pointer)
{
    int i;
    if (pointer == NULL) return -1;
    for (i = 0; i < MAX_ALLOCATIONS; ++i) {
        if (g_allocations[i].pointer == pointer) return i;
    }
    return -1;
}

/* Caller holds g_lock exclusively. */
static int find_free_allocation_slot(void)
{
    int i;
    for (i = 0; i < MAX_ALLOCATIONS; ++i) {
        if (g_allocations[i].pointer == NULL) return i;
    }
    return -1;
}

/* Caller holds g_lock exclusively and has checked that a slot is available. */
static void record_new_allocation(void *pointer, size_t size)
{
    int slot = find_free_allocation_slot();
    if (slot < 0) return;
    g_allocations[slot].pointer = pointer;
    g_allocations[slot].size = size;
    ++g_allocation_calls;
    g_allocated_bytes += size;
    g_outstanding_bytes += size;
    if (g_outstanding_bytes > g_peak_bytes) g_peak_bytes = g_outstanding_bytes;
}

void autoprof_enter(const char *function_name)
{
    LARGE_INTEGER started_at;
    int index;
    if (function_name == NULL || g_call_depth >= MAX_CALL_DEPTH || !ensure_clock()) return;
    AcquireSRWLockExclusive(&g_lock);
    index = find_or_add_function(function_name);
    ReleaseSRWLockExclusive(&g_lock);
    if (index < 0) return;
    QueryPerformanceCounter(&started_at);
    g_call_stack[g_call_depth].stat_index = index;
    g_call_stack[g_call_depth].started_at = started_at;
    ++g_call_depth;
}

static void record_function_exit(const char *expected_name)
{
    LARGE_INTEGER finished_at;
    FunctionFrame frame;
    FunctionStat *stat;
    double elapsed_ms;
    if (g_call_depth == 0) return;
    frame = g_call_stack[g_call_depth - 1];
    QueryPerformanceCounter(&finished_at);
    elapsed_ms = 1000.0 * (double)(finished_at.QuadPart - frame.started_at.QuadPart)
        / (double)g_frequency.QuadPart;
    AcquireSRWLockExclusive(&g_lock);
    if (frame.stat_index >= 0 && frame.stat_index < g_count
        && (expected_name == NULL || strcmp(g_stats[frame.stat_index].name, expected_name) == 0)) {
        stat = &g_stats[frame.stat_index];
        if (stat->calls == 0 || elapsed_ms < stat->min_ms) stat->min_ms = elapsed_ms;
        if (stat->calls == 0 || elapsed_ms > stat->max_ms) stat->max_ms = elapsed_ms;
        stat->total_ms += elapsed_ms;
        ++stat->calls;
        --g_call_depth;
    }
    ReleaseSRWLockExclusive(&g_lock);
}

void autoprof_exit(const char *function_name)
{
    if (function_name == NULL) return;
    record_function_exit(function_name);
}

void autoprof_hook_enter(const void *call_site)
{
    char generated_name[NAME_CAPACITY];
    char resolved_name[NAME_CAPACITY];
    int i;
    if (call_site == NULL) return;
    resolved_name[0] = '\0';
    AcquireSRWLockShared(&g_lock);
    for (i = 0; i < g_name_binding_count; ++i) {
        if (g_name_bindings[i].address == call_site) {
            memcpy(resolved_name, g_name_bindings[i].name, sizeof(resolved_name));
            resolved_name[NAME_CAPACITY - 1] = '\0';
            break;
        }
    }
    ReleaseSRWLockShared(&g_lock);
    if (resolved_name[0] != '\0') {
        autoprof_enter(resolved_name);
        return;
    }
    if (snprintf(generated_name, sizeof(generated_name), "addr_%p", call_site) < 0) return;
    autoprof_enter(generated_name);
}

int autoprof_register_function_name(const void *function_address,
                                    const char *function_name)
{
    int i;
    size_t length;
    if (function_address == NULL || function_name == NULL || function_name[0] == '\0') return 0;
    AcquireSRWLockExclusive(&g_lock);
    for (i = 0; i < g_name_binding_count; ++i) {
        if (g_name_bindings[i].address == function_address) {
            length = strlen(function_name);
            if (length >= NAME_CAPACITY) length = NAME_CAPACITY - 1;
            memcpy(g_name_bindings[i].name, function_name, length);
            g_name_bindings[i].name[length] = '\0';
            ReleaseSRWLockExclusive(&g_lock);
            return 1;
        }
    }
    if (g_name_binding_count >= MAX_FUNCTIONS) {
        ReleaseSRWLockExclusive(&g_lock);
        return 0;
    }
    g_name_bindings[g_name_binding_count].address = function_address;
    length = strlen(function_name);
    if (length >= NAME_CAPACITY) length = NAME_CAPACITY - 1;
    memcpy(g_name_bindings[g_name_binding_count].name, function_name, length);
    g_name_bindings[g_name_binding_count].name[length] = '\0';
    ++g_name_binding_count;
    ReleaseSRWLockExclusive(&g_lock);
    return 1;
}

void autoprof_hook_exit(void)
{
    record_function_exit(NULL);
}
void *autoprof_malloc(size_t size)
{
    void *pointer = malloc(size);
    int slot;
    if (pointer == NULL) return NULL;
    AcquireSRWLockExclusive(&g_lock);
    slot = find_free_allocation_slot();
    if (slot >= 0) record_new_allocation(pointer, size);
    ReleaseSRWLockExclusive(&g_lock);
    if (slot < 0) {
        free(pointer);
        return NULL;
    }
    return pointer;
}

void *autoprof_calloc(size_t count, size_t size)
{
    void *pointer;
    int slot;
    if (size != 0 && count > ((size_t)-1) / size) return NULL;
    pointer = calloc(count, size);
    if (pointer == NULL) return NULL;
    AcquireSRWLockExclusive(&g_lock);
    slot = find_free_allocation_slot();
    if (slot >= 0) record_new_allocation(pointer, count * size);
    ReleaseSRWLockExclusive(&g_lock);
    if (slot < 0) {
        free(pointer);
        return NULL;
    }
    return pointer;
}

void *autoprof_realloc(void *pointer, size_t size)
{
    int slot;
    size_t old_size;
    void *resized;
    if (pointer == NULL) return autoprof_malloc(size);
    if (size == 0) {
        autoprof_free(pointer);
        return NULL;
    }
    AcquireSRWLockExclusive(&g_lock);
    slot = find_allocation(pointer);
    if (slot < 0) {
        ReleaseSRWLockExclusive(&g_lock);
        return realloc(pointer, size);
    }
    old_size = g_allocations[slot].size;
    resized = realloc(pointer, size);
    if (resized != NULL) {
        ++g_realloc_calls;
        g_allocations[slot].pointer = resized;
        g_allocations[slot].size = size;
        if (size > old_size) {
            size_t growth = size - old_size;
            g_allocated_bytes += growth;
            g_outstanding_bytes += growth;
            if (g_outstanding_bytes > g_peak_bytes) g_peak_bytes = g_outstanding_bytes;
        } else {
            size_t reduction = old_size - size;
            g_freed_bytes += reduction;
            g_outstanding_bytes -= reduction;
        }
    }
    ReleaseSRWLockExclusive(&g_lock);
    return resized;
}

void autoprof_free(void *pointer)
{
    int slot;
    if (pointer == NULL) return;
    AcquireSRWLockExclusive(&g_lock);
    slot = find_allocation(pointer);
    if (slot >= 0) {
        ++g_free_calls;
        g_freed_bytes += g_allocations[slot].size;
        g_outstanding_bytes -= g_allocations[slot].size;
        g_allocations[slot].pointer = NULL;
        g_allocations[slot].size = 0;
    }
    ReleaseSRWLockExclusive(&g_lock);
    free(pointer);
}

static int write_json_string(FILE *file, const char *value)
{
    const unsigned char *cursor = (const unsigned char *)value;
    if (value == NULL) return fputs("null", file) >= 0;
    if (fputc('"', file) == EOF) return 0;
    while (*cursor != 0) {
        unsigned char ch = *cursor++;
        if (ch == '"' || ch == '\\') {
            if (fputc('\\', file) == EOF || fputc(ch, file) == EOF) return 0;
        } else if (ch < 0x20) {
            if (fprintf(file, "\\u%04x", (unsigned int)ch) < 0) return 0;
        } else if (fputc(ch, file) == EOF) {
            return 0;
        }
    }
    return fputc('"', file) != EOF;
}

int autoprof_export_json(const char *output_path)
{
    FILE *file;
    int i;
    int ok = 1;
    if (output_path == NULL) return 0;
#if defined(_MSC_VER)
    if (fopen_s(&file, output_path, "wb") != 0 || file == NULL) return 0;
#else
    file = fopen(output_path, "wb");
    if (file == NULL) return 0;
#endif
    AcquireSRWLockShared(&g_lock);
    if (fputs("{\n  \"functions\": [\n", file) < 0) ok = 0;
    for (i = 0; ok && i < g_count; ++i) {
        double average_ms = g_stats[i].calls == 0 ? 0.0
            : g_stats[i].total_ms / (double)g_stats[i].calls;
        if (i > 0 && fputs(",\n", file) < 0) ok = 0;
        if (ok && fputs("    {\"name\": ", file) < 0) ok = 0;
        if (ok && !write_json_string(file, g_stats[i].name)) ok = 0;
        if (ok && fprintf(file,
            ", \"calls\": %lu, \"total_ms\": %.6f, \"average_ms\": %.6f, \"min_ms\": %.6f, \"max_ms\": %.6f}",
            g_stats[i].calls, g_stats[i].total_ms, average_ms,
            g_stats[i].min_ms, g_stats[i].max_ms) < 0) ok = 0;
    }
    if (ok && fprintf(file,
        "\n  ],\n  \"memory\": {\"alloc_calls\": %lu, \"realloc_calls\": %lu, \"free_calls\": %lu, \"allocated_bytes\": %llu, \"freed_bytes\": %llu, \"outstanding_bytes\": %llu, \"peak_bytes\": %llu}\n}\n",
        g_allocation_calls, g_realloc_calls, g_free_calls,
        (unsigned long long)g_allocated_bytes,
        (unsigned long long)g_freed_bytes,
        (unsigned long long)g_outstanding_bytes,
        (unsigned long long)g_peak_bytes) < 0) ok = 0;
    ReleaseSRWLockShared(&g_lock);
    if (fclose(file) != 0) ok = 0;
    return ok;
}

void autoprof_print_summary(void)
{
    int i;
    AcquireSRWLockShared(&g_lock);
    puts("Function profiling demo");
    for (i = 0; i < g_count; ++i) {
        double average_ms = g_stats[i].calls == 0 ? 0.0
            : g_stats[i].total_ms / (double)g_stats[i].calls;
        printf("%s: calls=%lu total_ms=%.3f average_ms=%.3f min_ms=%.3f max_ms=%.3f\n",
            g_stats[i].name, g_stats[i].calls, g_stats[i].total_ms, average_ms,
            g_stats[i].min_ms, g_stats[i].max_ms);
    }
    printf("Memory: alloc_calls=%lu realloc_calls=%lu free_calls=%lu allocated_bytes=%llu freed_bytes=%llu outstanding_bytes=%llu peak_bytes=%llu\n",
        g_allocation_calls, g_realloc_calls, g_free_calls,
        (unsigned long long)g_allocated_bytes,
        (unsigned long long)g_freed_bytes,
        (unsigned long long)g_outstanding_bytes,
        (unsigned long long)g_peak_bytes);
    fflush(stdout);
    ReleaseSRWLockShared(&g_lock);
}







