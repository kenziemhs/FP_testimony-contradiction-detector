"""Pairwise testimony consistency checker using Z3 unsat cores."""
from __future__ import annotations

import argparse
import json
from itertools import combinations
from pathlib import Path

from z3 import And, Bool, If, Implies, Int, Or, Solver, sat


def route_minutes(routes: dict[str, int], place_a: str, place_b: str) -> int | None:
    return routes.get(f"{place_a}|{place_b}", routes.get(f"{place_b}|{place_a}"))


def check_pair(case_id: str, first: dict, second: dict, routes: dict) -> dict | None:
    if first["person"] != second["person"]:
        return None

    solver = Solver()
    claim_a, claim_b = Bool(f"claim_{first['id']}"), Bool(f"claim_{second['id']}")
    place_a, place_b = Int(f"place_{first['id']}"), Int(f"place_{second['id']}")
    time_a, time_b = Int(f"time_{first['id']}"), Int(f"time_{second['id']}")
    place_ids = {name: index for index, name in enumerate(sorted({first['place'], second['place']}))}

    solver.assert_and_track(
        Implies(claim_a, And(place_a == place_ids[first["place"]], time_a == first["time"])),
        f"statement_{first['id']}",
    )
    solver.assert_and_track(
        Implies(claim_b, And(place_b == place_ids[second["place"]], time_b == second["time"])),
        f"statement_{second['id']}",
    )

    # R1: two different places cannot be occupied by the same person at once.
    solver.assert_and_track(
        Implies(And(claim_a, claim_b), Or(place_a == place_b, time_a != time_b)),
        "rule_R1_one_location_at_a_time",
    )

    required = route_minutes(routes, first["place"], second["place"])
    if first["place"] != second["place"] and required is not None:
        elapsed = If(time_a >= time_b, time_a - time_b, time_b - time_a)
        solver.assert_and_track(
            Implies(And(claim_a, claim_b), elapsed >= required),
            "rule_R2_minimum_travel_time",
        )

    # Claims are assumptions, allowing the core to name the exact statements.
    if solver.check(claim_a, claim_b) == sat:
        return None
    core = sorted(str(item) for item in solver.unsat_core())
    applicable_rule = next((item for item in core if item.startswith("rule_")), "domain_rule")
    return {
        "id": f"{case_id}:{first['id']}:{second['id']}",
        "case_id": case_id,
        "claim_ids": [first["id"], second["id"]],
        "rule": applicable_rule,
        "unsat_core": core,
        "explanation": explanation(first, second, applicable_rule, required),
    }


def explanation(first: dict, second: dict, rule: str, required: int | None) -> str:
    if rule.endswith("R1_one_location_at_a_time"):
        return (f"{first['person']} is reported at {first['place']} and {second['place']} "
                f"at the same time ({first['time']} minutes after midnight).")
    elapsed = abs(first["time"] - second["time"])
    return (f"Only {elapsed} minutes separate the observations at {first['place']} and "
            f"{second['place']}; the configured minimum travel time is {required} minutes.")


def analyze(data: dict) -> dict:
    report = {"cases": []}
    for case in data["cases"]:
        conflicts = []
        for first, second in combinations(case["claims"], 2):
            conflict = check_pair(case["case_id"], first, second, case.get("travel_minutes", {}))
            if conflict:
                conflicts.append(conflict)
        degree = {claim["id"]: 0 for claim in case["claims"]}
        for conflict in conflicts:
            for claim_id in conflict["claim_ids"]:
                degree[claim_id] += 1
        ranked = sorted(
            ({"claim_id": claim_id, "conflict_degree": count} for claim_id, count in degree.items()),
            key=lambda row: (-row["conflict_degree"], row["claim_id"]),
        )
        report["cases"].append({
            "case_id": case["case_id"], "title": case["title"],
            "claims": case["claims"], "conflicts": conflicts,
            "review_priority_by_conflict_degree": ranked,
        })
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = analyze(json.loads(args.input.read_text(encoding="utf-8")))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    total = sum(len(case["conflicts"]) for case in report["cases"])
    print(f"Wrote {total} conflict(s) across {len(report['cases'])} case(s) to {args.output}")


if __name__ == "__main__":
    main()
