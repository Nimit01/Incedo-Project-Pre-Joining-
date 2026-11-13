# AI-Assisted Function Profiling, Network Analytics and Autonomous DevSecOps Toolkit

Three independently deliverable project modules are implemented from the mentor-confirmed requirements. Each can be submitted on its own; integration is optional.

## Modules

1. **C function profiling and memory analysis:** a Windows x64 DLL with an explicit C API and an open-source LLVM-MinGW path that uses compiler-inserted function hooks. Supported allocations are tracked through wrappers; memory diagnostics include real CRT leak, C4700, AddressSanitizer, and Ubuntu Valgrind fixtures. Function profiling applies to compatible instrumented applications, not arbitrary closed-source applications.
2. **Network analytics:** an offline Python pipeline processes published Cisco IOS-XR interface telemetry with case-file event windows, normalizes rate units, flags per-device statistical candidates, and generates a self-contained HTML report. A smaller CC0 vnStat sample remains as a separate daily-traffic demonstration.
3. **DevSecOps agent:** local Bandit and pip-audit scans produce normalized findings, evidence-grounded triage, an HTML report, local issue and patch drafts, and an audit trail. A separate hash-checked patch executor requires an explicit human approval record; nothing is changed automatically or sent to an external issue tracker.

Gemini is optional; core workflows should work locally without an API key.

See [the requirement-by-requirement deliverable status](Documentation/deliverable_status.md) for what is confirmed, implemented, and still outstanding.

## Current status

The Cisco analytics pipeline runs from its licensed compressed source archive through the per-device report; all 15 tests pass. Module 3 runs Bandit and pip-audit, normalizes and deduplicates findings, builds an evidence-based report and pending-review action plan, and appends a JSONL audit log; all six tests pass. The profiler's explicit API sample and compiler-instrumented x64 sample build and run, with timing and supported allocation totals exported to JSON. AddressSanitizer reported the intentional `heap-use-after-free`, and Ubuntu Valgrind Memcheck detected the intentional uninitialized stack read. Each module also passed local checks from an isolated Git bundle checkout; see [the detailed checkout validation](Documentation/clean_checkout_validation_2026-11-14.md). User-captured screenshots and video remain for the final step. See [the profiler README](01_Function_Profiler/README.md), [the generated reports](01_Function_Profiler/reports/), and [third-party tool notes](LICENSES_AND_THIRD_PARTY_TOOLS.md).





