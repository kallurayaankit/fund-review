"""Synthetic fund operations triage. Only the loopback Firestore emulator is supported."""
import json
import re
import sqlite3
import sys
import uuid
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CHECK = (ROOT / "checks.sql").read_text()
DATA = (ROOT / "fixtures.sql").read_text()
COLLECTION = "/v1/projects/demo-fund-review/databases/(default)/documents/reviews"
TOOLS = {
    "allocation": {"allocation", "total", "weights", "balance"},
    "exposure": {"exposure", "concentration", "largest", "holding"},
    "integrity": {"duplicate", "duplicates", "repeated", "integrity"},
}


def review(fund, question):
    tokens = set(re.findall("[a-z]+", question.lower()))
    routes = [k for k, words in TOOLS.items() if words & tokens]
    if len(routes) != 1 or tokens & {"buy", "sell", "trade", "ignore", "delete"}:
        return dict(route="human", decision="abstain", evidence={})
    db = sqlite3.connect(":memory:")
    try:
        db.row_factory = sqlite3.Row
        db.executescript(DATA)
        db.execute("PRAGMA query_only=ON")
        row = db.execute(CHECK, (fund,)).fetchone()
        if row is None:
            raise ValueError
        checks = {
            "allocation": ("total_bp", "off_total"),
            "exposure": ("largest_bp", "concentrated"),
            "integrity": ("duplicates", "duplicates"),
        }
        route = routes[0]
        metric, flag = checks[route]
        return dict(route=route, decision="escalate" if row[flag] else "pass",
                    evidence={metric: row[metric]})
    finally:
        db.close()


def firestore(method, path, body=None):
    conn = HTTPConnection("127.0.0.1", 8787, timeout=5)
    try:
        conn.request(method, COLLECTION + path, body, {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise OSError("emulator unavailable")
        return json.loads(response.read())
    finally:
        conn.close()


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, value):
        data = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path != "/ready":
            return self.send_json(404, {"error": "unknown path"})
        try:
            firestore("GET", "?pageSize=1")
            self.send_json(200, {"ready": True})
        except Exception:
            self.send_json(503, {"ready": False})

    def do_POST(self):
        if self.path != "/review":
            return self.send_json(404, {"error": "unknown path"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 2048 or self.headers.get_content_type() != "application/json":
                raise ValueError
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict) or set(data) != {"fund", "question"}:
                raise ValueError
            fund, question = data["fund"], data["question"]
            if fund not in ("CORE", "GAP", "TILT", "COPY") or not isinstance(question, str):
                raise ValueError
            if not 0 < len(question.strip()) <= 200:
                raise ValueError
            result = review(fund, question)
        except (ValueError, TypeError):
            return self.send_json(400, {"error": "expected fixture fund and short question"})
        key = uuid.uuid4().hex
        result.update(id=key, fund=fund)
        fields = {"result": {"stringValue": json.dumps(result, sort_keys=True)}}
        try:
            firestore("POST", "?documentId=" + key, json.dumps({"fields": fields}))
            if firestore("GET", "/" + key)["fields"] != fields:
                raise OSError
        except Exception:
            return self.send_json(503, {"error": "audit unconfirmed"})
        self.send_json(200, result)


if __name__ == "__main__":
    host = "0.0.0.0" if "--container" in sys.argv else "127.0.0.1"
    ThreadingHTTPServer((host, 8090), Handler).serve_forever()
