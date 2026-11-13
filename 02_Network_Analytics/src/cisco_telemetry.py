#!/usr/bin/env python3
"""Normalize Cisco Innovation Edge interface-rate telemetry and event windows."""

from __future__ import annotations

import argparse
import csv
import json
import math
import zipfile
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, TextIO

DATASET_MEMBER = "bgpclear.csv"
RATE_PATH_SUFFIX = "/interfaces/interface/latest/data-rate"
NANOSECONDS_PER_SECOND = 1_000_000_000
KILOBITS_PER_SECOND_TO_BITS_PER_SECOND = 1_000


@dataclass(frozen=True)
class EventWindow:
    node: str
    start_epoch: int
    end_epoch: int
    event: str
    event_type: str


def load_event_windows(path: Path) -> list[EventWindow]:
    windows: list[EventWindow] = []
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        required = {"Node", "Start", "End", "Event", "Type"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(f"{path}: case file must contain columns {sorted(required)}")
        for line_number, row in enumerate(reader, start=2):
            try:
                node = (row["Node"] or "").strip()
                start = int(row["Start"])
                end = int(row["End"])
                event = (row["Event"] or "").strip()
                event_type = (row["Type"] or "").strip()
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"{path}:{line_number}: malformed event row") from exc
            if not node or not event or not event_type or start <= 0 or end < start:
                raise ValueError(f"{path}:{line_number}: invalid event values")
            windows.append(EventWindow(node, start, end, event, event_type))
    if not windows:
        raise ValueError(f"{path}: no event windows found")
    return windows


def _open_dataset(path: Path) -> tuple[TextIO, zipfile.ZipFile | None]:
    """Open either the distributed ZIP or an extracted CSV, as UTF-8 text."""
    if zipfile.is_zipfile(path):
        archive = zipfile.ZipFile(path)
        try:
            member = archive.open(DATASET_MEMBER, "r")
        except KeyError:
            archive.close()
            raise ValueError(f"{path}: expected {DATASET_MEMBER!r} inside the ZIP") from None
        import io

        return io.TextIOWrapper(member, encoding="utf-8", newline=""), archive
    return path.open("r", encoding="utf-8-sig", newline=""), None


def parse_cisco_telemetry(
    data_path: Path, event_path: Path
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Stream, bucket, and aggregate per-interface rates without loading source CSV."""
    events = load_event_windows(event_path)
    # key: (node, UTC whole-second bucket, interface); values hold samples and sums.
    aggregates: dict[tuple[str, int, str], list[float | int]] = defaultdict(lambda: [0, 0.0, 0.0])
    source_records = 0
    repeated_headers = 0
    non_rate_records = 0
    invalid_rates = 0
    source, archive = _open_dataset(data_path)
    try:
        reader = csv.DictReader(source)
        required = {"name", "time", "Producer", "interface-name", "input-data-rate", "output-data-rate"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(f"{data_path}: missing required Cisco telemetry columns")
        for line_number, row in enumerate(reader, start=2):
            source_records += 1
            # Source file periodically repeats its header within the telemetry stream.
            if row.get("time") == "time":
                repeated_headers += 1
                continue
            if not (row.get("name") or "").endswith(RATE_PATH_SUFFIX):
                non_rate_records += 1
                continue
            try:
                epoch_ns = int(row["time"])
                node = (row["Producer"] or "").strip()
                interface = (row["interface-name"] or "").strip()
                input_rate = float(row["input-data-rate"])
                output_rate = float(row["output-data-rate"])
            except (KeyError, TypeError, ValueError):
                invalid_rates += 1
                continue
            if epoch_ns <= 0 or not node or not interface or not all(
                math.isfinite(value) and value >= 0 for value in (input_rate, output_rate)
            ):
                invalid_rates += 1
                continue
            second = epoch_ns // NANOSECONDS_PER_SECOND
            # Cisco IOS-XR infra-statsd-oper reports these values in thousands of bps.
            input_rate *= KILOBITS_PER_SECOND_TO_BITS_PER_SECOND
            output_rate *= KILOBITS_PER_SECOND_TO_BITS_PER_SECOND
            state = aggregates[(node, second, interface)]
            state[0] = int(state[0]) + 1
            state[1] = float(state[1]) + input_rate
            state[2] = float(state[2]) + output_rate
    finally:
        source.close()
        if archive is not None:
            archive.close()

    if not aggregates:
        raise ValueError(f"{data_path}: no valid {RATE_PATH_SUFFIX} telemetry rows")

    # Average repeated sub-second samples for each interface, then sum interfaces
    # for a node and second. This avoids counting each repeated sample as new load.
    per_node_second: dict[tuple[str, int], list[float | int]] = defaultdict(lambda: [0, 0.0, 0.0])
    for (node, second, _interface), (count, input_sum, output_sum) in aggregates.items():
        key = (node, second)
        state = per_node_second[key]
        state[0] = int(state[0]) + 1
        state[1] = float(state[1]) + float(input_sum) / int(count)
        state[2] = float(state[2]) + float(output_sum) / int(count)

    rows: list[dict[str, Any]] = []
    for (node, second), (interface_count, input_bps, output_bps) in sorted(per_node_second.items()):
        active_events = [
            event for event in events
            if event.node == node and event.start_epoch <= second <= event.end_epoch
        ]
        rows.append(
            {
                "timestamp_epoch": int(second),
                "timestamp_utc": datetime.fromtimestamp(int(second), tz=timezone.utc).isoformat(),
                "node_name": node,
                "interface_count": int(interface_count),
                "rx_bps": round(float(input_bps), 6),
                "tx_bps": round(float(output_bps), 6),
                "total_bps": round(float(input_bps) + float(output_bps), 6),
                "event_active": bool(active_events),
                "event_names": ";".join(sorted({event.event for event in active_events})),
                "event_types": ";".join(sorted({event.event_type for event in active_events})),
            }
        )

    nodes = sorted({str(row["node_name"]) for row in rows})
    return rows, {
        "dataset": "Cisco Innovation Edge telemetry scenario 2 (BGP clear)",
        "source_file": str(data_path),
        "event_file": str(event_path),
        "telemetry_path_filter": RATE_PATH_SUFFIX,
        "source_data_rows_seen": source_records,
        "repeated_header_rows_skipped": repeated_headers,
        "non_interface_rate_rows_skipped": non_rate_records,
        "invalid_rate_rows_skipped": invalid_rates,
        "valid_interface_rate_samples": sum(int(values[0]) for values in aggregates.values()),
        "normalized_node_second_rows": len(rows),
        "nodes": nodes,
        "event_windows_in_case_file": len(events),
        "event_labeled_node_second_rows": sum(bool(row["event_active"]) for row in rows),
        "first_timestamp_utc": rows[0]["timestamp_utc"],
        "last_timestamp_utc": rows[-1]["timestamp_utc"],
        "note": (
            "Input/output data-rate values are instantaneous interface rates in bit/s. "
            "For each node and whole UTC second, repeated sub-second samples are averaged "
            "per interface and then interface rates are summed. These sums are telemetry "
            "aggregates, not unique end-to-end network throughput. Source event windows "
            "are labels from the accompanying case file, not labels inferred by this pipeline."
        ),
    }


def write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as destination:
        writer = csv.DictWriter(destination, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Cisco source CSV or distributed ZIP")
    parser.add_argument("--events", type=Path, required=True, help="Cisco case-file event windows")
    parser.add_argument("--output", type=Path, required=True, help="Normalized node-second metrics CSV")
    parser.add_argument("--summary", type=Path, required=True, help="Ingestion summary JSON")
    args = parser.parse_args(argv)
    rows, summary = parse_cisco_telemetry(args.input, args.events)
    write_rows(args.output, rows)
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    args.summary.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"Processed {summary['valid_interface_rate_samples']} Cisco interface-rate samples.")
    print(f"Normalized to {len(rows)} node-second rows across {len(summary['nodes'])} devices.")
    print(f"Source event windows: {summary['event_windows_in_case_file']}; labeled rows: {summary['event_labeled_node_second_rows']}.")
    print(f"Normalized CSV: {args.output}")
    print(f"JSON summary: {args.summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
