"""Run the project workflow in a private demo copy, never against the source fixture."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STATE_DIR = HERE / "state"
SANDBOXES = (STATE_DIR / "sandbox").resolve()
STATE_FILE = STATE_DIR / "agent_state.json"
CHAIN_FILE = STATE_DIR / "audit_chain.jsonl"
M3 = ROOT / "03_DevSecOps_Agent"
sys.path.insert(0, str(M3 / "agent"))
from approval_gate import approve_plan_item  # noqa: E402
from apply_approved_patch import apply_approved_patch  # noqa: E402


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def latest_run() -> Path:
    root = M3 / "reports" / "agent_runs"
    eligible = []
    for folder in root.iterdir():
        summary, findings, plan, proposal = (folder / name for name in
            ("summary.json", "normalized_findings.json", "action_plan.json", "patch_proposal.json"))
        if all(path.is_file() for path in (summary, findings, plan, proposal)):
            data = _read_json(summary)
            eligible.append((str(data.get("created_utc", folder.name)), folder))
    if not eligible:
        raise FileNotFoundError("No complete DevSecOps run with a patch proposal is available.")
    return max(eligible, key=lambda item: item[0])[1]


def load() -> dict[str, Any] | None:
    return _read_json(STATE_FILE) if STATE_FILE.is_file() else None


def _save(run: dict[str, Any] | None) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    if run is None:
        STATE_FILE.unlink(missing_ok=True)
    else:
        STATE_FILE.write_text(json.dumps(run, indent=2), encoding="utf-8")


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _hash(previous: str, body: dict[str, Any]) -> str:
    return hashlib.sha256((previous + _canonical(body)).encode("utf-8")).hexdigest()


def audit(actor: str, role: str, action: str, resource: str, outcome: str = "success") -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    rows = entries()
    previous = rows[-1]["hash"] if rows else "0" * 64
    body = {"ts": datetime.now(timezone.utc).isoformat(), "actor": actor, "role": role,
            "action": action, "resource": resource, "outcome": outcome, "prev": previous}
    entry = {**body, "hash": _hash(previous, body)}
    with CHAIN_FILE.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(entry, sort_keys=True) + "\n")


def entries() -> list[dict[str, Any]]:
    if not CHAIN_FILE.is_file():
        return []
    return [json.loads(line) for line in CHAIN_FILE.read_text(encoding="utf-8").splitlines() if line]


def verify_chain() -> dict[str, Any]:
    previous = "0" * 64
    rows = entries()
    for index, entry in enumerate(rows):
        body = {key: value for key, value in entry.items() if key != "hash"}
        if entry.get("prev") != previous or _hash(previous, body) != entry.get("hash"):
            return {"ok": False, "broken_at": index, "entries": len(rows)}
        previous = entry["hash"]
    return {"ok": True, "entries": len(rows)}


def _add_step(run: dict[str, Any], phase: str, tool: str, risk: str, status: str, why: str) -> None:
    run["steps"].append({"n": len(run["steps"]) + 1, "phase": phase, "tool": tool,
                         "risk": risk, "status": status, "why": why})


def start(actor: str) -> dict[str, Any]:
    active = load()
    if active and active.get("state") not in ("CLOSED", "RESET"):
        raise ValueError("An agent demo is already in progress. Reset it before starting another.")
    source_run = latest_run()
    findings = _read_json(source_run / "normalized_findings.json")
    proposal = _read_json(source_run / "patch_proposal.json")
    profile = _read_json(ROOT / "01_Function_Profiler/reports/sample_runs/latest_profile_llvm.json")
    network = _read_json(ROOT / "02_Network_Analytics/reports/processed/cisco_bgpclear_anomalies.json")
    source_fixture = M3 / "test_repository"
    target = (M3 / proposal["target"]).resolve()
    if not target.is_relative_to(source_fixture.resolve()) or not target.is_file():
        raise ValueError("The proposed patch target is not inside the Module 3 test fixture.")

    run_id = time.strftime("DEMO-%Y%m%d-%H%M%S", time.gmtime())
    sandbox_root = (SANDBOXES / run_id / "03_DevSecOps_Agent").resolve()
    if not sandbox_root.is_relative_to(SANDBOXES):
        raise ValueError("Refusing to create a sandbox outside the console state directory.")
    sandbox_root.mkdir(parents=True)
    shutil.copytree(source_fixture, sandbox_root / "test_repository")
    sandbox_run = sandbox_root / "reports" / "agent_runs" / source_run.name
    sandbox_run.parent.mkdir(parents=True)
    shutil.copytree(source_run, sandbox_run)
    sandbox_target = (sandbox_root / proposal["target"]).resolve()
    if not sandbox_target.is_relative_to((sandbox_root / "test_repository").resolve()):
        raise ValueError("Sandbox target escaped the copied fixture.")

    plan = _read_json(sandbox_run / "action_plan.json")
    function_count = len(profile.get("functions", []))
    slow = max(profile.get("functions", []), key=lambda item: item.get("max_ms", 0), default=None)
    slow_label = f"{slow['name']} ({slow['max_ms']:.1f} ms max)" if slow else "no function rows available"
    run = {"id": run_id, "state": "PLAN", "source_run": source_run.name,
           "sandbox": str(sandbox_root.relative_to(HERE).as_posix()), "action_id": proposal["action_id"],
           "started_by": actor, "approved_by": None, "executed_by": None,
           "baseline_findings": len(findings), "steps": []}
    _add_step(run, "OBSERVE", "read_findings", "READ_ONLY", "succeeded",
              f"{len(findings)} normalized findings in saved scan {source_run.name}")
    _add_step(run, "OBSERVE", "read_profile", "READ_ONLY", "succeeded",
              f"{function_count} measured C functions; slowest: {slow_label}")
    _add_step(run, "OBSERVE", "read_network", "READ_ONLY", "succeeded",
              f"{network.get('candidate_node_seconds', 0)} statistical candidate node-seconds across {len(network.get('nodes', {}))} nodes")
    sast = sum(item.get("category") == "sast" for item in findings)
    _add_step(run, "ANALYZE", "rank_findings", "READ_ONLY", "succeeded",
              f"{sast} SAST and {len(findings) - sast} dependency findings; review priorities from saved scan")
    draft_path = (STATE_DIR / "issue_drafts" / f"{run_id}.json").resolve()
    if not draft_path.is_relative_to(STATE_DIR.resolve()):
        raise ValueError("Refusing to write issue drafts outside console state.")
    draft_path.parent.mkdir(parents=True, exist_ok=True)
    draft_path.write_text(json.dumps([{"title": item.get("title"), "rule_id": item.get("rule_id"),
                                       "evidence_reference": item.get("evidence_reference")}
                                     for item in findings], indent=2), encoding="utf-8")
    _add_step(run, "ANALYZE", "draft_issues", "LOW_RISK", "succeeded",
              "Local draft file created; nothing was submitted externally")
    _add_step(run, "ACT", "apply_patch", "HIGH_RISK", "awaiting approval",
              "Patch can only run after reviewer approval and is restricted to the copied fixture sandbox")
    run["draft_file"] = str(draft_path.relative_to(HERE).as_posix())
    run["plan_actions"] = len(plan.get("actions", []))
    _save(run)
    audit(actor, "operator", "agent.run.start", run_id)
    return run


def approve(actor: str, run: dict[str, Any]) -> dict[str, Any]:
    if run.get("state") != "PLAN":
        raise ValueError("The agent run is not waiting for approval.")
    if actor == run.get("started_by"):
        raise PermissionError("The reviewer must be a different account from the operator.")
    sandbox_root = (HERE / run["sandbox"]).resolve()
    if not sandbox_root.is_relative_to(SANDBOXES):
        raise ValueError("Sandbox path is outside the console state directory.")
    plan_path = sandbox_root / "reports" / "agent_runs" / run["source_run"] / "action_plan.json"
    approve_plan_item(sandbox_root, plan_path, run["action_id"], f"APPROVE {run['action_id']}", actor)
    run["steps"][-1]["status"] = "approved"
    run["state"] = "APPROVED"
    run["approved_by"] = actor
    _save(run)
    audit(actor, "approver", "agent.action.approved", run["action_id"])
    return run


def execute(actor: str, run: dict[str, Any]) -> dict[str, Any]:
    if run.get("state") != "APPROVED":
        raise ValueError("The patch action has not been approved.")
    if actor in (run.get("started_by"), run.get("approved_by")):
        raise PermissionError("Execution requires a third, separate demo account.")
    sandbox_root = (HERE / run["sandbox"]).resolve()
    if not sandbox_root.is_relative_to(SANDBOXES):
        raise ValueError("Sandbox path is outside the console state directory.")
    sandbox_run = sandbox_root / "reports" / "agent_runs" / run["source_run"]
    result = apply_approved_patch(sandbox_root, sandbox_run / "action_plan.json",
                                  sandbox_run / "patch_proposal.json", run["action_id"])
    run["steps"][-1]["status"] = "succeeded"
    run["executed_by"] = actor
    audit(actor, "admin", "agent.action.executed", run["action_id"])

    try:
        rescan = subprocess.run([sys.executable, "-m", "bandit", "-r",
                                 str(sandbox_root / "test_repository"), "-f", "json", "-q"],
                                capture_output=True, text=True, timeout=120, check=False)
        parsed = json.loads(rescan.stdout or "{}")
        verification = f"Bandit scan finished; {len(parsed.get('results', []))} findings remain in sandbox"
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError):
        verification = "Bandit is unavailable here; sandbox patch applied, rescan skipped"
    _add_step(run, "VERIFY", "rescan", "READ_ONLY", "succeeded", verification)
    _add_step(run, "CLOSE", "write_report", "LOW_RISK", "succeeded",
              f"Run closed; sandbox copy at {result['target'].relative_to(HERE)}; source fixture unchanged")
    run["state"] = "CLOSED"
    _save(run)
    audit("agent:" + run["id"], "agent", "agent.run.closed", run["id"])
    return run


def reset(actor: str) -> dict[str, Any]:
    run = load()
    if run:
        run["state"] = "RESET"
        _save(run)
        audit(actor, "admin", "demo.reset", run["id"])
    return {"state": "IDLE", "steps": []}
