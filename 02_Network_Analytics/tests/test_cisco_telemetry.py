import csv
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

MODULE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE_ROOT / "src"))

from cisco_telemetry import parse_cisco_telemetry


FIELDS = ["name", "time", "Producer", "interface-name", "input-data-rate", "output-data-rate"]
RATE_NAME = "Cisco-IOS-XR-infra-statsd-oper:infra-statistics/interfaces/interface/latest/data-rate"
REAL_CISCO_ZIP = MODULE_ROOT / "data" / "raw" / "cisco_ie" / "bgpclear.csv.zip"
REAL_CISCO_EVENTS = MODULE_ROOT / "data" / "raw" / "cisco_ie" / "bgpclear_ground_truth.txt"


class CiscoTelemetryTests(unittest.TestCase):
    def test_real_cisco_archive_streams_expected_records_and_case_windows(self):
        rows, summary = parse_cisco_telemetry(REAL_CISCO_ZIP, REAL_CISCO_EVENTS)
        self.assertEqual(summary["source_data_rows_seen"], 743514)
        self.assertEqual(summary["repeated_header_rows_skipped"], 77)
        self.assertEqual(summary["valid_interface_rate_samples"], 345217)
        self.assertEqual(summary["normalized_node_second_rows"], 9480)
        self.assertEqual(summary["event_windows_in_case_file"], 11)
        self.assertEqual(summary["event_labeled_node_second_rows"], 529)
        self.assertEqual(len(summary["nodes"]), 14)
        self.assertEqual(len(rows), 9480)

    def test_averages_subsecond_samples_before_summing_interfaces_and_labels_event(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            zip_path = root / "telemetry.zip"
            event_path = root / "events.csv"
            output = root / "source.csv"
            with output.open("w", newline="", encoding="utf-8") as source:
                writer = csv.DictWriter(source, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerows([
                    {"name": RATE_NAME, "time": "1000100000000", "Producer": "leaf1", "interface-name": "Eth0", "input-data-rate": "100", "output-data-rate": "200"},
                    {"name": RATE_NAME, "time": "1000900000000", "Producer": "leaf1", "interface-name": "Eth0", "input-data-rate": "120", "output-data-rate": "240"},
                    {"name": RATE_NAME, "time": "1000500000000", "Producer": "leaf1", "interface-name": "Eth1", "input-data-rate": "50", "output-data-rate": "60"},
                    {"name": RATE_NAME, "time": "1001100000000", "Producer": "leaf1", "interface-name": "Eth0", "input-data-rate": "10", "output-data-rate": "20"},
                ])
            with zipfile.ZipFile(zip_path, "w") as archive:
                archive.write(output, "bgpclear.csv")
            event_path.write_text(
                "Node,Host,Start,End,Event,Type\nleaf1,None,1000,1000,bgp-clear,single\n",
                encoding="utf-8",
            )

            rows, summary = parse_cisco_telemetry(zip_path, event_path)

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["rx_bps"], 160000.0)
        self.assertEqual(rows[0]["tx_bps"], 280000.0)
        self.assertTrue(rows[0]["event_active"])
        self.assertFalse(rows[1]["event_active"])
        self.assertEqual(summary["normalized_node_second_rows"], 2)

    def test_repeated_headers_are_skipped_and_nonfinite_rates_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source.csv"
            events = root / "events.csv"
            with source.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerow({"name": RATE_NAME, "time": "time", "Producer": "Producer", "interface-name": "interface-name", "input-data-rate": "input-data-rate", "output-data-rate": "output-data-rate"})
                writer.writerow({"name": RATE_NAME, "time": "1000000000000", "Producer": "leaf1", "interface-name": "Eth0", "input-data-rate": "nan", "output-data-rate": "1"})
                writer.writerow({"name": RATE_NAME, "time": "1001000000000", "Producer": "leaf1", "interface-name": "Eth0", "input-data-rate": "1", "output-data-rate": "2"})
            events.write_text(
                "Node,Host,Start,End,Event,Type\nleaf1,None,999,999,clear,single\n",
                encoding="utf-8",
            )
            rows, summary = parse_cisco_telemetry(source, events)
        self.assertEqual(len(rows), 1)
        self.assertEqual(summary["repeated_header_rows_skipped"], 1)
        self.assertEqual(summary["invalid_rate_rows_skipped"], 1)


if __name__ == "__main__":
    unittest.main()
