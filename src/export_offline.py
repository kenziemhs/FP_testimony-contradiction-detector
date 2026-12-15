"""Build demo_offline.html: the demo page with every case's results built in.

It opens by double-click in any browser, with no Python, Prolog or server.
The results are computed here by the real pipeline (ontology + Prolog + Z3),
so re-run this script after changing cases or rules:
    python src/export_offline.py
"""
import json
from pathlib import Path

from detector import analyze

ROOT = Path(__file__).resolve().parents[1]
cases = json.loads((ROOT / "data" / "cases.json").read_text(encoding="utf-8"))["cases"]
user_file = ROOT / "data" / "user_cases.json"
if user_file.exists():
    cases += json.loads(user_file.read_text(encoding="utf-8")).get("cases", [])
reports = {r["case_id"]: r for r in analyze({"cases": cases})["cases"]}
data = json.dumps({"cases": cases, "reports": reports}, ensure_ascii=False).replace("</", "<\\/")
html = (ROOT / "src" / "demo.html").read_text(encoding="utf-8")
html = html.replace("<script>", f"<script>window.OFFLINE_DATA = {data};</script>\n<script>", 1)
out = ROOT / "demo_offline.html"
out.write_text(html, encoding="utf-8")
print(f"Wrote {out.name} with {len(reports)} case(s). Open it in any browser.")
