#!/usr/bin/env python3
"""Apply per-device robust outlier checks and compare with source event windows."""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from anomaly_detection import detect_candidates

METRICS = ("rx_bps", "tx_bps", "total_bps")


def analyze_cisco_rows(rows: list[dict[str, Any]], threshold: float = 3.5) -> dict[str, Any]:
    if not rows:
        raise ValueError("at least one normalized telemetry row is required")
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    lookup: dict[tuple[str, str], dict[str, Any]] = {}
    for row in rows:
        node = str(row.get("node_name", "")).strip()
        timestamp = str(row.get("timestamp_utc", "")).strip()
        if not node or not timestamp:
            raise ValueError("each row must include node_name and timestamp_utc")
        groups[node].append(row)
        lookup[(node, timestamp)] = row

    per_node: dict[str, dict[str, Any]] = {}
    candidates: list[dict[str, Any]] = []
    for node, node_rows in sorted(groups.items()):
        report = detect_candidates(node_rows, threshold=threshold, metrics=METRICS)
        per_node[node] = {
            "observations": len(node_rows),
            "metrics": report["metrics"],
            "candidate_metric_rows": report["candidate_count"],
        }
        for finding in report["candidates"]:
            finding["node_name"] = node
            source_row = lookup[(node, str(finding["timestamp_utc"]))]
            finding["event_active"] = bool(source_row.get("event_active", False))
            finding["event_names"] = source_row.get("event_names", "")
            finding["event_types"] = source_row.get("event_types", "")
            candidates.append(finding)

    event_node_seconds = {
        (str(row["node_name"]), str(row["timestamp_utc"]))
        for row in rows
        if bool(row.get("event_active", False))
    }
    candidate_node_seconds = {
        (str(finding["node_name"]), str(finding["timestamp_utc"]))
        for finding in candidates
    }
    detected_event_seconds = event_node_seconds & candidate_node_seconds
    candidate_event_seconds = candidate_node_seconds & event_node_seconds
    candidate_outside_labeled_windows = len(candidate_node_seconds - event_node_seconds)
    labeled_windows_without_candidate = len(event_node_seconds - candidate_node_seconds)

    return {
        "method": "per-node median/MAD modified z-score",
        "threshold": threshold,
        "observations": len(rows),
        "nodes": per_node,
        "candidate_metric_rows": len(candidates),
        "candidate_node_seconds": len(candidate_node_seconds),
        "candidates": candidates,
        "event_window_comparison": {
            "labeled_event_node_seconds": len(event_node_seconds),
            "labeled_event_node_seconds_with_candidate": len(detected_event_seconds),
            "labeled_event_node_seconds_without_candidate": labeled_windows_without_candidate,
            "candidate_node_seconds_inside_source_event_windows": len(candidate_event_seconds),
            "candidate_node_seconds_outside_labeled_windows": candidate_outside_labeled_windows,
            "labeled_event_node_second_coverage_percent": round(
                100 * len(detected_event_seconds) / len(event_node_seconds), 3
            ) if event_node_seconds else 0.0,
            "interpretation": (
                "Retrospective overlap with the dataset's case-file event windows only. "
                "The per-node baselines include the full scenario, including labeled windows; "
                "this is not a held-out benchmark and event overlap is not proof of causation. "
                "Samples outside labeled windows have unknown ground truth and are not counted "
                "as false positives or confirmed benign observations."
            ),
        },
        "limitations": (
            "Outliers are statistical candidates, not automatically faults or attacks. "
            "The source contains case-file labels for selected BGP-clear windows; absence "
            "of a label must not be interpreted as a confirmed benign state."
        ),
    }


def load_rows(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        rows: list[dict[str, Any]] = []
        for row in csv.DictReader(source):
            for key in (*METRICS, "timestamp_epoch"):
                row[key] = float(row[key]) if key != "timestamp_epoch" else int(row[key])
            row["event_active"] = row["event_active"].lower() == "true"
            rows.append(row)
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Cisco normalized metrics CSV")
    parser.add_argument("--output", type=Path, required=True, help="Candidate and label comparison JSON")
    parser.add_argument("--threshold", type=float, default=3.5)
    args = parser.parse_args(argv)
    report = analyze_cisco_rows(load_rows(args.input), threshold=args.threshold)
    report["input_file"] = str(args.input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    comparison = report["event_window_comparison"]
    print(f"Analyzed {report['observations']} node-second rows across {len(report['nodes'])} nodes.")
    print(f"Statistical candidate node-seconds: {report['candidate_node_seconds']}")
    print(
        "Event-window overlap: "
        f"{comparison['labeled_event_node_seconds_with_candidate']} of "
        f"{comparison['labeled_event_node_seconds']} labeled node-seconds have candidates."
    )
    print(f"JSON report: {args.output}")
    print("Overlap is retrospective and does not establish causation or benchmark performance.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
