"""Require an exact reviewer confirmation before an action-plan item is approved."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def approve_plan_item(
    module_root: Path,
    plan_path: Path,
    action_id: str,
    confirmation: str,
    reviewer: str,
) -> dict[str, Any]:
    module_root = module_root.resolve()
    plan_path = plan_path.resolve()
    allowed_root = (module_root / "reports" / "agent_runs").resolve()
    if not plan_path.is_relative_to(allowed_root):
        raise ValueError("approval plans must be inside reports/agent_runs")
    if not reviewer.strip():
        raise ValueError("reviewer name must be provided")
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    action = next((item for item in plan.get("actions", []) if item.get("action_id") == action_id), None)
    if action is None:
        raise ValueError(f"unknown action id: {action_id}")
    if action.get("status") != "pending_human_review" or action.get("applied") is not False:
        raise ValueError("action is not pending review or has already been applied")
    expected = f"APPROVE {action_id}"
    if confirmation != expected:
        raise ValueError(f"confirmation must exactly match: {expected}")

    proposal_path: Path | None = None
    proposal: dict[str, Any] | None = None
    if action.get("patch_proposal"):
        proposal_path = (plan_path.parent / str(action["patch_proposal"])).resolve()
        if proposal_path.parent != plan_path.parent or not proposal_path.is_file():
            raise ValueError("patch proposal must be a file beside its action plan")
        proposal = json.loads(proposal_path.read_text(encoding="utf-8"))
        if proposal.get("action_id") != action_id or proposal.get("applied") is not False:
            raise ValueError("patch proposal does not match a pending action")

    now = datetime.now(timezone.utc).isoformat()
    action["status"] = "approved_for_human_execution"
    action["approved_by"] = reviewer.strip()
    action["approved_utc"] = now
    action["applied"] = False
    plan_path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    if proposal is not None and proposal_path is not None:
        proposal["status"] = "approved_for_human_execution"
        proposal["approved_by"] = reviewer.strip()
        proposal["approved_utc"] = now
        proposal_path.write_text(json.dumps(proposal, indent=2) + "\n", encoding="utf-8")
    audit_path = module_root / "reports" / "audit" / "audit_log.jsonl"
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    with audit_path.open("a", encoding="utf-8") as log:
        log.write(json.dumps({
            "event": "action_plan_item_approved",
            "run_id": plan.get("run_id"),
            "action_id": action_id,
            "timestamp_utc": now,
            "reviewer": reviewer.strip(),
            "applied": False,
            "note": "Approval records human review only; this command does not apply a patch or make an external change.",
        }, sort_keys=True) + "\n")
    return action


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--action-id", required=True)
    parser.add_argument("--reviewer", required=True, help="Name of the human reviewer")
    args = parser.parse_args(argv)
    try:
        confirmation = input(f"Type APPROVE {args.action_id} after reviewing the action plan: ")
        action = approve_plan_item(
            Path(__file__).resolve().parents[1], args.plan, args.action_id, confirmation, args.reviewer
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Approval not recorded: {exc}", file=sys.stderr)
        return 2
    print(f"Approval recorded for {action['action_id']}; no changes were applied.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
