#!/usr/bin/env python3
"""Normalize the LUH vnStat daily traffic sample into byte and bit-rate metrics."""

from __future__ import annotations

import argparse
import csv
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

SECONDS_PER_DAY = 86_400
MIB_BYTES = 1_024 * 1_024
KIB_BYTES = 1_024


@dataclass(frozen=True)
class DailyRecord:
    day_index: int
    timestamp_epoch: int
    rx_mib: int
    tx_mib: int
    rx_kib: int
    tx_kib: int
    valid: int

    @property
    def timestamp_utc(self) -> str:
        return datetime.fromtimestamp(self.timestamp_epoch, tz=timezone.utc).isoformat()

    @property
    def rx_bytes(self) -> int:
        return self.rx_mib * MIB_BYTES + self.rx_kib * KIB_BYTES

    @property
    def tx_bytes(self) -> int:
        return self.tx_mib * MIB_BYTES + self.tx_kib * KIB_BYTES

    @property
    def total_bytes(self) -> int:
        return self.rx_bytes + self.tx_bytes

    @property
    def rx_average_bps(self) -> float:
        return self.rx_bytes * 8 / SECONDS_PER_DAY

    @property
    def tx_average_bps(self) -> float:
        return self.tx_bytes * 8 / SECONDS_PER_DAY

    @property
    def total_average_bps(self) -> float:
        return self.total_bytes * 8 / SECONDS_PER_DAY


def parse_daily_csv(path: Path) -> list[DailyRecord]:
    """Parse vnStat daily CSV rows and reject malformed or ambiguous records."""
    records: list[DailyRecord] = []
    seen_days: set[int] = set()
    seen_timestamps: set[int] = set()

    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source)
        for line_number, row in enumerate(reader, start=1):
            if not row or all(not cell.strip() for cell in row):
                continue
            if len(row) != 8:
                raise ValueError(
                    f"{path}:{line_number}: expected 8 comma-separated fields, got {len(row)}"
                )
            if row[0].strip() != "d":
                raise ValueError(
                    f"{path}:{line_number}: expected daily record type 'd', got {row[0]!r}"
                )

            try:
                day_index, timestamp, rx_mib, tx_mib, rx_kib, tx_kib, valid = (
                    int(cell.strip()) for cell in row[1:]
                )
            except ValueError as exc:
                raise ValueError(
                    f"{path}:{line_number}: all fields after type must be integers"
                ) from exc

            if day_index < 0 or timestamp <= 0:
                raise ValueError(
                    f"{path}:{line_number}: day index must be nonnegative and timestamp positive"
                )
            if min(rx_mib, tx_mib, rx_kib, tx_kib) < 0:
                raise ValueError(f"{path}:{line_number}: traffic values cannot be negative")
            if valid != 1:
                raise ValueError(f"{path}:{line_number}: dataset row is not marked as in use")
            if day_index in seen_days:
                raise ValueError(f"{path}:{line_number}: duplicate day index {day_index}")
            if timestamp in seen_timestamps:
                raise ValueError(f"{path}:{line_number}: duplicate timestamp {timestamp}")

            seen_days.add(day_index)
            seen_timestamps.add(timestamp)
            records.append(
                DailyRecord(
                    day_index=day_index,
                    timestamp_epoch=timestamp,
                    rx_mib=rx_mib,
                    tx_mib=tx_mib,
                    rx_kib=rx_kib,
                    tx_kib=tx_kib,
                    valid=valid,
                )
            )

    if not records:
        raise ValueError(f"{path}: no daily records found")
    return sorted(records, key=lambda record: record.timestamp_epoch)


def normalized_rows(records: Iterable[DailyRecord]) -> list[dict[str, object]]:
    """Return chronologically sorted, derived daily metrics."""
    rows: list[dict[str, object]] = []
    for record in records:
        rows.append(
            {
                "timestamp_utc": record.timestamp_utc,
                "timestamp_epoch": record.timestamp_epoch,
                "day_index": record.day_index,
                "rx_bytes": record.rx_bytes,
                "tx_bytes": record.tx_bytes,
                "total_bytes": record.total_bytes,
                "rx_average_bps": round(record.rx_average_bps, 6),
                "tx_average_bps": round(record.tx_average_bps, 6),
                "total_average_bps": round(record.total_average_bps, 6),
            }
        )
    return rows


def build_summary(rows: list[dict[str, object]], input_path: Path) -> dict[str, object]:
    total_rx = sum(int(row["rx_bytes"]) for row in rows)
    total_tx = sum(int(row["tx_bytes"]) for row in rows)
    peak = max(rows, key=lambda row: float(row["total_average_bps"]))
    intervals = [
        int(later["timestamp_epoch"]) - int(earlier["timestamp_epoch"])
        for earlier, later in zip(rows, rows[1:])
    ]
    max_gap_seconds = max(intervals, default=0)
    return {
        "dataset": "LUH vnStat daily network traffic sample",
        "source_file": str(input_path),
        "records": len(rows),
        "first_timestamp_utc": rows[0]["timestamp_utc"],
        "last_timestamp_utc": rows[-1]["timestamp_utc"],
        "observed_rx_bytes": total_rx,
        "observed_tx_bytes": total_tx,
        "observed_total_bytes": total_rx + total_tx,
        "mean_observed_daily_rx_average_bps": round(
            sum(float(row["rx_average_bps"]) for row in rows) / len(rows), 6
        ),
        "mean_observed_daily_tx_average_bps": round(
            sum(float(row["tx_average_bps"]) for row in rows) / len(rows), 6
        ),
        "peak_observed_daily_total_average_bps": peak["total_average_bps"],
        "peak_day_timestamp_utc": peak["timestamp_utc"],
        "observed_span_days": round(
            (int(rows[-1]["timestamp_epoch"]) - int(rows[0]["timestamp_epoch"])) / SECONDS_PER_DAY, 6
        ),
        "max_inter_record_gap_days": round(max_gap_seconds / SECONDS_PER_DAY, 6),
        "gaps_over_1_5_days": sum(gap > 1.5 * SECONDS_PER_DAY for gap in intervals),
        "interpretation": (
            "RX/TX values are per-day traffic totals from the source CSV. "
            "Average bit rates divide each daily total by 86400 seconds; "
            "these are not rates derived from cumulative interface-counter deltas."
        ),
    }


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Raw vnStat daily CSV")
    parser.add_argument("--output", type=Path, required=True, help="Normalized daily metrics CSV")
    parser.add_argument("--summary", type=Path, required=True, help="JSON summary output")
    args = parser.parse_args(argv)

    records = parse_daily_csv(args.input)
    rows = normalized_rows(records)
    write_csv(args.output, rows)
    summary = build_summary(rows, args.input)
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    args.summary.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    print(f"Processed {len(rows)} daily records.")
    print(f"Total RX: {summary['observed_rx_bytes']} bytes")
    print(f"Total TX: {summary['observed_tx_bytes']} bytes")
    print(f"Peak observed daily average throughput: {summary['peak_observed_daily_total_average_bps']} bit/s")
    print(f"Longest gap between records: {summary['max_inter_record_gap_days']} days")
    print(f"CSV report: {args.output}")
    print(f"JSON summary: {args.summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())