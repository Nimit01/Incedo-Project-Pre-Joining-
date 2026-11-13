#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include "autoprof.h"

static void calculate_values(void)
{
    volatile unsigned long total = 0;
    unsigned long i;
    for (i = 0; i < 500000UL; ++i) total += i;
    (void)total;
}

static void delayed_operation(void)
{
    Sleep(80);
}

int main(void)
{
    calculate_values();
    calculate_values();
    delayed_operation();
    autoprof_print_summary();
    return 0;
}
