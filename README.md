# AI-Assisted Function Profiling, Network Analytics and Autonomous DevSecOps Toolkit

Three independently deliverable project modules are implemented from the mentor-confirmed requirements. Each can be submitted on its own; integration is optional.

## Modules

1. **C function profiling and memory analysis:** a Windows x64 DLL with an explicit C API and an open-source LLVM-MinGW path that uses compiler-inserted function hooks. Supported allocations are tracked through wrappers; memory diagnostics include real CRT leak, C4700, AddressSanitizer, and Ubuntu Valgrind fixtures. Function profiling applies to compatible instrumented applications, not arbitrary closed-source applications.
2. **Network analytics:** an offline Python pipeline processes published Cisco IOS-XR interface telemetry with case-file event windows, normalizes rate units, flags per-device statistical candidates, and generates a self-contained HTML report. A smaller CC0 vnStat sample remains as a separate daily-traffic demonstration.
3. **DevSecOps agent:** local Bandit and pip-audit scans produce normalized findings, evidence-grounded triage, an HTML report, local issue and patch drafts, and an audit trail. A separate hash-checked patch executor requires an explicit human approval record; nothing is changed automatically or sent to an external issue tracker.

Gemini is optional; core workflows should work locally without an API key.

For a compact, interactive walkthrough of saved results across all three modules, see the [local Project Operations Console](Demonstrations/operations_console/README.md). It reads the latest reports and demonstrates the human-reviewed Module 3 workflow inside an isolated local sandbox; it does not show live network status.

See [the requirement-by-requirement deliverable status](Documentation/deliverable_status.md) for what is confirmed, implemented, and still outstanding.

## Current status

Final local verification on 2026-11-30 passed across all three modules. Module 1 rebuilt with MSVC and LLVM-MinGW; timing/allocation tests, launchers, CRT leak and C4700 checks, automatic instrumentation, and clean-source validation passed. AddressSanitizer detected the intentionally seeded use-after-free. Module 2 passed all 15 tests and regenerated the Cisco report. Module 3 passed all six tests and produced eight scanner findings with its action plan still awaiting human review. Ubuntu Valgrind Memcheck previously detected the intentional uninitialized stack read. See [the final readiness report](Documentation/final_readiness_2026-11-30.md), [the requirement-by-requirement deliverable status](Documentation/deliverable_status.md), [the profiler README](01_Function_Profiler/README.md), [the generated reports](01_Function_Profiler/reports/), and [third-party tool notes](LICENSES_AND_THIRD_PARTY_TOOLS.md). User-captured screenshots and video remain for the final step.





