#!/usr/bin/env python3
"""Run pinned local scanners, normalize evidence, triage findings, and log actions."""

from __future__ import annotations

import argparse
import difflib
import hashlib
import html
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from normalizer import deduplicate, normalize_bandit, normalize_pip_audit, triage


def _tool_path(module_root: Path, name: str) -> str:
    scripts = module_root / ".venv" / "Scripts"
    candidates = [scripts / f"{name}.exe", scripts / name, module_root / ".venv" / "bin" / name]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    located = __import__("shutil").which(name)
    if located:
        return located
    raise FileNotFoundError(f"{name} is not installed. Install requirements-dev.txt into .venv first.")


def _run_tool(
    command: list[str], log_path: Path, allowed_codes: set[int], timeout: int = 180
) -> tuple[subprocess.CompletedProcess[str], str]:
    result = subprocess.run(
        command,
        cwd=log_path.parent.parent.parent.parent,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        timeout=timeout,
        check=False,
    )
    log_path.write_text(
        f"$ {' '.join(command)}\nexit_code={result.returncode}\n"
        + result.stdout
        + ("\n" if result.stdout and result.stderr else "")
        + result.stderr,
        encoding="utf-8",
    )
    if result.returncode not in allowed_codes:
        raise RuntimeError(f"scanner exited {result.returncode}; see {log_path}")
    return result, "\n".join(part for part in (result.stdout, result.stderr) if part)


def _read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"missing or invalid scanner JSON: {path}") from exc
    if not isinstance(data, dict):
        raise RuntimeError(f"scanner JSON root must be an object: {path}")
    return data


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def _build_issue_draft(path: Path, run_id: str, findings: list[dict[str, Any]]) -> None:
    sections = [
        "# Local issue drafts (not submitted)",
        "",
        f"Scan run: `{run_id}`",
        "",
        "These drafts are generated from local scanner results for reviewer convenience. No issue tracker was contacted.",
    ]
    for index, finding in enumerate(findings, start=1):
        location = finding["location"]
        file_location = str(location["path"])
        if location.get("line"):
            file_location += f":{location['line']}"
        sections.extend([
            "",
            f"## {index}. [{finding['review_priority']}] {finding['rule_id']}",
            "",
            f"- Category: {finding['category']}",
            f"- Location: `{file_location}`",
            f"- Evidence: `{finding['evidence_reference']}`",
            f"- Scanner message: {finding['title']}",
            f"- Recommended next step: {finding['recommended_next_step']}",
            f"- Advisory: {finding.get('advisory_url') or 'not applicable'}",
            "- Status: draft; human review required",
        ])
    path.write_text("\n".join(sections) + "\n", encoding="utf-8")


def _build_patch_proposal(module_root: Path, output_dir: Path, run_id: str) -> dict[str, Any]:
    relative_target = "test_repository/insecure_demo.py"
    target = module_root / relative_target
    original_bytes = target.read_bytes()
    newline = "\r\n" if b"\r\n" in original_bytes else "\n"
    original = original_bytes.decode("utf-8").replace("\r\n", "\n")
    expected = '''"""Deliberately unsafe fixture for local scanner validation; never production code."""

import subprocess


DEMO_PASSWORD = "fake-demo-password-not-a-secret"


def run_user_command(user_input: str) -> str:
    """Unsafe by design: demonstrates shell injection risk without being executed."""
    result = subprocess.run(user_input, shell=True, capture_output=True, text=True)
    return result.stdout


def database_password() -> str:
    """Unsafe by design: demonstrates a hard-coded credential pattern."""
    return DEMO_PASSWORD
'''
    proposed = '''"""Safe replacement draft for a deliberately vulnerable scanner fixture."""

import os
import subprocess


ALLOWED_COMMANDS = {"python-version": ["python", "--version"]}


def run_user_command(user_input: str) -> str:
    """Run only a named, allow-listed demo command without a shell."""
    arguments = ALLOWED_COMMANDS.get(user_input)
    if arguments is None:
        raise ValueError("unsupported demo command")
    result = subprocess.run(arguments, shell=False, capture_output=True, text=True, check=False)
    return result.stdout


def database_password() -> str:
    """Read the demo credential from the process environment."""
    return os.environ["APP_DEMO_PASSWORD"]
'''
    if original != expected:
        raise RuntimeError("safe fixture changed; refusing to generate a stale patch proposal")
    proposed_bytes = proposed.replace("\n", newline).encode("utf-8")
    base_hash = hashlib.sha256(original_bytes).hexdigest()
    proposed_hash = hashlib.sha256(proposed_bytes).hexdigest()
    diff = "".join(difflib.unified_diff(
        original.splitlines(keepends=True), proposed.splitlines(keepends=True),
        fromfile=f"a/{relative_target}", tofile=f"b/{relative_target}",
    ))
    action_id = hashlib.sha256(f"{run_id}|{base_hash}|{proposed_hash}".encode()).hexdigest()[:12]
    proposed_name = "insecure_demo.proposed.py"
    diff_name = "insecure_demo.patch"
    (output_dir / proposed_name).write_bytes(proposed_bytes)
    (output_dir / diff_name).write_text(diff, encoding="utf-8")
    return {
        "action_id": action_id,
        "target": relative_target,
        "base_sha256": base_hash,
        "proposed_sha256": proposed_hash,
        "proposed_source": proposed_name,
        "diff_file": diff_name,
        "status": "pending_human_review",
        "requires_explicit_approval": True,
        "applied": False,
    }


def _render_html(run_id: str, findings: list[dict[str, Any]], scanner_status: dict[str, Any]) -> str:
    rows: list[str] = []
    for finding in findings:
        location = finding["location"]
        loc = str(location["path"])
        if location.get("line"):
            loc += f":{location['line']}"
        url = str(finding.get("advisory_url") or "")
        title = html.escape(str(finding["title"]))
        if url.startswith("https://"):
            title = f'<a href="{html.escape(url, quote=True)}">{title}</a>'
        rows.append(
            "<tr>"
            f"<td>{html.escape(str(finding['review_priority']))}</td>"
            f"<td>{html.escape(str(finding['category']))}</td>"
            f"<td>{html.escape(str(finding['rule_id']))}</td>"
            f"<td>{title}<br><small>{html.escape(str(finding['recommended_next_step']))}</small></td>"
            f"<td>{html.escape(loc)}</td>"
            f"<td>{html.escape(str(finding['evidence_reference']))}</td>"
            "</tr>"
        )
    body = "\n".join(rows) if rows else '<tr><td colspan="6">No findings reported.</td></tr>'
    statuses = "".join(
        f"<li>{html.escape(tool)}: {html.escape(str(info['status']))} · exit {info['exit_code']}</li>"
        for tool, info in sorted(scanner_status.items())
    )
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Local DevSecOps scan report</title>
<style>
:root {{font-family:system-ui,Segoe UI,sans-serif;color:#172033;background:#f4f7fb}} body {{margin:0}}
main {{max-width:1200px;margin:2rem auto;padding:0 1rem 3rem}} header,section {{background:#fff;border:1px solid #dbe3ec;border-radius:12px;padding:1rem 1.25rem;margin:1rem 0}}
.notice {{background:#fff7ed;border-left:5px solid #d97706;padding:.8rem 1rem}} .table-wrap {{overflow-x:auto}}
table {{border-collapse:collapse;width:100%}} th,td {{padding:.55rem;text-align:left;vertical-align:top;border-bottom:1px solid #dbe3ec}} th {{background:#edf2f8}}
small,.muted {{color:#526176}} code {{overflow-wrap:anywhere}}
</style></head><body><main>
<header><h1>Local DevSecOps scan report</h1><p>Run ID: <code>{html.escape(run_id)}</code></p>
<p>Scanners: Bandit and pip-audit (OSV service). No hosted AI service was used.</p></header>
<div class="notice"><strong>Review policy:</strong> scanner findings are evidence for human review. Dependency severity is not supplied by the captured pip-audit output and is left unassigned. No source changes, external issues, or deployments were performed.</div>
<section><h2>Scanner status</h2><ul>{statuses}</ul></section>
<section><h2>Local remediation drafts</h2><ul><li><a href="issue_drafts.md">Issue drafts</a> (not submitted)</li><li><a href="insecure_demo.patch">Patch proposal diff</a> and <a href="patch_proposal.json">approval metadata</a> (not applied)</li><li><a href="action_plan.json">Human review action plan</a></li></ul></section>
<section><h2>Normalized, deduplicated findings ({len(findings)})</h2><div class="table-wrap"><table><thead><tr><th>Priority / severity</th><th>Type</th><th>Rule / advisory</th><th>Evidence and next step</th><th>Location</th><th>Raw evidence reference</th></tr></thead><tbody>{body}</tbody></table></div></section>
<footer class="muted"><p>Report is restricted to the project's intentionally vulnerable test repository. Scanner outputs and audit events are stored in the same run folder/reports area.</p></footer>
</main></body></html>'''


def run_agent(module_root: Path, run_id: str | None = None) -> dict[str, Any]:
    module_root = module_root.resolve()
    target = (module_root / "test_repository").resolve()
    manifest = (target / "requirements-vulnerable.txt").resolve()
    if not target.is_relative_to(module_root) or not manifest.is_relative_to(target):
        raise ValueError("scanner target or dependency manifest escaped the module test repository")
    if not manifest.is_file():
        raise FileNotFoundError(f"missing safe fixture manifest: {manifest}")

    run_id = run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output_dir = module_root / "reports" / "agent_runs" / run_id
    output_dir.mkdir(parents=True, exist_ok=False)
    bandit_path = _tool_path(module_root, "bandit")
    pip_audit_path = _tool_path(module_root, "pip-audit")
    bandit_json = output_dir / "bandit.json"
    audit_json = output_dir / "pip_audit.json"

    bandit_result, _ = _run_tool(
        [bandit_path, "-r", str(target), "-f", "json", "-o", str(bandit_json)],
        output_dir / "bandit.log",
        {0, 1},
    )
    audit_result, _ = _run_tool(
        [
            pip_audit_path,
            "-r", str(manifest),
            "--disable-pip", "--no-deps",
            "--vulnerability-service", "osv",
            "--timeout", "10", "--desc", "off", "--aliases", "off",
            "--progress-spinner", "off", "--format", "json", "--output", str(audit_json),
        ],
        output_dir / "pip_audit.log",
        {0, 1},
    )

    bandit_raw = _read_json(bandit_json)
    audit_raw = _read_json(audit_json)
    bandit_findings = normalize_bandit(
        bandit_raw, module_root, f"reports/agent_runs/{run_id}/bandit.json"
    )
    dependency_findings = normalize_pip_audit(
        audit_raw,
        "test_repository/requirements-vulnerable.txt",
        f"reports/agent_runs/{run_id}/pip_audit.json",
    )
    findings = [triage(item) for item in deduplicate(bandit_findings + dependency_findings)]

    status = {
        "Bandit": {"status": "findings" if bandit_findings else "clean", "exit_code": bandit_result.returncode},
        "pip-audit": {"status": "findings" if dependency_findings else "clean", "exit_code": audit_result.returncode},
    }
    patch_proposal = _build_patch_proposal(module_root, output_dir, run_id)
    _write_json(output_dir / "patch_proposal.json", patch_proposal)
    _build_issue_draft(output_dir / "issue_drafts.md", run_id, findings)
    action_plan = {
        "run_id": run_id,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "target": "test_repository",
        "actions": [
            {
                "action_id": finding["fingerprint"][:12],
                "finding_fingerprint": finding["fingerprint"],
                "description": finding["recommended_next_step"],
                "status": "pending_human_review",
                "requires_explicit_approval": True,
                "applied": False,
            }
            for finding in findings
        ] + [
            {
                "action_id": patch_proposal["action_id"],
                "description": "Review the proposed local patch for B105 and B602; it uses an allow-listed command and reads the demo password from the environment.",
                "status": "pending_human_review",
                "requires_explicit_approval": True,
                "patch_proposal": "patch_proposal.json",
                "applied": False,
            }
        ],
        "automatic_changes_enabled": False,
        "external_issue_creation_enabled": False,
    }
    _write_json(output_dir / "normalized_findings.json", findings)
    _write_json(output_dir / "triage.json", {"method": "deterministic_rules_from_scanner_metadata", "findings": findings})
    _write_json(output_dir / "action_plan.json", action_plan)
    (output_dir / "report.html").write_text(_render_html(run_id, findings, status), encoding="utf-8")
    summary = {
        "run_id": run_id,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "target": "test_repository",
        "tool_versions": {
            "bandit": subprocess.run([bandit_path, "--version"], cwd=module_root, capture_output=True, text=True).stdout.strip(),
            "pip_audit": subprocess.run([pip_audit_path, "--version"], cwd=module_root, capture_output=True, text=True).stdout.strip(),
        },
        "scanner_status": status,
        "findings": len(findings),
        "categories": {category: sum(item["category"] == category for item in findings) for category in ("sast", "dependency")},
        "severity_counts": {
            severity: sum(item["severity"] == severity for item in findings)
            for severity in ("LOW", "MEDIUM", "HIGH", "CRITICAL", "NOT_PROVIDED")
        },
        "duplicate_advisory_records_collapsed": sum(
            max(0, int(item["duplicate_occurrences"]) - 1) for item in findings
        ),
        "source_changes_applied": False,
        "local_issue_drafts": len(findings),
        "patch_proposal_count": 1,
        "ai_used": False,
    }
    _write_json(output_dir / "summary.json", summary)

    audit_dir = module_root / "reports" / "audit"
    audit_dir.mkdir(parents=True, exist_ok=True)
    audit_entry = {
        "event": "scanner_run_completed",
        "run_id": run_id,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "target": "test_repository",
        "scanner_status": status,
        "normalized_finding_count": len(findings),
        "source_changes_applied": False,
        "approval_required_for_actions": True,
    }
    with (audit_dir / "audit_log.jsonl").open("a", encoding="utf-8") as log:
        log.write(json.dumps(audit_entry, sort_keys=True) + "\n")

    print(f"Scan run: {run_id}")
    print(f"Normalized findings: {len(findings)} ({summary['categories']['sast']} SAST, {summary['categories']['dependency']} dependency)")
    print(f"Action plan: pending human review; no changes applied.")
    print(f"Report: {output_dir / 'report.html'}")
    print(f"Audit log: {audit_dir / 'audit_log.jsonl'}")
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module-root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    try:
        run_agent(args.module_root)
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
        print(f"agent error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
