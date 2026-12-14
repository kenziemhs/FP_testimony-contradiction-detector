"""Small local browser UI for the structured testimony contradiction demo."""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from detector import analyze

ROOT = Path(__file__).resolve().parents[1]
CASES_FILE = ROOT / "data" / "cases.json"
HTML_FILE = Path(__file__).with_name("demo.html")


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
            cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))["cases"]
            return self.send_json({"cases": cases})
        if route == "/":
            content = HTML_FILE.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            return self.wfile.write(content)
        self.send_error(404)

    def do_POST(self):
        if urlparse(self.path).path != "/api/analyze":
            return self.send_error(404)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            case = json.loads(self.rfile.read(size))
            report = analyze({"cases": [case]})["cases"][0]
            return self.send_json(report)
        except Exception as exc:
            return self.send_json({"error": str(exc)}, 400)

    def log_message(self, fmt, *args):
        print("[demo] " + fmt % args)


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
    print("Testimony Contradiction Detector demo: http://127.0.0.1:8765")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopping demo server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
