# AI-Assisted Function Profiling, Network Analytics and DevSecOps Toolkit

This repository contains three independently deliverable modules developed from the project handoff. Each module has its own implementation, documentation, tests, and generated reports. The local Project Operations Console brings selected saved results together for a presentation; integration is optional for the modules themselves.

## Project at a glance

| Module | What it does | Main implementation |
| --- | --- | --- |
| 1. Function profiler and memory analysis | Measures calls and execution time in compatible instrumented C applications, tracks allocations made through its wrappers, and demonstrates memory diagnostics on intentionally faulty fixtures. | Reusable Windows x64 C DLLs, sample applications, JSON reports, and diagnostic scripts. |
| 2. Network analytics | Parses Cisco IOS-XR interface telemetry, normalizes rates, identifies statistical anomaly candidates, and creates a self-contained report. | Offline Python pipeline using Cisco Innovation Edge scenario data and supplied event windows. |
| 3. DevSecOps agent | Runs local security scanners, organizes their findings, prepares review material, and gates a sandbox patch behind human approval. | Python orchestration around Bandit and pip-audit, with deterministic triage, reports, and an audit trail. |

The project uses free/open-source tools where practical. Gemini and other hosted AI services are optional; the core workflows do not require an API key.

## Module 1: C function profiling and memory analysis

The profiler records call counts and elapsed time statistics (total, average, minimum, and maximum) for functions in compatible applications. It is provided as reusable Windows x64 DLL builds with a public C header and examples. One sample explicitly calls the profiler API; another uses compiler-inserted LLVM/Clang function-entry and function-exit hooks.

Allocation counters cover operations routed through the profiler's `malloc`, `calloc`, `realloc`, and `free` wrappers. They report calls, bytes allocated and freed, outstanding bytes, and peak outstanding bytes. Ordinary allocations are not intercepted automatically. The profiler does not reveal the internals of arbitrary closed-source or uninstrumented programs.

The memory-analysis examples use deliberately seeded defects. Recorded evidence includes AddressSanitizer detection of a use-after-free, the MSVC CRT debug heap's intentional leak report, a compile-time uninitialized-local warning, and a user-run Ubuntu Valgrind Memcheck report for an uninitialized stack read. These are diagnostic demonstrations, not claims that every possible memory error is detected or that the profiler itself has been proven memory-safe.

See [Module 1 build instructions](01_Function_Profiler/README.md), the [C API reference](01_Function_Profiler/docs/api_reference.md), and [architecture notes](01_Function_Profiler/docs/architecture.md).

## Module 2: Cisco network analytics

The primary pipeline reads the compressed Cisco Innovation Edge telemetry archive directly, filters IOS-XR interface `latest/data-rate` samples, normalizes the source rate units to bit/s, and aggregates samples by device and UTC second. A per-device median/MAD detector identifies statistical candidate periods, which are compared retrospectively with the case file's event windows. The pipeline creates processed data, JSON summaries and candidates, and a local HTML report with charts.

Candidate periods are statistical indicators, not confirmed incidents. Periods outside the supplied event windows have unknown ground truth, and the comparison is not a held-out accuracy benchmark. The raw Cisco archive's license and attribution are included with the data. A smaller CC0 vnStat daily-traffic example is retained as a separate secondary demonstration.

See [Module 2 documentation](02_Network_Analytics/README.md) and its [data provenance and units](02_Network_Analytics/docs/data_provenance.md).

## Module 3: DevSecOps agent and human-reviewed action path

The agent operates on the project's deliberately vulnerable local test fixture. It does not scan arbitrary external targets. Its workflow is:

1. **Observe:** run Bandit for Python static-analysis findings and pip-audit for dependency advisories.
2. **Analyze:** normalize and deduplicate scanner output, retain evidence references, and produce deterministic triage and an HTML report. Missing severity stays unassigned; the agent does not invent it.
3. **Act:** prepare local issue drafts and a hash-checked patch proposal. A separate human reviewer must explicitly approve the patch action; approval is recorded in the audit trail. Drafts are not submitted to an external issue tracker.
4. **Verify:** the separate patch executor checks the approval and source hashes, makes a backup, and can modify only the isolated fixture or a copied console sandbox. The workflow can rescan that copy and record the result.
5. **Close:** record the run's final state and audit events so the completed action path can be reviewed.

The local console presents these steps with separate operator, reviewer, and maintainer demo roles. Its temporary tokens are generated in server memory and are for a loopback presentation only; they are not production authentication. The console's sandbox state and demo audit chain are local and ignored by Git. No automatic deployment, external ticket creation, or unreviewed patching is enabled.

See [Module 3 documentation](03_DevSecOps_Agent/README.md) for scanner setup and approval commands, and the [Operations Console guide](Demonstrations/operations_console/README.md) for the interactive walkthrough.

## Run the modules

These are Windows PowerShell examples from the repository root. Read each module README for prerequisites and complete details.

### Module 1

```powershell
Set-Location .\01_Function_Profiler
.\scripts\bootstrap_llvm_mingw.ps1
.\scripts\build_llvm_instrumented.ps1
.\tests\run_llvm_instrumentation_test.ps1
```

For the MSVC explicit-API DLL sample, use Developer PowerShell for Visual Studio and run `build.ps1` and `tests\run_milestone_tests.ps1` from `01_Function_Profiler`.

### Module 2

```powershell
Set-Location .\02_Network_Analytics
.\scripts\run_cisco_pipeline.ps1
```

### Module 3

```powershell
Set-Location .\03_DevSecOps_Agent
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\scripts\run_module3.ps1
```

Create the virtual environment and install requirements only on a fresh setup. The scan uses a deliberately vulnerable fixture and the documented scanner options; review Module 3's README before running it.

### Interactive Operations Console

From the repository root:

```powershell
py -3.13 .\Demonstrations\operations_console\server.py
```

Then open `http://127.0.0.1:8765`. The console displays saved profiler, network, and security results, and demonstrates the operator-reviewer-maintainer sequence. It is a local presentation of saved project evidence, not a live network monitor or production security service.

## Repository map

- `01_Function_Profiler/` - C sources, Windows DLL distributions, examples, tests, API documentation, and recorded diagnostic/profile reports.
- `02_Network_Analytics/` - Python pipeline, licensed source data, processed metrics, tests, provenance, and generated reports.
- `03_DevSecOps_Agent/` - scanner orchestration, safe test fixture, approval and patch utilities, tests, CI workflow, and reports.
- `Demonstrations/operations_console/` - local web interface that presents saved results and the sandboxed human-review workflow.
- `Documentation/` - requirement status, readiness notes, and cross-module project documentation.
- `Submission_Evidence/` - evidence index and any supplementary artifacts; the project walkthrough video is linked below.

Secrets, local virtual environments, caches, downloaded toolchains, extracted convenience data, and temporary operations-console state are excluded by `.gitignore`. The checked-in Module 1 `dist/` binaries are the packaged Windows demo distribution.

## Visual evidence

The repository includes [PROJECT_WORKING_VIDEO.mp4](PROJECT_WORKING_VIDEO.mp4), a screen recording that demonstrates saved results from all three modules and the local human-reviewed agent workflow. Separate screenshots are omitted because they would repeat the same screens already captured in the video.

## Verification and project limits

The latest recorded full local verification is dated **2026-11-30**. Its results and scope are summarized in [the readiness report](Documentation/final_readiness_2026-11-30.md), with requirement coverage in [the deliverable status](Documentation/deliverable_status.md). These dates describe recorded runs; they are not a claim that tests were rerun while editing this README. A GitHub Actions workflow definition is included for Module 3; check the repository's Actions tab for hosted workflow results.

Important scope limits:

- Module 1 requires compatible instrumentation and only counts memory operations routed through supported wrappers.
- Module 2 detects statistical candidates from the supplied dataset; it does not prove causation or generalize beyond that evidence.
- Module 3 uses a deliberately vulnerable local fixture and human-reviewed sandbox actions; it is not an autonomous production remediation service.
- The Operations Console uses saved outputs and local demo roles; it does not monitor a live network or provide production identity management.

