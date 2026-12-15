# Module 3: DevSecOps agent

## In plain English

This module runs two security scanners on a deliberately unsafe local sample. It turns their findings into a report and a proposed action. A person must approve a patch, and the patch can only change the sample or its isolated copy.

This independently deliverable module orchestrates established open-source scanners against its deliberately vulnerable local test repository. It does not scan arbitrary closed-source applications or external targets. Gemini and other hosted AI services are optional; the current triage is deterministic and evidence-grounded.

## Tools and safe fixtures

- Bandit 1.9.4 scans `test_repository/insecure_demo.py`, which contains deliberately unsafe patterns and a fake password-like value. Its shell-injection example is scanned but never executed.
- pip-audit 2.10.1 checks `test_repository/requirements-vulnerable.txt`, pinned to `requests==2.19.1`. The run uses `--disable-pip --no-deps` and the OSV service, so it does not resolve or install the old package in the project environment.
- `requirements-dev.txt` pins the scanner versions in a private `.venv`.

## Run on Windows PowerShell

```powershell
Set-Location D:\AI_Network_DevSecOps_Project\03_DevSecOps_Agent
py -3.13 -m venv .venv  # only if the local environment does not exist
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt  # fresh environment only
.\scripts\run_module3.ps1
```

Six tests cover finding normalization, duplicate advisory handling, credential-like message redaction, patch-proposal integrity, stale-patch refusal, and the human approval gate. The scanner run writes a unique folder under `reports/agent_runs/` containing native JSON and logs, normalized and deduplicated findings, deterministic triage, local issue drafts, a patch proposal, an action plan, summary JSON, and an HTML report. `reports/audit/audit_log.jsonl` stores run, approval, and (only if explicitly applied) patch events.

The observed local run found 3 Bandit issues (B404, B105, and B602) and 5 unique pip-audit advisory IDs for the pinned requests version. The raw audit output contains 10 records because several advisory IDs repeat; normalized findings preserve duplicate counts and evidence references. pip-audit did not provide severity in the captured JSON, so the dependency severities remain `NOT_PROVIDED`.

## Review and approval gate

Every action plan item starts with `pending_human_review` and `applied: false`. To record a reviewer’s explicit approval for one item, inspect the run’s `action_plan.json`, then run:

```powershell
py -3.13 .\agent\approval_gate.py --plan .\reports\agent_runs\<run-id>\action_plan.json --action-id <12-character-id> --reviewer "Your Name"
```

The command prompts for the exact text `APPROVE <12-character-id>`. It records the reviewer and approval event, but does not apply a patch. Patch application is a separate, hash-checked local operation described below; there is no deployment or external issue executor.

For the local B105/B602 patch proposal only, inspect `insecure_demo.patch` and `insecure_demo.proposed.py` in that run folder. After recording approval for the patch action ID in `patch_proposal.json`, a separate command can apply it:

```powershell
py -3.13 .\agent\apply_approved_patch.py --plan .\reports\agent_runs\<run-id>\action_plan.json --proposal .\reports\agent_runs\<run-id>\patch_proposal.json --action-id <patch-action-id>
```

The executor requires the matching approval event in the audit log, restricts the target to `test_repository`, checks both source hashes, writes a backup, and refuses stale proposals. The actual project fixture remains intentionally vulnerable unless a human reviews and runs both approval steps.

## CI

`.github/workflows/module3-security-demo.yml` installs the pinned tools, runs the tests and scanner orchestrator against the safe fixture, and uploads run evidence. It performs no external actions.

## Current scope and remaining enhancements

The module has an actual local SAST/dependency scan, normalized findings, deterministic triage, local HTML report, audit trail, review plan, approval recording, tests, and CI definition. It has been exercised from a clean checkout. The project-wide screen recording is available at `../PROJECT_WORKING_VIDEO.mp4`; per the user-confirmed submission decision, this video serves as visual evidence and separate screenshots are omitted as redundant. Additional adapters or AI-generated narrative are optional.
