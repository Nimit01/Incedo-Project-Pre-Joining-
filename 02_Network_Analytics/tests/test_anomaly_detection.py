import sys
import unittest
from pathlib import Path

MODULE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE_ROOT / "src"))

from anomaly_detection import detect_candidates
from network_analytics import normalized_rows, parse_daily_csv

RAW_SAMPLE = MODULE_ROOT / "data" / "raw" / "luh_vnstat_test_daily.csv"


class RobustBaselineTests(unittest.TestCase):
    def test_flags_known_high_synthetic_outlier(self):
        values = [100, 101, 99, 102, 98, 100, 101, 99, 1000]
        rows = [
            {"timestamp_utc": str(index), "rx_average_bps": str(value)}
            for index, value in enumerate(values)
        ]
        report = detect_candidates(rows, metrics=("rx_average_bps",))
        self.assertEqual(report["candidate_count"], 1)
        finding = report["candidates"][0]
        self.assertEqual(finding["timestamp_utc"], "8")
        self.assertEqual(finding["direction"], "high")
        self.assertGreater(finding["robust_z_score"], 3.5)
        self.assertEqual(finding["classification"], "statistical_candidate_unlabelled")

    def test_zero_mad_is_reported_without_infinite_json_score(self):
        values = [100, 100, 100, 100, 500]
        rows = [{"rx_average_bps": str(value)} for value in values]
        report = detect_candidates(rows, metrics=("rx_average_bps",))
        self.assertEqual(report["candidate_count"], 1)
        self.assertIsNone(report["candidates"][0]["robust_z_score"])
        self.assertEqual(report["metrics"]["rx_average_bps"]["status"], "zero_mad_fallback")

    def test_invalid_baseline_inputs_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "at least 3"):
            detect_candidates([{"rx_average_bps": "1"}], metrics=("rx_average_bps",))
        with self.assertRaisesRegex(ValueError, "finite positive"):
            detect_candidates(
                [{"rx_average_bps": "1"}] * 3,
                threshold=0,
                metrics=("rx_average_bps",),
            )

    def test_real_source_rows_produce_unlabelled_candidates(self):
        rows = normalized_rows(parse_daily_csv(RAW_SAMPLE))
        report = detect_candidates(rows)
        self.assertEqual(report["observations"], 30)
        self.assertGreater(report["candidate_count"], 0)
        self.assertIn("not confirmed faults or attacks", report["limitations"])


if __name__ == "__main__":
    unittest.main()