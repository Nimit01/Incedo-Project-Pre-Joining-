# Dataset provenance and data dictionary

## Source

- Dataset title: Beispiel Netzwerkmessdaten (Example Network Measurement Data)
- Repository: Leibniz Universität Hannover research data repository
- Dataset DOI: https://doi.org/10.25835/LUIS.2
- Dataset page: https://data.uni-hannover.de/dataset/beispiel-netzwerkmessdaten
- Resource used: test_daily.csv
- Resource URL: https://data.uni-hannover.de/dataset/2ec5b8b1-eb9f-4d4e-ad05-7c64d4ec2d0a/resource/05fdf242-6950-4aeb-85f1-b89643d63b74/download/test_daily.csv
- Creators listed by the repository: Reiko Kaps, Christian Götte, Patrick Njofang, Christoph Köhler
- License listed in the repository metadata: CC0 1.0 Universal
- Retrieved: 2026-11-12
- Local file: data/raw/luh_vnstat_test_daily.csv
- Local byte length: 1007
- SHA-256: 8732915E44F39980FCD36A6C80D6C210ACD69F9D578D74567E356BD169853485

The repository metadata describes this as a sample export from vnStat. Its resource description gives the record layout. This dataset is not Cisco or Juniper telemetry. It is a permitted public network-traffic dataset selected for the first reproducible offline milestone. The mentor's Cisco/Juniper examples were suggestions, not a confirmed vendor-only requirement.

## Source CSV schema

The file has no header row. Each observed row has eight comma-separated fields:

| Position | Name | Meaning | Unit |
|---:|---|---|---|
| 1 | record_type | d for a daily record | text |
| 2 | day_index | vnStat daily database index; 0 is the newest/current day | integer |
| 3 | timestamp_epoch | Unix timestamp associated with that daily row | seconds |
| 4 | rx_mib | Received traffic total for that day | MiB |
| 5 | tx_mib | Transmitted traffic total for that day | MiB |
| 6 | rx_kib | Additional received traffic fraction | KiB |
| 7 | tx_kib | Additional transmitted traffic fraction | KiB |
| 8 | valid | vnStat's in-use marker; 1 means the row is populated | boolean-like integer |

The repository resource description documents this exact field order and states that the traffic fields are MiB and KiB. The parser combines them using 1 MiB = 1,048,576 bytes and 1 KiB = 1,024 bytes.

## Important interpretation

These rows contain daily traffic totals, not cumulative SNMP interface counters. The first processing milestone converts each day's RX/TX totals into bytes and estimates average bit rate by dividing by 86,400 seconds. It does not calculate counter deltas, infer packet loss, or claim precise instantaneous bandwidth.

Rows are sorted by timestamp for output. Missing calendar days are not filled or interpolated. This source has 30 records spanning 51.000081 days and contains one inter-record gap over 1.5 days; the maximum gap is 23.25662 days. The summary reports these gaps so later analysis cannot silently treat the rows as consecutive. A later tested milestone now applies a median/MAD baseline. Any controlled injected test anomaly is explicitly synthetic. Source candidates remain unlabelled statistical deviations, not verified incidents.

## Cisco telemetry source (vendor-specific Module 2 analysis)

- Publisher: Cisco Innovation Edge, public `cisco-ie/telemetry` repository.
- Repository: https://github.com/cisco-ie/telemetry
- Pinned source revision: `e2bd39fbafd0a6d716d5a34f1a2fe41e40b3bb86` (retrieved 2026-11-12).
- Scenario: folder `2`, `bgpclear.csv.zip`; the upstream repository describes scenario 2 as a 1 Tb/s BGP-clear case with 11 anomalies and a one-hour run. The CSV analyzed here spans 2017-06-29 16:34:34 to 17:24:30 UTC (49m56s).
- Event annotations: `bgpclear_ground_truth.txt`, distributed with scenario 2; 11 node-specific event windows.
- Local source files: `data/raw/cisco_ie/bgpclear.csv.zip`, `bgpclear_ground_truth.txt`, `baseline_header.txt`, and `LICENSE.CDLA`.
- Archive size: 19,134,187 bytes; SHA-256: `3446098EC49C136BE45B7E44ECA6E4AE45FC9CBA7AF49530FEB107E52987E8E9`.
- Event file size: 595 bytes; SHA-256: `4A8976C80B5CDC18F674796BC20701A46A41A83E42EBF5E504DAC89A348B4F67`.
- License: Community Data License Agreement – Permissive 1.0 (CDLA-Permissive-1.0). The exact upstream license text is retained beside the source. Preserve attribution and the license text when redistributing source data.

### Cisco CSV schema and normalization

The archive contains `bgpclear.csv` with 87 columns. The normalizer streams the archive rather than extracting its 263 MB CSV. It selects only telemetry rows whose `name` path is `Cisco-IOS-XR-infra-statsd-oper:infra-statistics/interfaces/interface/latest/data-rate`; 77 repeated header rows are skipped. The relevant fields are `time` (Unix nanoseconds), `Producer` (device/node), `interface-name`, `input-data-rate`, and `output-data-rate`. Cisco IOS-XR defines the input and output data-rate values in thousands of bits per second; the normalizer multiplies these by 1,000 to produce bit/s. [Cisco's IOS XR telemetry example](https://team-development.cisco.com/c/en/us/support/docs/ios-nx-os-software/ios-xr-software/216947-snmp-migration-to-telemetry-on-ios-xr.html) shows the matching sensor path and data-rate fields.

Rows are bucketed by device and whole UTC second. Multiple sub-second observations of the same interface in one second are averaged; those per-interface averages are then summed for each device-second. This avoids treating repeated samples of one interface as additional bandwidth. It is still an aggregate of interface measurements and can count traffic at multiple observation points; it is not unique end-to-end network throughput. The model treats these rates as telemetry, not cumulative SNMP counters, so it does not compute counter deltas.

The 11 source event windows label BGP-clear events for specific nodes. The robust outlier detector runs per node over the full scenario and uses the labels only for retrospective overlap reporting, not for fitting the detector. The evaluated series therefore are not a held-out benchmark. A sample outside a labeled window has unknown ground truth; it must not be counted as benign or as a false positive. Candidate overlap does not prove that a BGP clear caused a rate deviation.
