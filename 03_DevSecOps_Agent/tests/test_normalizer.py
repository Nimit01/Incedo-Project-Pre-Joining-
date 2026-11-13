import sys
import tempfile
import unittest
from pathlib import Path

MODULE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE_ROOT / "agent"))

from normalizer import deduplicate, normalize_bandit, normalize_pip_audit, triage


class FindingNormalizerTests(unittest.TestCase):
    def test_bandit_paths_are_relative_and_credential_like_message_is_redacted(self):
        raw = {
            "results": [{
                "test_id": "B105",
                "issue_severity": "LOW",
                "issue_confidence": "MEDIUM",
                "issue_text": "Possible password: 'do-not-preserve-this-value'",
                "filename": str(MODULE_ROOT / "test_repository" / "insecure_demo.py"),
                "line_number": 5,
                "issue_cwe": {"id": 259},
                "more_info": "https://bandit.readthedocs.io/",
            }]
        }
        finding = normalize_bandit(raw, MODULE_ROOT, "raw/bandit.json")[0]
        self.assertEqual(finding["location"]["path"], "test_repository/insecure_demo.py")
        self.assertNotIn("do-not-preserve-this-value", finding["title"])
        self.assertIn("[REDACTED]", finding["title"])
        self.assertEqual(triage(finding)["review_priority"], "LOW")

    def test_duplicate_dependency_advisory_records_collapse_by_fingerprint(self):
        raw = {"dependencies": [{
            "name": "requests",
            "version": "2.19.1",
            "vulns": [
                {"id": "PYSEC-2018-28", "fix_versions": ["2.20.0"]},
                {"id": "PYSEC-2018-28", "fix_versions": ["2.20.0"]},
            ],
        }]}
        findings = normalize_pip_audit(raw, "test_repository/requirements-vulnerable.txt", "raw/pip.json")
        unique = deduplicate(findings)
        result = triage(unique[0])
        self.assertEqual(len(unique), 1)
        self.assertEqual(unique[0]["duplicate_occurrences"], 2)
        self.assertEqual(unique[0]["severity"], "NOT_PROVIDED")
        self.assertEqual(result["review_priority"], "REVIEW_REQUIRED")
        self.assertTrue(result["human_review_required"])
        self.assertFalse(result["automated_change_applied"])


if __name__ == "__main__":
    unittest.main()
