"""Import a detector report into Neo4j.

Graph model:
  (:Case)-[:HAS_CLAIM]->(:Claim {p_false, reliability, status, conflict_degree})
  (:Witness {verdict, lie_probability})-[:MADE]->(:Claim)
  (:Claim)-[:CONFLICTS]->(:Conflict {rule, explanation, unsat_core})
  (:Location)-[:ROAD {meters}]-(:Location), (:Location)-[:PART_OF]->(:Location)

Usage: set NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, then
  python neo4j/import_report.py output/report.json [--include-user-cases]
"""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
USER_CASES_FILE = ROOT / "data" / "user_cases.json"


def load_report(report_path: Path, include_user_cases: bool) -> dict:
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if include_user_cases and USER_CASES_FILE.exists():
        from detector import analyze
        user_cases = json.loads(USER_CASES_FILE.read_text(encoding="utf-8")).get("cases", [])
        report["cases"].extend(analyze({"cases": user_cases})["cases"])
    return report


def statements(case: dict):
    """Yield (cypher, params) for one case. Kept separate so it can be checked without a database."""
    cid = case["case_id"]
    yield "MERGE (k:Case {id:$id}) SET k.title=$title", {"id": cid, "title": case["title"]}
    for place in case["places"]:
        yield "MERGE (:Location {key:$key, name:$name, case_id:$cid})", {"key": f"{cid}:{place}", "name": place, "cid": cid}
    for child, parent in case["part_of"]:
        yield ("MATCH (a:Location {key:$a}), (b:Location {key:$b}) MERGE (a)-[:PART_OF]->(b)",
               {"a": f"{cid}:{child}", "b": f"{cid}:{parent}"})
    for a, b, meters in case["roads"]:
        yield ("MATCH (a:Location {key:$a}), (b:Location {key:$b}) MERGE (a)-[r:ROAD]-(b) SET r.meters=$m",
               {"a": f"{cid}:{a}", "b": f"{cid}:{b}", "m": meters})
    for w in case["witnesses"]:
        yield ("MERGE (w:Witness {key:$key}) SET w.name=$name, w.case_id=$cid, w.relation=$rel, "
               "w.verdict=$verdict, w.reason=$reason, w.lie_probability=$p",
               {"key": f"{cid}:{w['name']}", "name": w["name"], "cid": cid, "rel": w["relation"],
                "verdict": w["verdict"], "reason": w["reason"], "p": w["lie_probability"]})
    for c in case["claims"]:
        yield ("MERGE (c:Claim {key:$key}) SET c.id=$id, c.case_id=$cid, c.type=$type, c.text=$text, "
               "c.reliability=$rel, c.p_false=$p, c.status=$status, c.conflict_degree=$deg "
               "WITH c MATCH (k:Case {id:$cid}), (w:Witness {key:$wkey}) "
               "MERGE (k)-[:HAS_CLAIM]->(c) MERGE (w)-[:MADE]->(c)",
               {"key": f"{cid}:{c['id']}", "id": c["id"], "cid": cid, "type": c["type"], "text": c["text"],
                "rel": c["reliability"], "p": c["p_false"], "status": c["status"], "deg": c["conflict_degree"],
                "wkey": f"{cid}:{c['witness']}"})
        if c.get("place"):
            yield ("MATCH (c:Claim {key:$key}), (l:Location {key:$lkey}) MERGE (c)-[:AT]->(l)",
                   {"key": f"{cid}:{c['id']}", "lkey": f"{cid}:{c['place']}"})
    for x in case["conflicts"]:
        yield ("MERGE (x:Conflict {id:$id}) SET x.rule=$rule, x.explanation=$expl, x.unsat_core=$core, "
               "x.self_contradiction=$self WITH x UNWIND $claims AS claim_id "
               "MATCH (c:Claim {key:$cid + ':' + claim_id}) MERGE (c)-[:CONFLICTS]->(x)",
               {"id": x["id"], "rule": x["rule"], "expl": x["explanation"], "core": x["unsat_core"],
                "self": x["self_contradiction"], "claims": x["claim_ids"], "cid": cid})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--include-user-cases", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="print the statements without a database")
    args = parser.parse_args()
    report = load_report(args.report, args.include_user_cases)
    todo = [s for case in report["cases"] for s in statements(case)]
    if args.dry_run:
        for query, params in todo:
            print(query, "|", json.dumps(params, ensure_ascii=False)[:120])
        print(f"{len(todo)} statements for {len(report['cases'])} case(s).")
        return
    from neo4j import GraphDatabase
    uri, user, password = (os.getenv(k) for k in ("NEO4J_URI", "NEO4J_USER", "NEO4J_PASSWORD"))
    if not all((uri, user, password)):
        raise SystemExit("Set NEO4J_URI, NEO4J_USER, and NEO4J_PASSWORD first.")
    with GraphDatabase.driver(uri, auth=(user, password)) as driver:
        driver.verify_connectivity()
        for query, params in todo:
            driver.execute_query(query, **params)
    print(f"Imported {len(report['cases'])} case(s) ({len(todo)} statements).")


if __name__ == "__main__":
    main()
