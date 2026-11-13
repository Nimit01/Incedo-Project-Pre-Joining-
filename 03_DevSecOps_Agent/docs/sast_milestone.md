# SAST scanner milestone

The first Module 3 milestone runs Bandit against the local `test_repository` fixture and stores native JSON plus a readable transcript under `reports/scanner_runs/`.

The fixture is deliberately insecure and is for scanner validation only. Its password-like value is fake, and the shell-injection example is scanned but never invoked. Findings are evidence from the specific Bandit version and rules; they are not a complete security review.

Run from PowerShell:

```powershell
Set-Location D:\AI_Network_DevSecOps_Project\03_DevSecOps_Agent
.\scanners\run_bandit_demo.ps1
```

Expected result: the script reports one or more findings, creates `reports/scanner_runs/bandit_sast.json`, `bandit_sast.txt`, and `bandit_sast_summary.txt`, and succeeds only when a finding is actually present. Bandit exit code 1 is accepted because it means findings were returned.
