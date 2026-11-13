import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

MODULE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE_ROOT / "agent"))

from scanner_agent import _build_patch_proposal


class PatchProposalTests(unittest.TestCase):
    def test_proposal_is_a_reviewable_diff_and_does_not_edit_fixture(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            fixture = root / "test_repository" / "insecure_demo.py"
            fixture.parent.mkdir(parents=True)
            shutil.copyfile(MODULE_ROOT / "test_repository" / "insecure_demo.py", fixture)
            before = fixture.read_bytes()
            output = root / "reports" / "agent_runs" / "run-1"
            output.mkdir(parents=True)

            proposal = _build_patch_proposal(root, output, "run-1")

            self.assertEqual(fixture.read_bytes(), before)
            proposed = (output / proposal["proposed_source"]).read_text(encoding="utf-8")
            diff = (output / proposal["diff_file"]).read_text(encoding="utf-8")
            self.assertIn("shell=False", proposed)
            self.assertIn("ALLOWED_COMMANDS", proposed)
            self.assertIn('os.environ["APP_DEMO_PASSWORD"]', proposed)
            self.assertNotIn("fake-demo-password-not-a-secret", proposed)
            self.assertIn("-", diff)
            self.assertEqual(proposal["base_sha256"], hashlib.sha256(before).hexdigest())
            self.assertEqual(proposal["status"], "pending_human_review")
            self.assertFalse(proposal["applied"])


if __name__ == "__main__":
    unittest.main()
