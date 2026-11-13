import json
import sys
import tempfile
import unittest
from pathlib import Path

MODULE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE_ROOT / "agent"))

from approval_gate import approve_plan_item


class ApprovalGateTests(unittest.TestCase):
    def test_action_requires_exact_human_confirmation_and_does_not_apply(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            module = root / "module"
            plan_path = module / "reports" / "agent_runs" / "run-1" / "action_plan.json"
            plan_path.parent.mkdir(parents=True)
            plan_path.write_text(json.dumps({
                "run_id": "run-1",
                "actions": [{"action_id": "abc123", "status": "pending_human_review", "applied": False}],
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "confirmation must exactly match"):
                approve_plan_item(module, plan_path, "abc123", "yes", "test reviewer")
            approved = approve_plan_item(module, plan_path, "abc123", "APPROVE abc123", "test reviewer")
            self.assertEqual(approved["status"], "approved_for_human_execution")
            self.assertFalse(approved["applied"])
            audit = (module / "reports" / "audit" / "audit_log.jsonl").read_text(encoding="utf-8")
            self.assertIn("action_plan_item_approved", audit)


if __name__ == "__main__":
    unittest.main()
