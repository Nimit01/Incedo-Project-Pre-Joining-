# Function Profiling, Network Analytics, and DevSecOps Toolkit

This repository holds three separate project modules. You can build and run each one on its own. The Operations Console gives a local walkthrough of saved outputs from all three modules and the Module 3 review process.

## The project in plain English

| Module | What it does |
|---|---|
| **1. Function profiler** | Runs the instrumented C samples included here, counts function calls, measures their time, and tracks allocations made through the profiler wrappers. |
| **2. Network analytics** | Reads Cisco interface telemetry, converts it into per-device rates, and highlights unusual periods for review. |
| **3. DevSecOps workflow** | Scans a deliberately vulnerable local sample, organizes the findings, and requires human approval before a patch can touch an isolated copy. |

### AI use

The current project workflows do not call an AI model. Gemini was an optional idea in the handoff, but it is not wired into these runs. Module 3 uses fixed rules and scanner evidence for its triage. The word “agent” describes the coordinated scan, review, approval, and verification steps; it does not mean that the software autonomously changes or deploys production code.

## How the modules work

### Module 1: C function profiling and memory analysis

The library is built for Windows x64. One sample calls its C API directly; another uses LLVM/Clang compiler-inserted function hooks. Both profile compatible instrumented programs. The library reports calls and total, average, minimum, and maximum duration as JSON.

Memory counters cover allocations routed through `autoprof_malloc`, `autoprof_calloc`, `autoprof_realloc`, and `autoprof_free`. They do not intercept ordinary allocation calls. The memory examples intentionally contain defects so AddressSanitizer, the MSVC debug heap, compiler warnings, and Ubuntu Valgrind can demonstrate detection. These checks do not prove that the profiler itself is memory-safe.

### Module 2: Cisco network analytics

The pipeline reads the included Cisco Innovation Edge scenario archive and its 11 case-file event windows. It filters IOS-XR interface rate samples, converts the source units to bit/s, aggregates rates by device and UTC second, and runs a per-device median/MAD detector. It writes processed data, JSON results, and a local HTML report.

The detector marks statistical candidates for review. It does not prove that an event caused a rate change. Candidate periods outside the supplied event windows have unknown ground truth, so the results are retrospective rather than a held-out accuracy benchmark. The archive license and provenance are documented in [Module 2](02_Network_Analytics/README.md).

### Module 3: DevSecOps agent

The workflow uses Bandit for Python static analysis and pip-audit for dependency advisories against a deliberately vulnerable local fixture. It normalizes findings, produces evidence-linked triage and an HTML report, and drafts local issue and patch proposals.

A separate reviewer must approve a patch before the executor checks the source hashes and applies it to the fixture or a copied sandbox. The system can rescan that copy and records the steps in an audit log. It does not scan arbitrary external targets, submit tickets, deploy changes, or apply a patch without review.

The Operations Console presents the steps as **Observe -> Analyze -> Act -> Verify -> Close**. Its analyst, reviewer, and maintainer roles are local demo roles, not production authentication. The console reads saved reports; it is not a live network monitor.

## Recorded results

These values come from the reports and validation records in this repository. Timings vary between runs.

| Module | Recorded result | Where to check |
|---|---|---|
| 1 | The LLVM sample recorded two `run_workload` calls (maximum 91.89 ms) and two `delay_task` calls (maximum 90.34 ms). It tracked 48 bytes allocated and freed, with 0 bytes outstanding. | [Latest LLVM profile](01_Function_Profiler/reports/sample_runs/latest_profile_llvm.json) |
| 2 | The Cisco run processed 345,217 valid samples into 9,480 per-device/per-second rows across 14 nodes. The detector marked 2,963 candidate node-seconds; 414 of 529 labeled node-seconds overlapped candidates. | [Cisco summary](02_Network_Analytics/reports/processed/cisco_bgpclear_summary.json), [anomaly report](02_Network_Analytics/reports/processed/cisco_bgpclear_report.html) |
| 3 | The 2026-11-30 local scan produced 8 normalized findings: 3 Bandit findings and 5 unique dependency advisory IDs. Six local tests passed in that recorded run. The latest hosted workflow is available in [GitHub Actions](https://github.com/Nimit01/Incedo-Project-Pre-Joining-/actions/workflows/module3-security-demo.yml). | [Module 3 report](03_DevSecOps_Agent/reports/agent_runs/20261130T172834138766Z/report.html) |

The latest full local verification across all three modules is dated 2026-11-30. It is documented in the [readiness report](Documentation/final_readiness_2026-11-30.md) and the [deliverable status](Documentation/deliverable_status.md). The GitHub Actions workflow checks Module 3 only; it does not replace running Modules 1 and 2.

## Run it on Windows

These commands assume PowerShell is open at the repository root. Read the module README for prerequisites and details.

### Module 1

```powershell
Set-Location .\01_Function_Profiler
.\scripts\bootstrap_llvm_mingw.ps1
.\scripts\build_llvm_instrumented.ps1
.\tests\run_llvm_instrumentation_test.ps1
Set-Location ..
```

The explicit-API sample also has an MSVC build path. It requires Developer PowerShell for Visual Studio; see the [Module 1 instructions](01_Function_Profiler/README.md).

### Module 2

```powershell
Set-Location .\02_Network_Analytics
.\scripts\run_cisco_pipeline.ps1
Set-Location ..
```

The script runs the tests, processes the included Cisco archive, and rebuilds the reports.

### Module 3

```powershell
Set-Location .\03_DevSecOps_Agent
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\scripts\run_module3.ps1
Set-Location ..
```

Create the virtual environment and install requirements only on a fresh setup. The scanner setup uses package access, and the documented pip-audit run queries OSV.

### Operations Console

From the repository root:

```powershell
py -3.13 .\Demonstrations\operations_console\server.py
```

Open `http://127.0.0.1:8765`. The server prints temporary demo tokens; they are regenerated at restart and are not production credentials. See the [console guide](Demonstrations/operations_console/README.md).

## Video evidence

The [project walkthrough video](PROJECT_WORKING_VIDEO.mp4) is included in this repository. You can also [open the video on GitHub](https://github.com/Nimit01/Incedo-Project-Pre-Joining-/blob/master/PROJECT_WORKING_VIDEO.mp4). It shows saved results from all three modules and the human-reviewed Module 3 path. Separate screenshots are omitted per the submission decision because the video already shows those screens.

## Repository contents

- `01_Function_Profiler/` contains C source, Windows DLL builds, examples, tests, and profile and memory reports.
- `02_Network_Analytics/` contains the Python pipeline, licensed Cisco source archive, tests, processed data, and reports.
- `03_DevSecOps_Agent/` contains scanner orchestration, the local test fixture, approval and patch utilities, tests, and reports.
- `Demonstrations/operations_console/` contains the local presentation console.
- `Documentation/` contains project status, provenance, and verification records.

The project does not need Docker. Local environments, caches, downloaded toolchains, extracted convenience data, and temporary console state are excluded by `.gitignore`. The Windows demo binaries in `01_Function_Profiler/dist/` are included.
