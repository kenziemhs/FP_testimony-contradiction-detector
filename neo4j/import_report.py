"""Import a detector JSON report into Neo4j and calculate conflict degree."""
import json
import os
import sys
from pathlib import Path

from neo4j import GraphDatabase


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python neo4j/import_report.py output/report.json")
    uri, user, password = (os.getenv(key) for key in ("NEO4J_URI", "NEO4J_USER", "NEO4J_PASSWORD"))
    if not all((uri, user, password)):
        raise SystemExit("Set NEO4J_URI, NEO4J_USER, and NEO4J_PASSWORD first.")
    report = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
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
    print("Imported cases, claims, and conflicts; updated claim conflict_degree.")


if __name__ == "__main__":
    main()
