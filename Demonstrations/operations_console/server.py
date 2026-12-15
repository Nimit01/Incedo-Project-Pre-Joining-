"""Serve the local project console: python server.py (loopback only)."""
from __future__ import annotations

import csv
import json
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import agent_loop as agent

ROOT = agent.ROOT
HERE = Path(__file__).resolve().parent
INDEX = HERE / "static" / "index.html"
ROLES = (("analyst", "operator"), ("reviewer", "approver"), ("maintainer", "admin"))
TOKENS = {secrets.token_urlsafe(18): {"user": user, "role": role} for user, role in ROLES}
MAX_BODY = 16_384


def read_json(path: Path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else default


def latest_findings():
    run = agent.latest_run()
    return read_json(run / "normalized_findings.json", [])


def network_payload():
    base = ROOT / "02_Network_Analytics"
    summary = read_json(base / "reports/processed/cisco_bgpclear_summary.json", {})
    analysis = read_json(base / "reports/processed/cisco_bgpclear_anomalies.json", {})
    marked = {(str(item.get("node_name")), str(item.get("timestamp_utc")))
              for item in analysis.get("candidates", []) if item.get("metric") == "total_bps"}
    devices: dict[str, list[dict]] = {}
    metrics = base / "data/processed/cisco_bgpclear_metrics.csv"
    if metrics.is_file():
        with metrics.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                name, stamp = row.get("node_name", "?"), row.get("timestamp_utc", "")
                devices.setdefault(name, []).append({
                    "t": int(float(row["timestamp_epoch"])), "utc": stamp,
                    "rate": float(row["total_bps"]),
                    "event": str(row.get("event_active", "")).lower() == "true",
                    "candidate": (name, stamp) in marked,
                })
    for points in devices.values():
        points.sort(key=lambda point: point["t"])
    return {"summary": summary, "analysis": analysis, "devices": devices}


def api_data(path: str):
    if path == "/api/overview":
        profile = read_json(ROOT / "01_Function_Profiler/reports/sample_runs/latest_profile_llvm.json", {})
        findings = latest_findings()
        net = network_payload()
        agent_state = agent.load() or {"state": "IDLE"}
        return {"functions": len(profile.get("functions", [])),
                "profiled_calls": sum(int(item.get("calls", 0)) for item in profile.get("functions", [])),
                "memory": profile.get("memory", {}), "findings": len(findings),
                "sast": sum(item.get("category") == "sast" for item in findings),
                "candidates": net["analysis"].get("candidate_node_seconds", 0),
                "devices": len(net["devices"]), "agent": agent_state.get("state", "IDLE"),
                "chain": agent.verify_chain()}
    if path == "/api/profiler":
        p = ROOT / "01_Function_Profiler/reports/sample_runs/latest_profile_llvm.json"
        if not p.is_file():
            p = ROOT / "01_Function_Profiler/reports/sample_runs/latest_profile.json"
        return {"report": read_json(p, {"functions": [], "memory": {}}),
                "kind": "LLVM-instrumented sample" if p.name.endswith("_llvm.json") else "Explicit API sample",
                "saved_at": p.stat().st_mtime if p.is_file() else None}
    if path == "/api/network":
        return network_payload()
    if path == "/api/findings":
        return latest_findings()
    if path == "/api/agent":
        return agent.load() or {"state": "IDLE", "steps": []}
    if path == "/api/audit":
        return {"entries": list(reversed(agent.entries()[-100:])), "verify": agent.verify_chain()}
    return None


class Handler(BaseHTTPRequestHandler):
    server_version = "ProjectConsole/1.0"

    def log_message(self, *_args):
        return

    def send_json(self, status: int, value) -> None:
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def send_page(self) -> None:
        body = INDEX.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def actor(self):
        return TOKENS.get(self.headers.get("X-Token", ""))

    def do_GET(self):
        path = urlsplit(self.path).path
        if path in ("/", "/index.html"):
            return self.send_page()
        who = self.actor()
        if not who:
            return self.send_json(401, {"error": "Sign in with a local demo token."})
        if path == "/api/whoami":
            return self.send_json(200, who)
        try:
            data = api_data(path)
            self.send_json(404 if data is None else 200, data if data is not None else {"error": "Not found"})
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
            self.send_json(500, {"error": str(exc)})

    def do_POST(self):
        path = urlsplit(self.path).path
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 0 or length > MAX_BODY:
                return self.send_json(413, {"error": "Request body is too large."})
            body = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return self.send_json(400, {"error": "Invalid request body."})
        if path == "/api/login":
            who = TOKENS.get(str(body.get("token", "")))
            return self.send_json(200, who) if who else self.send_json(401, {"error": "Invalid local demo token."})
        who = self.actor()
        if not who:
            return self.send_json(401, {"error": "Sign in with a local demo token."})
        required = {"/api/agent/start": {"operator", "admin"},
                    "/api/agent/approve": {"approver"},
                    "/api/agent/execute": {"admin"},
                    "/api/agent/reset": {"admin"}}
        if path not in required:
            return self.send_json(404, {"error": "Not found"})
        if who["role"] not in required[path]:
            agent.audit(who["user"], who["role"], "policy.denied", path, "denied")
            return self.send_json(403, {"error": "This demo role is not allowed to perform that action."})
        try:
            run = agent.load()
            if path.endswith("/start"):
                result = agent.start(who["user"])
            elif path.endswith("/approve"):
                if not run:
                    raise ValueError("Start an agent run before approving an action.")
                result = agent.approve(who["user"], run)
            elif path.endswith("/execute"):
                if not run:
                    raise ValueError("Start an agent run before executing an action.")
                result = agent.execute(who["user"], run)
            else:
                result = agent.reset(who["user"])
            self.send_json(200, result)
        except (OSError, ValueError, PermissionError, RuntimeError) as exc:
            self.send_json(400, {"error": str(exc)})


if __name__ == "__main__":
    print("Project Operations Console (local demo roles; not production authentication)")
    for token, identity in TOKENS.items():
        print(f"{identity['user']} ({identity['role']}): {token}")
    print("Open http://127.0.0.1:8765 — demo patch actions stay inside console/state/sandbox")
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
