#!/usr/bin/env python3
"""Build a local HTML report for Cisco telemetry, source events, and candidates."""

from __future__ import annotations

import argparse
import csv
import html
import json
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any


def _chart(rows: list[dict[str, Any]], candidates: set[tuple[str, str]], title: str) -> str:
    width, height = 900, 250
    left, right, top, bottom = 74, 20, 25, 42
    plot_w, plot_h = width - left - right, height - top - bottom
    times = [int(row["timestamp_epoch"]) for row in rows]
    values = [float(row["total_bps"]) for row in rows]
    low, high = min(values), max(values)
    pad = max((high - low) * .08, abs(high) * .02, 1.0)
    y_min, y_max = low - pad, high + pad
    t_min, t_max = min(times), max(times)
    if t_min == t_max:
        t_max += 1
    x = lambda t: left + (t - t_min) / (t_max - t_min) * plot_w
    y = lambda value: top + (y_max - value) / (y_max - y_min) * plot_h

    grid: list[str] = []
    for i in range(5):
        yy = top + i * plot_h / 4
        value = y_max - i * (y_max - y_min) / 4
        grid.append(f'<line x1="{left}" y1="{yy:.1f}" x2="{width-right}" y2="{yy:.1f}" stroke="#dbe3ec"/>')
        grid.append(f'<text x="{left-8}" y="{yy+4:.1f}" text-anchor="end" class="axis">{value/1e6:,.0f} Mb/s</text>')

    # Shade each observed run of labeled seconds. The supplied event timestamps
    # are event windows, not labels inferred by the analytics.
    event_indices = [i for i, row in enumerate(rows) if row["event_active"]]
    bands: list[str] = []
    for start, end in _runs(event_indices):
        x1 = x(times[start])
        x2 = x(times[min(end + 1, len(times) - 1)])
        if x2 <= x1:
            x2 = min(width - right, x1 + 1.0)
        bands.append(f'<rect x="{x1:.1f}" y="{top}" width="{x2-x1:.1f}" height="{plot_h}" fill="#f59e0b" opacity=".18"><title>Source case-file event window</title></rect>')

    path = " ".join(f"{x(timestamp):.1f},{y(value):.1f}" for timestamp, value in zip(times, values))
    points: list[str] = []
    for row, timestamp, value in zip(rows, times, values):
        key = (str(row["node_name"]), str(row["timestamp_utc"]))
        if key in candidates:
            points.append(f'<circle cx="{x(timestamp):.1f}" cy="{y(value):.1f}" r="3.5" fill="#dc2626" stroke="white" stroke-width="1"><title>{html.escape(str(row["timestamp_utc"]))} statistical candidate</title></circle>')

    first = html.escape(str(rows[0]["timestamp_utc"])[11:19])
    last = html.escape(str(rows[-1]["timestamp_utc"])[11:19])
    safe_title = html.escape(title)
    return (
        f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{safe_title} total interface rate chart">'
        f'<title>{safe_title}</title>{"".join(grid)}{"".join(bands)}'
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{height-bottom}" stroke="#64748b"/>'
        f'<line x1="{left}" y1="{height-bottom}" x2="{width-right}" y2="{height-bottom}" stroke="#64748b"/>'
        f'<polyline points="{path}" fill="none" stroke="#4f46e5" stroke-width="1.8"/>{"".join(points)}'
        f'<text x="{left}" y="{height-12}" class="axis">{first} UTC</text>'
        f'<text x="{width-right}" y="{height-12}" text-anchor="end" class="axis">{last} UTC</text>'
        f'<text x="{width-250}" y="17" class="axis"><tspan fill="#f59e0b">■</tspan> source event window  <tspan fill="#dc2626">●</tspan> candidate</text>'
        '</svg>'
    )


def _runs(indices: list[int]) -> list[tuple[int, int]]:
    if not indices:
        return []
    result: list[tuple[int, int]] = []
    start = previous = indices[0]
    for index in indices[1:]:
        if index != previous + 1:
            result.append((start, previous))
            start = index
        previous = index
    result.append((start, previous))
    return result


def render_report(rows: list[dict[str, Any]], summary: dict[str, Any], findings: dict[str, Any]) -> str:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[str(row["node_name"])].append(row)
    candidates = {
        (str(item["node_name"]), str(item["timestamp_utc"]))
        for item in findings["candidates"]
        if item["metric"] == "total_bps"
    }
    panels: list[str] = []
    for node, node_rows in sorted(grouped.items()):
        node_rows.sort(key=lambda item: int(item["timestamp_epoch"]))
        event_seconds = sum(bool(row["event_active"]) for row in node_rows)
        node_candidates = sum(key[0] == node for key in candidates)
        median_rate = statistics.median(float(row["total_bps"]) for row in node_rows)
        panels.append(
            f'<section class="node"><h3>{html.escape(node)}</h3>'
            f'<p>{len(node_rows):,} node-second observations · median summed interface rate {median_rate/1e6:,.2f} Mb/s · '
            f'{event_seconds:,} labeled event seconds · {node_candidates:,} candidate seconds</p>'
            f'{_chart(node_rows, candidates, node)}</section>'
        )

    comparison = findings["event_window_comparison"]
    candidate_examples = sorted(
        (item for item in findings["candidates"] if item["metric"] == "total_bps"),
        key=lambda item: (item["node_name"], item["timestamp_utc"]),
    )[:100]
    table_rows = []
    for item in candidate_examples:
        score = item["robust_z_score"]
        score_text = "n/a (fallback)" if score is None else f"{float(score):.2f}"
        table_rows.append(
            '<tr>'
            f'<td>{html.escape(str(item["node_name"]))}</td>'
            f'<td>{html.escape(str(item["timestamp_utc"]))}</td>'
            f'<td>{float(item["observed_value"])/1e6:,.3f}</td>'
            f'<td>{score_text}</td>'
            f'<td>{"Yes" if item["event_active"] else "No"}</td>'
            f'<td>{html.escape(str(item["event_names"]))}</td>'
            '</tr>'
        )
    if not table_rows:
        table_rows.append('<tr><td colspan="6">No total-rate candidates.</td></tr>')

    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cisco telemetry analytics report</title>
<style>
:root {{font-family:system-ui,Segoe UI,sans-serif;color:#172033;background:#f4f7fb}}
body {{margin:0}} main {{max-width:1200px;margin:2rem auto;padding:0 1rem 3rem}}
header,.card,.node {{background:white;border:1px solid #dbe3ec;border-radius:12px;padding:1rem 1.25rem;margin:1rem 0}}
.grid {{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:.7rem}}
.metric {{background:#f4f7fb;padding:.8rem;border-radius:8px}} .metric strong {{display:block;font-size:1.35rem;margin-top:.25rem}}
.notice {{border-left:5px solid #d97706;padding:.8rem 1rem;background:#fff7ed}}
.muted,.axis {{color:#526176}} svg {{width:100%;height:auto}} .axis {{font:11px system-ui,sans-serif;fill:#526176}}
.table-wrap {{overflow-x:auto}} table {{border-collapse:collapse;width:100%}} th,td {{padding:.5rem;text-align:left;border-bottom:1px solid #dbe3ec}} th {{background:#edf2f8}}
</style></head><body><main>
<header><h1>Cisco network telemetry analytics</h1>
<p>Cisco Innovation Edge telemetry scenario 2: a BGP-clear scenario with source case-file event windows.</p>
<p><a href="https://github.com/cisco-ie/telemetry">Source repository</a> · Scenario documentation describes 1 Tb/s offered load and 11 anomalies. The analyzed CSV spans {html.escape(str(summary['first_timestamp_utc']))} to {html.escape(str(summary['last_timestamp_utc']))}.</p>
<p>License: Community Data License Agreement – Permissive 1.0. The original license text and attribution are included with the raw source.</p></header>
<div class="notice"><strong>Interpretation limits:</strong> rates come from Cisco IOS-XR interface telemetry. Within each UTC second, samples are averaged per interface and then summed by producer/device. A sum across interfaces can count the same traffic at multiple observation points, so it is not unique end-to-end throughput. Amber bands are source case-file windows; red points are statistical candidates. Candidate overlap does not establish cause. Samples outside labeled windows have unknown ground truth and are not counted as benign or false positives.</div>
<div class="grid">
<div class="metric">Valid interface-rate samples<strong>{int(summary['valid_interface_rate_samples']):,}</strong></div>
<div class="metric">Normalized device-second rows<strong>{int(summary['normalized_node_second_rows']):,}</strong></div>
<div class="metric">Devices<strong>{len(summary['nodes'])}</strong></div>
<div class="metric">Source event windows<strong>{int(summary['event_windows_in_case_file'])}</strong></div>
<div class="metric">Labeled device-seconds<strong>{int(comparison['labeled_event_node_seconds']):,}</strong></div>
<div class="metric">Labeled seconds with a candidate<strong>{int(comparison['labeled_event_node_seconds_with_candidate']):,} ({float(comparison['labeled_event_node_second_coverage_percent']):.1f}%)</strong></div>
<div class="metric">Candidate seconds outside labeled windows<strong>{int(comparison['candidate_node_seconds_outside_labeled_windows']):,}</strong></div>
</div>
<section class="card"><h2>Per-device interface rates</h2><p>Each chart shows summed reported total interface bit/s. Amber shading uses supplied event windows; red points mark total-rate candidates at threshold {float(findings['threshold']):.1f}.</p>{''.join(panels)}</section>
<section class="card"><h2>Candidate sample (first 100 total-rate rows)</h2><div class="table-wrap"><table><thead><tr><th>Node</th><th>Timestamp (UTC)</th><th>Total rate (Mb/s)</th><th>Modified z</th><th>In labeled window</th><th>Source event</th></tr></thead><tbody>{''.join(table_rows)}</tbody></table></div>
<p class="muted">The detector uses each device’s full-scenario median/MAD baseline, including labeled event windows. This retrospective analysis is not a held-out benchmark. It found candidates within {int(comparison['labeled_event_node_seconds_with_candidate']):,} of {int(comparison['labeled_event_node_seconds']):,} source-labeled device-seconds; {int(comparison['labeled_event_node_seconds_without_candidate']):,} labeled seconds had no candidate. Candidate seconds outside those windows have unknown status.</p></section>
<footer class="muted"><p>Generated locally from the published CSV and case file. No AI service was used to calculate the metrics.</p></footer>
</main></body></html>'''


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--anomalies", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    with args.metrics.open("r", encoding="utf-8-sig", newline="") as source:
        rows: list[dict[str, Any]] = []
        for row in csv.DictReader(source):
            row["timestamp_epoch"] = int(row["timestamp_epoch"])
            row["total_bps"] = float(row["total_bps"])
            row["event_active"] = row["event_active"].lower() == "true"
            rows.append(row)
    summary = json.loads(args.summary.read_text(encoding="utf-8"))
    anomalies = json.loads(args.anomalies.read_text(encoding="utf-8"))
    if not rows:
        parser.error(f"{args.metrics}: no telemetry rows")
    document = render_report(rows, summary, anomalies)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(document, encoding="utf-8")
    print(f"Generated Cisco telemetry report for {len(rows)} device-second rows across {len(summary['nodes'])} devices.")
    print(f"HTML report: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
