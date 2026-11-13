import sys
import tempfile
import unittest
from pathlib import Path

MODULE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE_ROOT / "src"))

from network_analytics import (
    KIB_BYTES,
    MIB_BYTES,
    SECONDS_PER_DAY,
    build_summary,
    normalized_rows,
    parse_daily_csv,
)

RAW_SAMPLE = MODULE_ROOT / "data" / "raw" / "luh_vnstat_test_daily.csv"


class DailyCsvTests(unittest.TestCase):
    def test_real_sample_has_30_rows_in_chronological_order(self):
        records = parse_daily_csv(RAW_SAMPLE)
        self.assertEqual(len(records), 30)
        timestamps = [record.timestamp_epoch for record in records]
        self.assertEqual(timestamps, sorted(timestamps))
        self.assertEqual(records[0].day_index, 29)
        self.assertEqual(records[-1].day_index, 0)

    def test_first_source_row_units_and_average_rate(self):
        records = parse_daily_csv(RAW_SAMPLE)
        newest = records[-1]
        self.assertEqual(newest.day_index, 0)
        self.assertEqual(newest.rx_bytes, 866 * MIB_BYTES + 290 * KIB_BYTES)
        self.assertEqual(newest.tx_bytes, 74 * MIB_BYTES + 150 * KIB_BYTES)
        self.assertAlmostEqual(
            newest.total_average_bps,
            (newest.rx_bytes + newest.tx_bytes) * 8 / SECONDS_PER_DAY,
        )

    def test_summary_exposes_missing_observation_gap(self):
        records = parse_daily_csv(RAW_SAMPLE)
        rows = normalized_rows(records)
        summary = build_summary(rows, RAW_SAMPLE)
        self.assertEqual(summary["records"], 30)
        self.assertGreater(summary["max_inter_record_gap_days"], 20)
        self.assertEqual(summary["gaps_over_1_5_days"], 1)

    def test_malformed_column_count_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            malformed = Path(temporary_directory) / "bad.csv"
            malformed.write_text("d,0,1532988029,866,74,290,150\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "expected 8"):
                parse_daily_csv(malformed)

    def test_duplicate_day_index_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            malformed = Path(temporary_directory) / "duplicate.csv"
            malformed.write_text(
                "d,0,1532988029,1,2,3,4,1\n"
                "d,0,1532901607,1,2,3,4,1\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "duplicate day index"):
                parse_daily_csv(malformed)


if __name__ == "__main__":
    unittest.main()