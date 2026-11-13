#include <stdio.h>
#include <stdlib.h>
#include "autoprof.h"

void run_workload(void);
int register_workload_function_names(void);

int main(void)
{
    const char *report_path = getenv("AUTOPROF_REPORT_PATH");
    if (report_path == NULL || report_path[0] == '\0') {
        report_path = "reports/sample_runs/latest_profile_llvm.json";
    }
    if (!register_workload_function_names()) {
        fputs("Could not register workload function names\n", stderr);
        return 1;
    }
    run_workload();
    run_workload();
    autoprof_print_summary();
    if (!autoprof_export_json(report_path)) {
        fputs("Could not write LLVM-instrumented JSON report\n", stderr);
        return 1;
    }
    printf("LLVM-instrumented JSON report: %s\n", report_path);
    return 0;
}
