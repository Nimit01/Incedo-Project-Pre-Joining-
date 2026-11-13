import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

MODULE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE_ROOT / "agent"))

from approval_gate import approve_plan_item
from apply_approved_patch import apply_approved_patch


class PatchApplicationGateTests(unittest.TestCase):
    def test_patch_rejected_until_approved_then_hash_checked_and_backed_up(self):
        with tempfile.TemporaryDirectory() as temporary:
            module = Path(temporary) / "module"
            target = module / "test_repository" / "insecure_demo.py"
            target.parent.mkdir(parents=True)
            original = "print('before')\n"
            proposed = "print('after')\n"
            target.write_text(original, encoding="utf-8")
            run_dir = module / "reports" / "agent_runs" / "run-1"
            run_dir.mkdir(parents=True)
            plan_path = run_dir / "action_plan.json"
            proposal_path = run_dir / "patch_proposal.json"
            proposed_path = run_dir / "proposed.py"
            proposed_path.write_text(proposed, encoding="utf-8")
            base_hash = hashlib.sha256(target.read_bytes()).hexdigest()
            proposed_hash = hashlib.sha256(proposed_path.read_bytes()).hexdigest()
            plan_path.write_text(json.dumps({
                "run_id": "run-1",
                "actions": [{
                    "action_id": "patch12345678",
                    "status": "pending_human_review",
                    "patch_proposal": "patch_proposal.json",
                    "applied": False,
                }],
            }), encoding="utf-8")
            proposal_path.write_text(json.dumps({
                "action_id": "patch12345678",
                "target": "test_repository/insecure_demo.py",
                "base_sha256": base_hash,
                "proposed_sha256": proposed_hash,
                "proposed_source": "proposed.py",
                "status": "pending_human_review",
                "applied": False,
            }), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "explicit human approval"):
                apply_approved_patch(module, plan_path, proposal_path, "patch12345678")
            self.assertEqual(target.read_text(encoding="utf-8"), original)

            approve_plan_item(module, plan_path, "patch12345678", "APPROVE patch12345678", "reviewer")
            result = apply_approved_patch(module, plan_path, proposal_path, "patch12345678")
            self.assertTrue(result["applied"])
            self.assertEqual(target.read_text(encoding="utf-8"), proposed)
            self.assertEqual(result["backup"].read_text(encoding="utf-8"), original)
            audit = (module / "reports" / "audit" / "audit_log.jsonl").read_text(encoding="utf-8")
            self.assertIn("patch_applied_after_approval", audit)

    def test_patch_rejects_changed_preimage_after_approval(self):
        with tempfile.TemporaryDirectory() as temporary:
            module = Path(temporary) / "module"
            target = module / "test_repository" / "insecure_demo.py"
            target.parent.mkdir(parents=True)
            target.write_text("changed\n", encoding="utf-8")
            run_dir = module / "reports" / "agent_runs" / "run-2"
            run_dir.mkdir(parents=True)
            plan_path = run_dir / "action_plan.json"
            proposal_path = run_dir / "patch_proposal.json"
            (run_dir / "proposed.py").write_text("proposed\n", encoding="utf-8")
            plan_path.write_text(json.dumps({
                "run_id": "run-2",
                "actions": [{"action_id": "patch87654321", "status": "pending_human_review", "patch_proposal": "patch_proposal.json", "applied": False}],
            }), encoding="utf-8")
            proposal_path.write_text(json.dumps({
                "action_id": "patch87654321", "target": "test_repository/insecure_demo.py",
                "base_sha256": hashlib.sha256(b"expected\n").hexdigest(),
                "proposed_sha256": hashlib.sha256(b"proposed\n").hexdigest(),
                "proposed_source": "proposed.py", "status": "pending_human_review", "applied": False,
            }), encoding="utf-8")
            approve_plan_item(module, plan_path, "patch87654321", "APPROVE patch87654321", "reviewer")
            with self.assertRaisesRegex(ValueError, "stale patch"):
                apply_approved_patch(module, plan_path, proposal_path, "patch87654321")
            self.assertEqual(target.read_text(encoding="utf-8"), "changed\n")


if __name__ == "__main__":
    unittest.main()
