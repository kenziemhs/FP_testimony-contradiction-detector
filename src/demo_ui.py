"""Local browser demo: python src/demo_ui.py, then open http://127.0.0.1:8765"""
from __future__ import annotations

import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import ontology
from detector import analyze

ROOT = Path(__file__).resolve().parents[1]
CASES_FILE = ROOT / "data" / "cases.json"
USER_CASES_FILE = ROOT / "data" / "user_cases.json"
HTML_FILE = Path(__file__).with_name("demo.html")
CASE_LOCK = threading.Lock()
MAX_REQUEST_BYTES = 1_000_000


def load_cases():
    baseline = json.loads(CASES_FILE.read_text(encoding="utf-8"))["cases"]
    if not USER_CASES_FILE.exists():
        return baseline
    return baseline + json.loads(USER_CASES_FILE.read_text(encoding="utf-8")).get("cases", [])


def save_user_case(case: dict) -> dict:
    if not isinstance(case, dict) or not isinstance(case.get("claims"), list) or not 2 <= len(case["claims"]) <= 30:
        raise ValueError("A case needs a title and 2 to 30 claims.")
    title = str(case.get("title", "")).strip()
    if not title:
        raise ValueError("Give the case a title.")
    ids = [str(c.get("id", "")).strip() for c in case["claims"]]
    if len(set(i.casefold() for i in ids)) != len(ids) or not all(ids):
        raise ValueError("Every claim needs a unique id.")
    with CASE_LOCK:
        existing = json.loads(USER_CASES_FILE.read_text(encoding="utf-8")).get("cases", []) if USER_CASES_FILE.exists() else []
        used = {c["case_id"] for c in load_cases()}
        base = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_") or "new_case"
        case_id, n = base, 2
        while case_id in used:
            case_id, n = f"{base}_{n}", n + 1
        new_case = {**case, "case_id": case_id, "title": title}
        analyze({"cases": [new_case]})  # rejects anything the ontology or rules cannot handle
        existing.append(new_case)
        USER_CASES_FILE.write_text(json.dumps({"cases": existing}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return new_case


class Handler(BaseHTTPRequestHandler):
    def send_json(self, value, status=200):
        data = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        route = urlparse(self.path).path
        if route == "/api/cases":
            return self.send_json({"cases": load_cases()})
        if route == "/api/schema":  # dropdown options come straight from the ontology
            s = ontology.schema()
            return self.send_json({k: sorted(s[k]) for k in ("attribute_properties", "source_types", "relations")})
        if route == "/":
            content = HTML_FILE.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            return self.wfile.write(content)
        self.send_error(404)

    def do_POST(self):
        route = urlparse(self.path).path
        if route not in {"/api/analyze", "/api/cases"}:
            return self.send_error(404)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size <= 0 or size > MAX_REQUEST_BYTES:
                raise ValueError("Request body is empty or too large.")
            payload = json.loads(self.rfile.read(size))
            if route == "/api/cases":
                return self.send_json({"case": save_user_case(payload)}, 201)
            if "case_id" not in payload:
                payload["case_id"] = "preview"
            return self.send_json(analyze({"cases": [payload]})["cases"][0])
        except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
            return self.send_json({"error": str(exc)}, 400)
        except RuntimeError as exc:  # Prolog missing or failed
            return self.send_json({"error": str(exc)}, 500)

    def log_message(self, fmt, *args):
        print("[demo] " + fmt % args)


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
    print("Testimony Lie Detector demo: http://127.0.0.1:8765")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopping demo server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
