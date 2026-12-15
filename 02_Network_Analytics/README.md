# Module 2: network analytics

## In plain English

This module reads a real Cisco telemetry archive, puts the rate measurements into consistent units, and highlights unusual periods for someone to investigate. Its candidate flags are statistical signals, not confirmed incidents.

This module is independently runnable and uses Python 3.10+ standard-library code. The primary vendor-specific analysis uses Cisco Innovation Edge telemetry with upstream case-file labels. Gemini and other hosted AI services are optional and are not used in the measured pipeline.

## Cisco telemetry analysis

The checked-in source archive is scenario 2 from the public [Cisco Innovation Edge telemetry repository](https://github.com/cisco-ie/telemetry). Upstream describes this scenario as a 1 Tb/s BGP-clear case with 11 anomalies. The included case file supplies 11 node-specific event windows. The archive is distributed under CDLA-Permissive-1.0; preserve the included `data/raw/cisco_ie/LICENSE.CDLA` and attribution if redistributing the raw source. File hashes, schema notes and units are documented in `docs/data_provenance.md`.

The pipeline reads `bgpclear.csv` directly from the 19 MB ZIP instead of unpacking its 263 MB CSV. It filters IOS-XR `latest/data-rate` interface telemetry, skips repeated header rows, and normalizes the reported rates (thousands of bit/s) to bit/s. For each node and whole UTC second, it averages repeated samples per interface and then sums interfaces. These are device interface aggregates, not unique end-to-end throughput or cumulative SNMP counter deltas.

The anomaly detector applies a median/MAD modified z-score independently per node, at a threshold of 3.5. It compares candidate timestamps retrospectively with the source event windows. It does not use event labels to fit the detector. This is not a held-out benchmark. Candidate times outside labeled windows have unknown ground truth and are not counted as benign or as false positives.

### Run the complete Cisco pipeline (Windows PowerShell)

```powershell
Set-Location D:\AI_Network_DevSecOps_Project\02_Network_Analytics
.\scripts\run_cisco_pipeline.ps1
```

This runs the tests, parses the source archive, detects statistical candidates, builds the local HTML report, and saves the PowerShell transcript. Outputs:

- `data/processed/cisco_bgpclear_metrics.csv`
- `reports/processed/cisco_bgpclear_summary.json`
- `reports/processed/cisco_bgpclear_anomalies.json`
- `reports/processed/cisco_bgpclear_report.html`
- `reports/processed/cisco_pipeline_run_2026-11-12.txt`

### Run individual steps

```powershell
py -3.13 -m unittest discover -s tests -v
py -3.13 src/cisco_telemetry.py --input data/raw/cisco_ie/bgpclear.csv.zip --events data/raw/cisco_ie/bgpclear_ground_truth.txt --output data/processed/cisco_bgpclear_metrics.csv --summary reports/processed/cisco_bgpclear_summary.json
py -3.13 src/cisco_anomaly.py --input data/processed/cisco_bgpclear_metrics.csv --output reports/processed/cisco_bgpclear_anomalies.json --threshold 3.5
py -3.13 src/cisco_report_builder.py --metrics data/processed/cisco_bgpclear_metrics.csv --summary reports/processed/cisco_bgpclear_summary.json --anomalies reports/processed/cisco_bgpclear_anomalies.json --output reports/processed/cisco_bgpclear_report.html
```

## Secondary daily-traffic sample

The earlier CC0 vnStat sample from Leibniz Universität Hannover remains included as a small secondary demonstration of daily byte-total conversion and missing-date reporting. Its separate commands and results are covered in `docs/data_provenance.md` and `reports/processed/report_milestone_2026-11-12.txt`. It is generic traffic data, not Cisco telemetry.

## Current Cisco run

The 2026-11-12 run parsed 743,514 source rows, skipped 77 repeated headers and 398,213 non-rate rows, and skipped 7 invalid rate rows. It retained 345,217 valid interface-rate samples and generated 9,480 node-second rows across 14 nodes. All 11 event windows yielded 529 labeled node-seconds. At threshold 3.5, the detector produced 2,963 candidate node-seconds; 414 of 529 labeled node-seconds (78.3%) had at least one candidate. Another 2,549 candidate node-seconds fell outside labeled windows, where the source gives no confirmed ground truth. These results are descriptive for this scenario, not a validated accuracy score.

Fifteen tests cover the existing daily sample, Cisco schema and aggregation, the actual compressed Cisco archive, anomaly overlap, and report structure. The report is generated locally with inline SVG charts and no hosted service.
