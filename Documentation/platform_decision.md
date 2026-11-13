# Platform and toolchain decision record

- Check date: 2026-11-11 (user-local date).
- Host and primary target: Windows x64; WSL returned `Wsl/E_ACCESSDENIED`.
- Project root: `D:\AI_Network_DevSecOps_Project`, as requested by the user.
- Primary open-source toolchain: LLVM-MinGW/Clang 23.1.5 release 2026-11-04, UCRT x86-64. Its downloaded archive was SHA-256 checked against the upstream GitHub release digest before extraction. It provides compiler-inserted `-finstrument-functions` callbacks and a working Windows AddressSanitizer runtime.
- Secondary toolchain: Visual Studio 2022 Build Tools 17.13.6 / MSVC 14.43.34808 for the explicit API DLL, the CRT debug-heap leak fixture, and C4700 compile-time warning check.
- Function visibility: automatic x64 hooks observe functions compiled with the compatible instrumentation flag. The API-only mode requires explicit calls. Neither mode claims visibility into arbitrary closed-source applications.
- The module currently emits function addresses as identifiers in the automatic report; source symbol resolution is a later improvement.
