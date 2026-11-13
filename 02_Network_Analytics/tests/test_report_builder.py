import sys
import unittest
from pathlib import Path

MODULE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE_ROOT / "src"))

from anomaly_detection import detect_candidates
from network_analytics import build_summary, normalized_rows, parse_daily_csv
from report_builder import render_html_report

RAW_SAMPLE = MODULE_ROOT / "data" / "raw" / "luh_vnstat_test_daily.csv"


class HtmlReportTests(unittest.TestCase):
    def test_report_embeds_three_charts_candidate_table_and_limitations(self):
        records = parse_daily_csv(RAW_SAMPLE)
        rows = normalized_rows(records)
        summary = build_summary(rows, RAW_SAMPLE)
        findings = detect_candidates(rows)
        document = render_html_report(rows, summary, findings)
        self.assertEqual(document.count('<svg class="chart"'), 3)
        self.assertIn("statistical candidate", document)
        self.assertIn("not confirmed faults", document)
        self.assertIn("23.25662 days", document)
        self.assertIn("Candidate observations", document)
        self.assertIn("2018-06-13", document)


if __name__ == "__main__":
    unittest.main()