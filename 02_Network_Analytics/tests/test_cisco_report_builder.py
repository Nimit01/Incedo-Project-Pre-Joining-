import sys
import unittest
from pathlib import Path

MODULE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE_ROOT / "src"))

from cisco_report_builder import render_report


class CiscoReportTests(unittest.TestCase):
    def test_report_shows_source_labels_and_unknown_ground_truth_limit(self):
        rows = [
            {"timestamp_epoch": 1, "timestamp_utc": "2017-01-01T00:00:01+00:00", "node_name": "leaf1", "total_bps": 100.0, "event_active": False, "event_names": ""},
            {"timestamp_epoch": 2, "timestamp_utc": "2017-01-01T00:00:02+00:00", "node_name": "leaf1", "total_bps": 200.0, "event_active": True, "event_names": "bgp-clear"},
        ]
        summary = {"first_timestamp_utc": rows[0]["timestamp_utc"], "last_timestamp_utc": rows[-1]["timestamp_utc"], "valid_interface_rate_samples": 2, "normalized_node_second_rows": 2, "nodes": ["leaf1"], "event_windows_in_case_file": 1}
        findings = {
            "threshold": 3.5,
            "candidates": [{"node_name": "leaf1", "timestamp_utc": rows[1]["timestamp_utc"], "metric": "total_bps", "observed_value": 200, "robust_z_score": 4.0, "event_active": True, "event_names": "bgp-clear"}],
            "event_window_comparison": {"labeled_event_node_seconds": 1, "labeled_event_node_seconds_with_candidate": 1, "labeled_event_node_seconds_without_candidate": 0, "candidate_node_seconds_outside_labeled_windows": 0, "labeled_event_node_second_coverage_percent": 100.0},
        }
        document = render_report(rows, summary, findings)
        self.assertIn("Cisco network telemetry analytics", document)
        self.assertIn("source case-file windows", document)
        self.assertIn("unknown ground truth", document)
        self.assertIn("bgp-clear", document)
        self.assertEqual(document.count("<svg"), 1)


if __name__ == "__main__":
    unittest.main()
