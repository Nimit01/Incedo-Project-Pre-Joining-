# Third-party tools and licenses

## LLVM-MinGW

- Use: open-source x64 Windows C compiler, MinGW-w64 headers/runtime, automatic function instrumentation, and AddressSanitizer for the profiler demo.
- Upstream project: https://github.com/mstorsjo/llvm-mingw
- Release used: 2026-11-04, LLVM 23.1.5, UCRT x86-64 archive.
- Release asset: `llvm-mingw-20261104-ucrt-x86_64.zip`.
- SHA-256 verified before extraction: `552191b5754c49a5a20723276a6fc56541ea1922c4c50b7b669022333fc1b40f`.
- The toolchain is kept in the ignored local `tools/` directory and is not part of the submitted binaries. Preserve the licenses included in its archive if the full toolchain is redistributed. The extracted bundle includes `LICENSE.TXT` for LLVM; component licenses are also included within the package.

## Visual Studio 2022 Build Tools

- Use: optional native MSVC DLL build and CRT debug-heap/C4700 sample checks.
- The Build Tools product is not open source. The primary compiler-instrumented x64 path and AddressSanitizer demonstration use LLVM-MinGW instead.
- Microsoft documentation: https://learn.microsoft.com/en-us/visualstudio/install/workload-component-id-vs-build-tools?view=vs-2022

## Dr. Memory (diagnostic compatibility evaluation only)

- Use: attempted runtime uninitialized-read detection on a 32-bit test fixture; the tool crashed before starting the fixture on the tested Windows build, so no finding is claimed.
- Versions tested: official Windows package 2.6.0 and weekly package 2.6.20434.
- The project does not ship or depend on Dr. Memory. Downloaded packages are in the ignored local `tools/` and `work/` folders.
- Dr. Memory is distributed under LGPL 2.1 or later; see the license included with the official package and the [upstream project](https://github.com/DynamoRIO/drmemory).

## Cisco Innovation Edge telemetry dataset

- Use: Module 2's offline network-analytics demonstration, scenario 2 (`bgpclear.csv.zip`) and its supplied event-window file.
- Source: https://github.com/cisco-ie/telemetry at revision `e2bd39fbafd0a6d716d5a34f1a2fe41e40b3bb86`.
- Dataset license: Community Data License Agreement – Permissive 1.0. The exact license text is retained beside the raw files at `02_Network_Analytics/data/raw/cisco_ie/LICENSE.CDLA`. Preserve the provider attribution and license text if redistributing source data.
- The dataset is a published telemetry scenario. It is not a live connection to a project network or to a Cisco device owned by the user.

## Module 3 scanner tools

- Bandit 1.9.4: local Python static analysis of the safe fixture; Apache-2.0. [Project and license](https://github.com/PyCQA/bandit).
- pip-audit 2.10.1: local Python dependency audit against the OSV vulnerability service; Apache-2.0. [Project and license](https://github.com/pypa/pip-audit).
- These scanners are development tools and are pinned in `03_DevSecOps_Agent/requirements-dev.txt`; they are not embedded into the C library or required by Modules 1 and 2.

## Runtime and platform constraints

- The profiler source is project code; use the project license once it is selected.
- The demo uses Windows system APIs (`QueryPerformanceCounter`, SRW locks, and thread APIs).
- Do not redistribute the local compiler archive or binaries without checking the licenses of every bundled component.
