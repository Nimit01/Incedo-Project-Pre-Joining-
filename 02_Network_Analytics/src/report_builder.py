#!/usr/bin/env python3
"""Build a self-contained HTML report with inline SVG network metric charts."""

from __future__ import annotations

import argparse
import csv
import html
import json
from pathlib import Path
from typing import Any


COLORS = {
    "rx_average_bps": "#2563eb",
    "tx_average_bps": "#059669",
    "total_average_bps": "#7c3aed",
}


def render_svg_chart(
    rows: list[dict[str, str]],
    metric: str,
    title: str,
    candidates: list[dict[str, Any]],
) -> str:
    width, height = 960, 340
    left, right, top, bottom = 78, 24, 44, 62
    plot_width = width - left - right
    plot_height = height - top - bottom
    times = [int(row["timestamp_epoch"]) for row in rows]
    values = [float(row[metric]) for row in rows]
    low, high = min(values), max(values)
    padding = max((high - low) * 0.10, abs(high) * 0.05, 1.0)
    y_min, y_max = low - padding, high + padding
    t_min, t_max = min(times), max(times)
    if t_min == t_max:
        t_max = t_min + 1

    def x_for(timestamp: int) -> float:
        return left + (timestamp - t_min) / (t_max - t_min) * plot_width

    def y_for(value: float) -> float:
        return top + (y_max - value) / (y_max - y_min) * plot_height

    ticks = 4
    grid: list[str] = []
    for index in range(ticks + 1):
        y = top + index / ticks * plot_height
        value = y_max - index / ticks * (y_max - y_min)
        grid.append(
            f'<line x1="{left}" y1="{y:.2f}" x2="{width-right}" y2="{y:.2f}" '
            'stroke="#dbe3ec" stroke-width="1"/>'
        )
        grid.append(
            f'<text x="{left-10}" y="{y+4:.2f}" text-anchor="end" '
            f'class="axis-label">{value:,.0f}</text>'
        )

    points = " ".join(
        f"{x_for(timestamp):.2f},{y_for(value):.2f}"
        for timestamp, value in zip(times, values)
    )
    candidate_times = {
        (str(candidate.get("timestamp_utc", "")), candidate.get("metric"))
        for candidate in candidates
    }
    markers: list[str] = []
    for row, timestamp, value in zip(rows, times, values):
        if (str(row["timestamp_utc"]), metric) in candidate_times:
            markers.append(
                f'<circle cx="{x_for(timestamp):.2f}" cy="{y_for(value):.2f}" r="5" '
                'fill="#dc2626" stroke="#fff" stroke-width="1.5">'
                f'<title>{html.escape(str(row["timestamp_utc"]))}: {value:,.2f} bit/s candidate</title>'
                '</circle>'
            )

    first_date = html.escape(str(rows[0]["timestamp_utc"])[:10])
    last_date = html.escape(str(rows[-1]["timestamp_utc"])[:10])
    color = COLORS[metric]
    safe_title = html.escape(title)
    return (
        f'<svg class="chart" viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{safe_title} line chart">'
        f'<title>{safe_title}</title>'
        + "".join(grid)
        + f'<line x1="{left}" y1="{top}" x2="{left}" y2="{height-bottom}" stroke="#64748b"/>'
        + f'<line x1="{left}" y1="{height-bottom}" x2="{width-right}" y2="{height-bottom}" stroke="#64748b"/>'
        + f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2.5" '
        'stroke-linejoin="round" stroke-linecap="round"/>'
        + "".join(markers)
        + f'<text x="{left}" y="{height-24}" class="axis-label">{first_date}</text>'
        + f'<text x="{width-right}" y="{height-24}" text-anchor="end" class="axis-label">{last_date}</text>'
        + f'<text x="{width/2}" y="{height-5}" text-anchor="middle" class="axis-label">UTC date</text>'
        + f'<text x="18" y="{height/2}" transform="rotate(-90 18 {height/2})" '
        'text-anchor="middle" class="axis-label">Average bit/s per daily total</text>'
        + '<circle cx="745" cy="22" r="5" fill="#dc2626"/>'
        + '<text x="757" y="26" class="legend">statistical candidate</text>'
        + '</svg>'
    )


def render_html_report(
    rows: list[dict[str, str]],
    summary: dict[str, Any],
    anomaly_report: dict[str, Any],
) -> str:
    candidate_rows: list[str] = []
    for finding in anomaly_report["candidates"]:
        score = finding["robust_z_score"]
        score_text = "n/a (zero MAD)" if score is None else f"{float(score):.3f}"
        candidate_rows.append(
            "<tr>"
            f"<td>{html.escape(str(finding['timestamp_utc']))}</td>"
            f"<td>{html.escape(str(finding['metric']))}</td>"
            f"<td>{float(finding['observed_value']):,.3f}</td>"
            f"<td>{float(finding['baseline_median']):,.3f}</td>"
            f"<td>{html.escape(score_text)}</td>"
            f"<td>{html.escape(str(finding['direction']))}</td>"
            "</tr>"
        )
    if not candidate_rows:
        candidate_rows.append('<tr><td colspan="6">No candidates exceeded the configured threshold.</td></tr>')

    charts = "".join(
        f"<section><h3>{html.escape(title)}</h3>"
        + render_svg_chart(rows, metric, title, anomaly_report["candidates"])
        + "</section>"
        for metric, title in (
            ("rx_average_bps", "Receive traffic"),
            ("tx_average_bps", "Transmit traffic"),
            ("total_average_bps", "Combined traffic"),
        )
    )
    metrics_summary = "".join(
        f"<li><strong>{html.escape(metric)}</strong>: "
        f"median {float(values['median']):,.3f} bit/s; "
        f"MAD {float(values['median_absolute_deviation']):,.3f}</li>"
        for metric, values in anomaly_report["metrics"].items()
    )
    source_total = f"{int(summary['observed_total_bytes']):,}"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Network analytics report</title>
<style>
:root {{ color-scheme: light; font-family: system-ui, Segoe UI, sans-serif; color: #172033; background: #f4f7fb; }}
body {{ margin: 0; }} main {{ max-width: 1100px; margin: 2rem auto; padding: 0 1.25rem 3rem; }}
header, section, .summary, .notice {{ background: #fff; border: 1px solid #dbe3ec; border-radius: 12px; padding: 1rem 1.25rem; margin: 1rem 0; }}
h1 {{ margin-bottom: .35rem; }} h2 {{ margin-top: 0; }}
small, .muted {{ color: #526176; }} .summary {{ display: grid; grid-template-columns: repeat(auto-fit,minmax(190px,1fr)); gap: .8rem; }}
.metric {{ padding: .75rem; background: #f4f7fb; border-radius: 8px; }}
.metric strong {{ display: block; font-size: 1.2rem; margin-top: .3rem; }}
.chart {{ width: 100%; height: auto; }} .axis-label, .legend {{ font: 12px system-ui, sans-serif; fill: #526176; }}
.notice {{ border-left: 5px solid #d97706; }} table {{ border-collapse: collapse; width: 100%; background: #fff; }}
th, td {{ text-align: left; border-bottom: 1px solid #dbe3ec; padding: .55rem; }} th {{ background: #edf2f8; }}
.table-wrap {{ overflow-x: auto; }} code {{ overflow-wrap: anywhere; }}
</style>
</head>
<body>
<main>
<header>
<h1>Network traffic analytics</h1>
<p>Offline analysis of the Leibniz Universität Hannover vnStat daily traffic sample.</p>
<p class="muted">Source: <a href="https://doi.org/10.25835/LUIS.2">DOI 10.25835/LUIS.2</a> · License: CC0 1.0 Universal · 30 source records</p>
</header>
<div class="notice"><strong>Interpretation limits:</strong> the input contains per-day traffic totals, not cumulative SNMP counters. Rates divide each daily total by 86,400 seconds. The source has one inter-record timestamp gap over 1.5 days; its largest gap is {float(summary['max_inter_record_gap_days']):.5f} days. Red points are unlabelled statistical candidates, not confirmed faults, attacks, or incidents.</div>
<div class="summary">
<div class="metric">Observed RX total<strong>{int(summary['observed_rx_bytes']):,} bytes</strong></div>
<div class="metric">Observed TX total<strong>{int(summary['observed_tx_bytes']):,} bytes</strong></div>
<div class="metric">Total across observed rows<strong>{source_total} bytes</strong></div>
<div class="metric">Candidate metric rows<strong>{int(anomaly_report['candidate_count'])}</strong></div>
</div>
<section><h2>Observed traffic rates and candidates</h2>{charts}</section>
<section><h2>Baseline details</h2>
<p>Method: median absolute deviation modified z-score; absolute threshold {float(anomaly_report['threshold']):.2f}. Each metric has an independent baseline.</p>
<ul>{metrics_summary}</ul>
<p>{html.escape(str(anomaly_report['limitations']))}</p>
</section>
<section><h2>Candidate observations</h2>
<div class="table-wrap"><table><thead><tr><th>UTC timestamp</th><th>Metric</th><th>Observed bit/s</th><th>Median baseline</th><th>Modified z-score</th><th>Direction</th></tr></thead>
<tbody>{''.join(candidate_rows)}</tbody></table></div>
</section>
<footer class="muted"><p>Generated from local CSV and JSON artifacts. No hosted AI service was used for these measured values.</p></footer>
</main>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", type=Path, required=True, help="Normalized metrics CSV")
    parser.add_argument("--summary", type=Path, required=True, help="Ingestion summary JSON")
    parser.add_argument("--anomalies", type=Path, required=True, help="Anomaly candidate JSON")
    parser.add_argument("--output", type=Path, required=True, help="HTML report output")
    args = parser.parse_args(argv)

    with args.metrics.open("r", encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    summary = json.loads(args.summary.read_text(encoding="utf-8"))
    anomaly_report = json.loads(args.anomalies.read_text(encoding="utf-8"))
    if not rows:
        parser.error(f"{args.metrics}: no metric rows found")
    document = render_html_report(rows, summary, anomaly_report)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(document, encoding="utf-8")
    print(f"Generated HTML report for {len(rows)} observations.")
    print(f"Candidate metric rows: {anomaly_report['candidate_count']}")
    print(f"HTML report: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())