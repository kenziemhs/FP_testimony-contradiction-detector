"""Small local browser UI for the structured testimony contradiction demo."""
from __future__ import annotations

import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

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
    custom = json.loads(USER_CASES_FILE.read_text(encoding="utf-8")).get("cases", [])
    return baseline + custom


def case_slug(title: str) -> str:
    import unicodedata

    ascii_title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "_", ascii_title.lower()).strip("_")
    return slug or "new_case"


def create_user_case(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("Request must be a JSON object.")
    title = payload.get("title")
    if not isinstance(title, str) or not title.strip() or len(title.strip()) > 120:
        raise ValueError("Enter a case title between 1 and 120 characters.")

    claims = payload.get("claims")
    if not isinstance(claims, list) or not 2 <= len(claims) <= 30:
        raise ValueError("A case must contain between 2 and 30 statements.")
    normalized_claims = []
    seen_claim_ids = set()
    string_limits = {"witness": 100, "person": 100, "place": 100, "event": 500}
    for index, claim in enumerate(claims, start=1):
        if not isinstance(claim, dict):
            raise ValueError(f"Statement {index} must be an object.")
        claim_id = claim.get("id")
        if not isinstance(claim_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", claim_id.strip()):
            raise ValueError(f"Statement {index}: ID must use 1–32 letters, numbers, _ or -.")
        claim_id = claim_id.strip()
        if claim_id.casefold() in seen_claim_ids:
            raise ValueError(f"Statement ID {claim_id} is repeated in this case.")
        seen_claim_ids.add(claim_id.casefold())

        values = {}
        for field, limit in string_limits.items():
            value = claim.get(field)
            if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
                raise ValueError(f"Statement {claim_id}: enter {field} (up to {limit} characters).")
            values[field] = value.strip()
        time_value = claim.get("time")
        if isinstance(time_value, bool) or not isinstance(time_value, int) or not 0 <= time_value < 1440:
            raise ValueError(f"Statement {claim_id}: time must be a minute from 00:00 to 23:59.")
        normalized_claims.append({"id": claim_id, **values, "time": time_value})

    place_names = {claim["place"].casefold(): claim["place"] for claim in normalized_claims}
    routes = payload.get("routes", [])
    if not isinstance(routes, list) or len(routes) > 30:
        raise ValueError("Travel rules must be a list of at most 30 routes.")
    travel_minutes = {}
    seen_routes = set()
    for route in routes:
        if not isinstance(route, dict):
            raise ValueError("Each travel rule must be an object.")
        first = route.get("place_a")
        second = route.get("place_b")
        minutes = route.get("minutes")
        if not isinstance(first, str) or not first.strip() or not isinstance(second, str) or not second.strip():
            raise ValueError("Each travel rule needs two place names.")
        first, second = first.strip(), second.strip()
        if first.casefold() == second.casefold():
            raise ValueError("A travel rule must connect two different places.")
        if first.casefold() not in place_names or second.casefold() not in place_names:
            raise ValueError("Travel rule places must appear in the case statements.")
        if isinstance(minutes, bool) or not isinstance(minutes, int) or not 1 <= minutes <= 1440:
            raise ValueError("Minimum travel time must be from 1 to 1440 minutes.")
        route_key = tuple(sorted((first.casefold(), second.casefold())))
        if route_key in seen_routes:
            raise ValueError(f"Travel rule for {first} and {second} is repeated.")
        seen_routes.add(route_key)
        first, second = place_names[first.casefold()], place_names[second.casefold()]
        travel_minutes[f"{first}|{second}"] = minutes

    clean_title = title.strip()
    with CASE_LOCK:
        baseline = json.loads(CASES_FILE.read_text(encoding="utf-8"))["cases"]
        existing = json.loads(USER_CASES_FILE.read_text(encoding="utf-8")).get("cases", []) if USER_CASES_FILE.exists() else []
        used_ids = {case["case_id"] for case in baseline + existing}
        base_slug = case_slug(clean_title)
        case_id = base_slug
        suffix = 2
        while case_id in used_ids:
            case_id = f"{base_slug}_{suffix}"
            suffix += 1

        new_case = {
            "case_id": case_id,
            "title": clean_title,
            "travel_minutes": travel_minutes,
            "claims": normalized_claims,
        }
        existing.append(new_case)
        USER_CASES_FILE.parent.mkdir(parents=True, exist_ok=True)
        temp_file = USER_CASES_FILE.with_suffix(".json.tmp")
        temp_file.write_text(json.dumps({"cases": existing}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        temp_file.replace(USER_CASES_FILE)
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
            with CASE_LOCK:
                cases = load_cases()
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
        route = urlparse(self.path).path
        if route not in {"/api/analyze", "/api/cases"}:
            return self.send_error(404)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size <= 0 or size > MAX_REQUEST_BYTES:
                raise ValueError("Request body is empty or too large.")
            payload = json.loads(self.rfile.read(size))
            if route == "/api/cases":
                new_case = create_user_case(payload)
                return self.send_json({"case": new_case}, 201)
            report = analyze({"cases": [payload]})["cases"][0]
            return self.send_json(report)
        except (ValueError, TypeError) as exc:
            return self.send_json({"error": str(exc)}, 400)
        except OSError as exc:
            return self.send_json({"error": f"Could not save the case: {exc}"}, 500)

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
