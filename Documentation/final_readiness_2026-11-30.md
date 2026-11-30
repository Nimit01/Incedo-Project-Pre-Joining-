# Final local readiness check — 2026-11-30

All three module runners were rerun from `D:\AI_Network_DevSecOps_Project` on Windows in preparation for the user's video recording. These are local verification results; hosted CI has not been run.

## Module 1 — C function profiler and memory analysis

- MSVC x64 DLL and sample rebuilt. The profiler milestone test passed after a robustness fix: a very short recursive call can have a zero minimum at `QueryPerformanceCounter` tick resolution. The check now permits a zero minimum while requiring a positive maximum and valid min/max ordering.
- The sample reported expected function counts, including three recursive and ten concurrent calls, and allocation counters: 12 allocations, one realloc, 12 frees, 240 bytes allocated/freed, zero outstanding, and a 64-byte peak.
- The launcher test passed against the LLVM-instrumented sample.
- The MSVC CRT debug heap fixture reported its intentional 148-byte leak at the source line. The compiler fixture emitted C4700 for the intentional uninitialized local.
- LLVM-MinGW rebuilt the x64 hook DLL and sample. Its test passed; `run_workload` and `delay_task` exceeded the 75 ms slow-function threshold.
- AddressSanitizer reported the intentional heap-use-after-free, and the runner confirmed the expected detection.
- A fresh source-only copy rebuilt and passed instrumentation, launcher, and ASan checks. Transcript: `01_Function_Profiler/reports/sample_runs/clean_copy_validation_2026-11-30_230059.txt`.

## Module 2 — Cisco network analytics

`02_Network_Analytics/scripts/run_cisco_pipeline.ps1` passed all 15 unit and integration tests and regenerated processed data and the HTML report from the compressed Cisco archive. It processed 345,217 interface-rate samples into 9,480 node-second rows across 14 devices. The detector produced 2,963 candidates; 414 of 529 labeled node-seconds overlapped candidate windows. This retrospective overlap does not establish causation or constitute a held-out benchmark.

## Module 3 — DevSecOps agent

`03_DevSecOps_Agent/scripts/run_module3.ps1` passed all six tests. Bandit and pip-audit completed against the local deliberately vulnerable fixture and produced eight normalized findings (three SAST and five dependency). The action plan remains pending human review; no patch was applied. Run ID: `20261130T172834138766Z`. Report: `03_DevSecOps_Agent/reports/agent_runs/20261130T172834138766Z/report.html`.

## Before recording

- The project is ready to demonstrate the three local workflows and their generated reports.
- Explain that the memory diagnostic examples are intentionally seeded defects and that the Module 3 fixture is deliberately vulnerable.
- The GitHub URL has now been configured as `origin`, but no GitHub credential is available to this shell, so the push and GitHub Actions run are still pending. User-captured screenshots and video remain outstanding.

## GitHub remote

The local repository now has origin set to https://github.com/Nimit01/Incedo-Project-Pre-Joining-.git. The remote reports no existing refs. The push was attempted but Git Credential Manager could not be launched from this shell, and no interactive credentials were available. No code was transmitted and no GitHub workflow has run. After GitHub authentication is established in an interactive environment, push master to run the workflow.

