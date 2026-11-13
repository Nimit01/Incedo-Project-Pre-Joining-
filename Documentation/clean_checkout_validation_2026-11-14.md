# Clean checkout validation — 2026-11-14

The committed project was exported to a local Git bundle and cloned into the ignored scratch directory `D:\AI_Network_DevSecOps_Project\work\clean_checkout_bundle_2026-11-14`. The checkout began clean at commit `699f5c6` (`Complete three independent project modules`). The validation checkout is excluded from the submission repository.

## Module 1 — C profiler

- Built the LLVM-MinGW x64 instrumentation DLL and sample from the checkout, using the already-installed LLVM-MinGW toolchain in the project’s ignored `tools` directory.
- The instrumented sample reported named function counts and timing; the 75 ms threshold identified `run_workload` and `delay_task` as slow.
- The launcher ran the instrumented sample and verified its JSON report.
- AddressSanitizer reported the fixture’s intentional heap use-after-free, and the runner printed its expected-detection `PASS` result. The instrumented and launcher checks passed. The separate MSVC rebuild was not run because this shell was not a Visual Studio Developer PowerShell; the packaged MSVC DLL and demo binaries are included in `01_Function_Profiler/dist/`.

## Module 2 — Cisco network analytics

Ran `scripts/run_cisco_pipeline.ps1` from the clean checkout. All 15 unit and integration tests passed, including streaming the committed source ZIP. The runner processed 345,217 samples into 9,480 node-second rows across 14 devices, generated 2,963 statistical candidate node-seconds, compared them with the supplied event windows, and regenerated the CSV, JSON, and HTML report.

## Module 3 — DevSecOps agent

Created a new Python 3.13 virtual environment in the checkout and installed the pinned `requirements-dev.txt`. All six tests passed. Bandit and pip-audit then completed against the local deliberately vulnerable fixture and produced eight normalized findings (three SAST and five dependency findings). The action plan remained pending human review; no patch was applied.

## Remaining boundaries

- Screenshots and video are deferred until the final step at the user’s request.
- The local repository has no Git remote, so hosted GitHub Actions were not run. The workflow definition is included; local scanner and test runs are the available verification.
- No submission archive format was specified in the handoff.
