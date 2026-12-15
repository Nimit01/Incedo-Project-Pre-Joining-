# Project Operations Console

A compact, local web console for presenting the saved outputs of Modules 1–3 and demonstrating Module 3’s human-reviewed action path. The interface is intentionally a dense engineering console rather than a marketing dashboard. It uses Python’s standard library for the local server and has no CDN, hosted service, or Gemini requirement.

## Start on Windows

Open PowerShell at the project root and run:

```powershell
py -3.13 .\Demonstrations\operations_console\server.py
```

The terminal prints three temporary demo tokens. Open `http://127.0.0.1:8765` and sign in with the role needed for each step. The tokens exist only in server memory and are regenerated whenever the server restarts.

## Suggested walkthrough

1. Sign in with the `analyst (operator)` token. Show Overview, Function Profiler, Network Analytics, and Findings. Start an agent run.
2. Sign in with the separate `reviewer (approver)` token and approve the pending action.
3. Sign in with the separate `maintainer (admin)` token and execute the action.
4. Show Verify / Close and the Audit Log integrity result.

The console enforces role checks and requires different demo identities for operator, reviewer, and executor. These are presentation roles for a loopback demo, not production authentication.

## Patch safety and local state

The workflow copies the selected Module 3 fixture and scan-run artifacts into `Demonstrations/operations_console/state/sandbox/`. Approval and the existing hash-checked patch executor operate on that copy. Rescan also targets the copy. The original fixture, Module 3 action plan, proposal, and project audit log are not changed. The console reset only marks the current demo run reset; it never runs `git checkout` or deletes files. Local state, sandbox copies, and audit events are ignored by Git.

The audit-chain view records the console demonstration locally. It is useful recording evidence, not a tamper-proof remote audit service. Bandit is used for the optional sandbox rescan when installed in the Python environment; if it is unavailable, the demo explicitly reports that rescan was skipped.

## Data and limits

- **Overview and Function Profiler:** latest saved profiler JSON, including measured function calls/timing and supported wrapped-allocation counters.
- **Network Analytics:** saved Cisco telemetry CSV and anomaly analysis, shown per device with supplied event windows and statistical candidate markers. Candidate flags are not confirmed incidents; time outside labels has unknown ground truth.
- **Findings:** newest complete Module 3 scan output. Missing severities remain unassigned. Findings refer to the deliberately vulnerable test fixture.
- **DevSecOps Agent:** a local workflow demonstration based on saved project evidence and the existing approval / patch utilities. It creates local issue drafts only, does not contact an external tracker, and applies its demonstration patch only inside the ignored sandbox.

The server binds only to `127.0.0.1`. Stop it with Ctrl+C in its PowerShell window. Restarting invalidates all demo tokens.
