"""Import a detector JSON report into Neo4j and calculate conflict degree."""
import argparse
import json
import os
from pathlib import Path

from neo4j import GraphDatabase

ROOT = Path(__file__).resolve().parents[1]
USER_CASES_FILE = ROOT / "data" / "user_cases.json"

import sys
sys.path.insert(0, str(ROOT / "src"))
from detector import analyze


def load_report(report_path: Path, include_user_cases: bool = False) -> dict:
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if not include_user_cases or not USER_CASES_FILE.exists():
        return report

    user_cases = json.loads(USER_CASES_FILE.read_text(encoding="utf-8")).get("cases", [])
    if not user_cases:
        return report
    existing_ids = {case["case_id"] for case in report["cases"]}
    duplicates = existing_ids.intersection(case["case_id"] for case in user_cases)
    if duplicates:
        raise ValueError("User case IDs already exist in the report: " + ", ".join(sorted(duplicates)))
    report["cases"].extend(analyze({"cases": user_cases})["cases"])
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="Detector report JSON, for example output/report.json")
    parser.add_argument("--include-user-cases", action="store_true",
                        help="also analyze and import cases saved by the local demo")
    args = parser.parse_args()
    uri, user, password = (os.getenv(key) for key in ("NEO4J_URI", "NEO4J_USER", "NEO4J_PASSWORD"))
    if not all((uri, user, password)):
        raise SystemExit("Set NEO4J_URI, NEO4J_USER, and NEO4J_PASSWORD first.")
    try:
        report = load_report(args.report, args.include_user_cases)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Could not prepare import report: {exc}") from exc
    with GraphDatabase.driver(uri, auth=(user, password)) as driver:
        driver.verify_connectivity()
        for case in report["cases"]:
            driver.execute_query(
                "MERGE (k:Case {id:$case_id}) SET k.title=$title",
                case_id=case["case_id"], title=case["title"],
            )
            for claim in case["claims"]:
                driver.execute_query(
                    "MERGE (c:Claim {key:$claim_key}) SET c.id=$id, c.case_id=$case_id, "
                    "c.witness=$witness, c.person=$person, "
                    "c.place=$place, c.time=$time, c.event=$event "
                    "WITH c MATCH (k:Case {id:$case_id}) MERGE (k)-[:HAS_CLAIM]->(c)",
                    claim_key=f"{case['case_id']}:{claim['id']}",
                    id=claim["id"], case_id=case["case_id"],
                    witness=claim["witness"], person=claim["person"],
                    place=claim["place"], time=claim["time"], event=claim["event"],
                )
            for conflict in case["conflicts"]:
                driver.execute_query(
                    "MERGE (x:Conflict {id:$id}) SET x.rule=$rule, x.explanation=$explanation, "
                    "x.unsat_core=$core WITH x UNWIND $claim_ids AS claim_id "
                    "MATCH (c:Claim {key:$case_id + ':' + claim_id}) "
                    "MERGE (c)-[:CONFLICTS]->(x)",
                    id=conflict["id"], rule=conflict["rule"],
                    explanation=conflict["explanation"], core=conflict["unsat_core"],
                    claim_ids=conflict["claim_ids"], case_id=case["case_id"],
                )
        driver.execute_query("""MATCH (c:Claim) OPTIONAL MATCH (c)-[r:CONFLICTS]->(:Conflict)
            WITH c, count(r) AS degree SET c.conflict_degree=degree""")
    print(f"Imported {len(report['cases'])} case(s), claims, and conflicts; updated claim conflict_degree.")


if __name__ == "__main__":
    main()
