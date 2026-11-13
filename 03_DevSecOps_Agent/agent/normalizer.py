"""Normalize Bandit and pip-audit JSON without retaining credential-like values."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

_SECRET_VALUE = re.compile(
    r"(?i)\b(password|passwd|secret|token|api[_ -]?key)(\s*[:=]\s*)['\"]?[^'\"\s,;]+"
)


def _safe_text(value: object) -> str:
    return _SECRET_VALUE.sub(r"\1\2[REDACTED]", str(value))


def _fingerprint(parts: list[str]) -> str:
    canonical = "|".join(part.strip().casefold() for part in parts)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _relative_location(filename: object, root: Path) -> str:
    if not filename:
        return ""
    candidate = Path(str(filename))
    try:
        return candidate.resolve().relative_to(root.resolve()).as_posix()
    except (OSError, ValueError):
        # Avoid exposing absolute host paths in normalized results.
        return candidate.name


def normalize_bandit(data: dict[str, Any], project_root: Path, raw_reference: str) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for index, result in enumerate(data.get("results", [])):
        path = _relative_location(result.get("filename"), project_root)
        line = int(result.get("line_number") or 0)
        rule_id = str(result.get("test_id") or "UNKNOWN")
        severity = str(result.get("issue_severity") or "UNKNOWN").upper()
        confidence = str(result.get("issue_confidence") or "UNKNOWN").upper()
        message = _safe_text(result.get("issue_text", ""))
        cwe = result.get("issue_cwe") or {}
        url = result.get("more_info", "")
        fingerprint = _fingerprint(["bandit", rule_id, path, str(line)])
        normalized.append(
            {
                "fingerprint": fingerprint,
                "scanner": "bandit",
                "category": "sast",
                "rule_id": rule_id,
                "title": message,
                "severity": severity,
                "confidence": confidence,
                "location": {"path": path, "line": line},
                "package": None,
                "package_version": None,
                "advisory_id": None,
                "cwe_id": cwe.get("id"),
                "fix_versions": [],
                "advisory_url": url,
                "evidence_reference": f"{raw_reference}#/results/{index}",
            }
        )
    return normalized


def normalize_pip_audit(data: dict[str, Any], manifest_path: str, raw_reference: str) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for dependency_index, dependency in enumerate(data.get("dependencies", [])):
        name = str(dependency.get("name") or "UNKNOWN")
        version = str(dependency.get("version") or "UNKNOWN")
        for vulnerability_index, vulnerability in enumerate(dependency.get("vulns", [])):
            advisory_id = str(vulnerability.get("id") or "UNKNOWN")
            fingerprint = _fingerprint(["pip-audit", name, version, advisory_id])
            normalized.append(
                {
                    "fingerprint": fingerprint,
                    "scanner": "pip-audit",
                    "category": "dependency",
                    "rule_id": advisory_id,
                    "title": f"{name} {version} is reported by pip-audit as affected by {advisory_id}.",
                    "severity": "NOT_PROVIDED",
                    "confidence": "NOT_PROVIDED",
                    "location": {"path": manifest_path, "line": None},
                    "package": name,
                    "package_version": version,
                    "advisory_id": advisory_id,
                    "cwe_id": None,
                    "fix_versions": sorted({str(item) for item in vulnerability.get("fix_versions", [])}),
                    "advisory_url": f"https://osv.dev/vulnerability/{advisory_id}",
                    "evidence_reference": (
                        f"{raw_reference}#/dependencies/{dependency_index}/vulns/{vulnerability_index}"
                    ),
                }
            )
    return normalized


def deduplicate(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    unique: dict[str, dict[str, Any]] = {}
    for finding in findings:
        key = str(finding["fingerprint"])
        if key in unique:
            unique[key]["duplicate_occurrences"] += 1
            refs = unique[key]["evidence_references"]
            if finding["evidence_reference"] not in refs:
                refs.append(finding["evidence_reference"])
            continue
        copy = dict(finding)
        copy["duplicate_occurrences"] = 1
        copy["evidence_references"] = [finding["evidence_reference"]]
        unique[key] = copy
    return sorted(
        unique.values(),
        key=lambda item: (
            str(item["category"]),
            str(item["location"]["path"]),
            str(item["location"]["line"] or 0),
            str(item["rule_id"]),
        ),
    )


def triage(finding: dict[str, Any]) -> dict[str, Any]:
    """Add deterministic next-step guidance using only scanner evidence."""
    output = dict(finding)
    rule_id = str(finding.get("rule_id", ""))
    if finding["category"] == "dependency":
        fixes = finding.get("fix_versions", [])
        output.update(
            {
                "review_priority": "REVIEW_REQUIRED",
                "triage_rationale": (
                    "pip-audit reported an exact package/version advisory match. Its JSON output "
                    "did not provide severity, so severity is left unassigned."
                ),
                "recommended_next_step": (
                    "Review the linked advisory and test an upgrade to an available fixed version: "
                    + (", ".join(fixes) if fixes else "no fix version supplied by the scanner")
                    + "."
                ),
            }
        )
    else:
        severity = str(finding.get("severity", "UNKNOWN")).upper()
        priority = severity if severity in {"LOW", "MEDIUM", "HIGH", "CRITICAL"} else "REVIEW_REQUIRED"
        advice = {
            "B602": "Avoid shell=True for untrusted input; use a fixed executable and validated argument list.",
            "B105": "Move real credentials out of source and use a secrets manager; this repository fixture uses a fake value.",
            "B404": "Review subprocess use in context; this is a low-severity module-level scanner warning.",
        }.get(rule_id, "Review the cited source location and scanner rule documentation.")
        output.update(
            {
                "review_priority": priority,
                "triage_rationale": f"Bandit reported {severity} severity and {finding.get('confidence', 'UNKNOWN')} confidence.",
                "recommended_next_step": advice,
            }
        )
    output["triage_method"] = "deterministic_rules_from_scanner_metadata"
    output["human_review_required"] = True
    output["automated_change_applied"] = False
    return output
