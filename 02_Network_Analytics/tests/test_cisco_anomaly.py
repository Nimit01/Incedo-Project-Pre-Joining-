import sys
import unittest
from pathlib import Path

MODULE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE_ROOT / "src"))

from cisco_anomaly import analyze_cisco_rows


class CiscoAnomalyTests(unittest.TestCase):
    def test_per_node_outlier_is_compared_to_event_label_without_claiming_causation(self):
        rows = []
        for index, value in enumerate((10, 10, 10, 10, 10, 1000)):
            rows.append({
                "timestamp_utc": f"2017-01-01T00:00:0{index}+00:00",
                "node_name": "leaf1",
                "rx_bps": value,
                "tx_bps": value,
                "total_bps": value * 2,
                "event_active": index == 5,
                "event_names": "bgp-clear" if index == 5 else "",
                "event_types": "single" if index == 5 else "",
            })
        result = analyze_cisco_rows(rows)
        comparison = result["event_window_comparison"]
        self.assertEqual(comparison["labeled_event_node_seconds_with_candidate"], 1)
        self.assertEqual(comparison["candidate_node_seconds_outside_labeled_windows"], 0)
        self.assertEqual(result["candidate_node_seconds"], 1)
        self.assertIn("not a held-out benchmark", comparison["interpretation"])


if __name__ == "__main__":
    unittest.main()
