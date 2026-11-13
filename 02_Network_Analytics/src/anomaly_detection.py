#!/usr/bin/env python3
"""Flag unlabelled network-traffic observations that are extreme vs a robust baseline."""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from pathlib import Path
from typing import Any

METRICS = ("rx_average_bps", "tx_average_bps", "total_average_bps")
ROBUST_Z_SCALE = 0.6744897501960817


def detect_candidates(
    rows: list[dict[str, Any]],
    threshold: float = 3.5,
    metrics: tuple[str, ...] = METRICS,
) -> dict[str, Any]:
    """Use median/MAD modified z-scores; findings are candidates, not incident labels."""
    if len(rows) < 3:
        raise ValueError("at least 3 observations are required for a baseline")
    if not math.isfinite(threshold) or threshold <= 0:
        raise ValueError("threshold must be a finite positive number")

    candidates: list[dict[str, Any]] = []
    metric_baselines: dict[str, dict[str, Any]] = {}

    for metric in metrics:
        try:
            values = [float(row[metric]) for row in rows]
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"missing or non-numeric metric value: {metric}") from exc
        if not all(math.isfinite(value) for value in values):
            raise ValueError(f"metric contains a non-finite value: {metric}")

        median = statistics.median(values)
        mad = statistics.median(abs(value - median) for value in values)
        metric_baselines[metric] = {
            "median": median,
            "median_absolute_deviation": mad,
            "observations": len(values),
            "status": "usable" if mad > 0 else "zero_mad_fallback",
        }

        for row, value in zip(rows, values):
            difference = value - median
            if mad == 0:
                # A zero MAD is common in quantized/mostly-flat telemetry. Treating
                # every non-median value as an anomaly floods the output. Use an
                # explicit relative-deviation fallback; do not invent a z-score.
                fallback_limit = threshold * max(abs(median), 1.0)
                if abs(difference) < fallback_limit:
                    continue
                score = None
                is_candidate = True
                score_note = (
                    "MAD is zero; candidate requires an absolute deviation greater than "
                    f"threshold × max(|median|, 1) = {fallback_limit:g}. No standardized score is reported."
                )
            else:
                score = ROBUST_Z_SCALE * difference / mad
                is_candidate = abs(score) >= threshold
                score_note = "Modified z-score based on median and median absolute deviation."
            if not is_candidate:
                continue

            candidates.append(
                {
                    "timestamp_utc": row.get("timestamp_utc", ""),
                    "metric": metric,
                    "observed_value": value,
                    "baseline_median": median,
                    "median_absolute_deviation": mad,
                    "robust_z_score": None if score is None else round(score, 6),
                    "direction": "high" if difference > 0 else "low",
                    "classification": "statistical_candidate_unlabelled",
                    "score_note": score_note,
                }
            )

    return {
        "method": "median absolute deviation modified z-score",
        "threshold": threshold,
        "observations": len(rows),
        "metrics": metric_baselines,
        "candidate_count": len(candidates),
        "candidates": candidates,
        "limitations": (
            "The source has no incident labels. Candidates are statistical deviations, "
            "not confirmed faults or attacks. Metrics are per-day average rates derived "
            "from daily traffic totals. Missing calendar days are not interpolated."
        ),
    }


def load_normalized_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    if not rows:
        raise ValueError(f"{path}: no metric rows found")
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Normalized daily metrics CSV")
    parser.add_argument("--output", type=Path, required=True, help="JSON candidate report")
    parser.add_argument("--threshold", type=float, default=3.5, help="Absolute modified z-score cutoff")
    args = parser.parse_args(argv)

    rows = load_normalized_csv(args.input)
    report = detect_candidates(rows, threshold=args.threshold)
    report["input_file"] = str(args.input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")

    print(f"Analyzed {report['observations']} records across {len(report['metrics'])} metrics.")
    print(f"Statistical candidate rows: {report['candidate_count']}")
    print(f"JSON report: {args.output}")
    print("Candidates are unlabelled statistical deviations, not confirmed incidents.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
