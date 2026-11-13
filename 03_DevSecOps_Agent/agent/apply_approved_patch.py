"""Apply only a reviewed patch proposal whose target still matches its saved hash."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def apply_approved_patch(
    module_root: Path, plan_path: Path, proposal_path: Path, action_id: str
) -> dict[str, Any]:
    module_root = module_root.resolve()
    plan_path = plan_path.resolve()
    proposal_path = proposal_path.resolve()
    allowed_runs = (module_root / "reports" / "agent_runs").resolve()
    if not plan_path.is_relative_to(allowed_runs) or not proposal_path.is_relative_to(allowed_runs):
        raise ValueError("plan and patch proposal must be inside reports/agent_runs")
    if plan_path.parent != proposal_path.parent:
        raise ValueError("plan and patch proposal must come from the same scan run")
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    proposal = json.loads(proposal_path.read_text(encoding="utf-8"))
    action = next((item for item in plan.get("actions", []) if item.get("action_id") == action_id), None)
    if action is None or action.get("patch_proposal") != proposal_path.name:
        raise ValueError("action plan does not authorize this patch proposal")
    if action.get("status") != "approved_for_human_execution" or action.get("applied") is not False:
        raise ValueError("patch action has not received explicit human approval")
    reviewer = str(action.get("approved_by") or "")
    approved_utc = str(action.get("approved_utc") or "")
    if not reviewer or not approved_utc:
        raise ValueError("approval record is incomplete")
    audit_path = module_root / "reports" / "audit" / "audit_log.jsonl"
    approval_found = False
    if audit_path.is_file():
        for line in audit_path.read_text(encoding="utf-8").splitlines():
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            if (
                entry.get("event") == "action_plan_item_approved"
                and entry.get("run_id") == plan.get("run_id")
                and entry.get("action_id") == action_id
                and entry.get("reviewer") == reviewer
                and entry.get("timestamp_utc") == approved_utc
            ):
                approval_found = True
                break
    if not approval_found:
        raise ValueError("matching human approval event is missing from the audit log")
    if (proposal.get("action_id") != action_id
            or proposal.get("status") != "approved_for_human_execution"
            or proposal.get("applied") is not False):
        raise ValueError("proposal does not match the approved pending action")

    safe_root = (module_root / "test_repository").resolve()
    target = (module_root / str(proposal.get("target", ""))).resolve()
    if not target.is_relative_to(safe_root) or target == safe_root:
        raise ValueError("patch target must remain inside test_repository")
    proposed_path = (proposal_path.parent / str(proposal.get("proposed_source", ""))).resolve()
    if proposed_path.parent != proposal_path.parent or not proposed_path.is_file():
        raise ValueError("proposed source must be a file in the scan-run folder")
    original_bytes = target.read_bytes()
    proposed_bytes = proposed_path.read_bytes()
    original_hash = hashlib.sha256(original_bytes).hexdigest()
    proposed_hash = hashlib.sha256(proposed_bytes).hexdigest()
    if original_hash != proposal.get("base_sha256"):
        raise ValueError("target changed since the proposal was generated; refusing to apply stale patch")
    if proposed_hash != proposal.get("proposed_sha256"):
        raise ValueError("proposed source hash does not match the reviewed patch metadata")

    backup_dir = proposal_path.parent / "backups"
    backup_dir.mkdir(exist_ok=True)
    backup = backup_dir / (target.name + ".before-approval")
    with backup.open("xb") as destination:
        destination.write(original_bytes)
    temporary_target = target.with_name(target.name + ".approved.tmp")
    temporary_target.write_bytes(proposed_bytes)
    os.replace(temporary_target, target)

    now = datetime.now(timezone.utc).isoformat()
    action["status"] = "applied_after_human_approval"
    action["applied"] = True
    action["applied_utc"] = now
    action["backup"] = str(backup.relative_to(module_root).as_posix())
    proposal["status"] = "applied_after_human_approval"
    proposal["applied"] = True
    proposal["applied_utc"] = now
    plan_path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    proposal_path.write_text(json.dumps(proposal, indent=2) + "\n", encoding="utf-8")
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    with audit_path.open("a", encoding="utf-8") as log:
        log.write(json.dumps({
            "event": "patch_applied_after_approval",
            "run_id": plan.get("run_id"),
            "action_id": action_id,
            "timestamp_utc": now,
            "reviewer": action.get("approved_by"),
            "target": proposal["target"],
            "before_sha256": original_hash,
            "after_sha256": proposed_hash,
            "backup": str(backup.relative_to(module_root).as_posix()),
        }, sort_keys=True) + "\n")
    return {"target": target, "backup": backup, "action_id": action_id, "applied": True}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--proposal", type=Path, required=True)
    parser.add_argument("--action-id", required=True)
    args = parser.parse_args(argv)
    try:
        result = apply_approved_patch(
            Path(__file__).resolve().parents[1], args.plan, args.proposal, args.action_id
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Patch not applied: {exc}", file=sys.stderr)
        return 2
    print(f"Applied approved patch to {result['target']}; original saved at {result['backup']}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
