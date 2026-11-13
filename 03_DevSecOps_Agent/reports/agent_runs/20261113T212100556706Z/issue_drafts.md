# Local issue drafts (not submitted)

Scan run: `20261113T212100556706Z`

These drafts are generated from local scanner results for reviewer convenience. No issue tracker was contacted.

## 1. [REVIEW_REQUIRED] PYSEC-2018-28

- Category: dependency
- Location: `test_repository/requirements-vulnerable.txt`
- Evidence: `reports/agent_runs/20261113T212100556706Z/pip_audit.json#/dependencies/0/vulns/4`
- Scanner message: requests 2.19.1 is reported by pip-audit as affected by PYSEC-2018-28.
- Recommended next step: Review the linked advisory and test an upgrade to an available fixed version: 2.20.0.
- Advisory: https://osv.dev/vulnerability/PYSEC-2018-28
- Status: draft; human review required

## 2. [REVIEW_REQUIRED] PYSEC-2023-74

- Category: dependency
- Location: `test_repository/requirements-vulnerable.txt`
- Evidence: `reports/agent_runs/20261113T212100556706Z/pip_audit.json#/dependencies/0/vulns/3`
- Scanner message: requests 2.19.1 is reported by pip-audit as affected by PYSEC-2023-74.
- Recommended next step: Review the linked advisory and test an upgrade to an available fixed version: 2.31.0.
- Advisory: https://osv.dev/vulnerability/PYSEC-2023-74
- Status: draft; human review required

## 3. [REVIEW_REQUIRED] PYSEC-2026-1872

- Category: dependency
- Location: `test_repository/requirements-vulnerable.txt`
- Evidence: `reports/agent_runs/20261113T212100556706Z/pip_audit.json#/dependencies/0/vulns/0`
- Scanner message: requests 2.19.1 is reported by pip-audit as affected by PYSEC-2026-1872.
- Recommended next step: Review the linked advisory and test an upgrade to an available fixed version: 2.32.4.
- Advisory: https://osv.dev/vulnerability/PYSEC-2026-1872
- Status: draft; human review required

## 4. [REVIEW_REQUIRED] PYSEC-2026-1873

- Category: dependency
- Location: `test_repository/requirements-vulnerable.txt`
- Evidence: `reports/agent_runs/20261113T212100556706Z/pip_audit.json#/dependencies/0/vulns/1`
- Scanner message: requests 2.19.1 is reported by pip-audit as affected by PYSEC-2026-1873.
- Recommended next step: Review the linked advisory and test an upgrade to an available fixed version: 2.32.0.
- Advisory: https://osv.dev/vulnerability/PYSEC-2026-1873
- Status: draft; human review required

## 5. [REVIEW_REQUIRED] PYSEC-2026-2275

- Category: dependency
- Location: `test_repository/requirements-vulnerable.txt`
- Evidence: `reports/agent_runs/20261113T212100556706Z/pip_audit.json#/dependencies/0/vulns/2`
- Scanner message: requests 2.19.1 is reported by pip-audit as affected by PYSEC-2026-2275.
- Recommended next step: Review the linked advisory and test an upgrade to an available fixed version: 2.33.0.
- Advisory: https://osv.dev/vulnerability/PYSEC-2026-2275
- Status: draft; human review required

## 6. [HIGH] B602

- Category: sast
- Location: `test_repository/insecure_demo.py:11`
- Evidence: `reports/agent_runs/20261113T212100556706Z/bandit.json#/results/2`
- Scanner message: subprocess call with shell=True identified, security issue.
- Recommended next step: Avoid shell=True for untrusted input; use a fixed executable and validated argument list.
- Advisory: https://bandit.readthedocs.io/en/1.9.4/plugins/b602_subprocess_popen_with_shell_equals_true.html
- Status: draft; human review required

## 7. [LOW] B404

- Category: sast
- Location: `test_repository/insecure_demo.py:3`
- Evidence: `reports/agent_runs/20261113T212100556706Z/bandit.json#/results/0`
- Scanner message: Consider possible security implications associated with the subprocess module.
- Recommended next step: Review subprocess use in context; this is a low-severity module-level scanner warning.
- Advisory: https://bandit.readthedocs.io/en/1.9.4/blacklists/blacklist_imports.html#b404-import-subprocess
- Status: draft; human review required

## 8. [LOW] B105

- Category: sast
- Location: `test_repository/insecure_demo.py:6`
- Evidence: `reports/agent_runs/20261113T212100556706Z/bandit.json#/results/1`
- Scanner message: Possible hardcoded password: [REDACTED]'
- Recommended next step: Move real credentials out of source and use a secrets manager; this repository fixture uses a fake value.
- Advisory: https://bandit.readthedocs.io/en/1.9.4/plugins/b105_hardcoded_password_string.html
- Status: draft; human review required
