"""Testimony Contradiction Detector + Lie Detector.

Pipeline for every case:
  1. Ontology (rdflib + SPARQL): validate the case against testimony.owl and
     read which attribute properties are functional.
  2. Prolog (SWI-Prolog): place hierarchy, shortest road distance -> minimum
     travel time, and a reliability weight for every claim.
  3. Z3: pairwise consistency checks with unsat cores (the explanation), then
     weighted MaxSAT to find the most believable consistent story and the
     probability that each claim is false.
  4. Prolog again: verdict per witness (lying / mistaken / uncertain / consistent).
  5. Ontology: export the analysed case as RDF (output/rdf/<case>.ttl).
"""
from __future__ import annotations

import argparse
import json
import math
from itertools import combinations
from pathlib import Path

from z3 import And, Bool, BoolVal, If, Implies, Int, Not, Optimize, Or, Solver, sat, is_true

import ontology
import prolog_bridge

ROOT = Path(__file__).resolve().parents[1]
RDF_DIR = ROOT / "output" / "rdf"
DAY_END = 24 * 60 - 1

RULES = {
    "R1": "rule_R1_one_location_at_a_time",
    "R2": "rule_R2_travel_time_from_distance",
    "R3": "rule_R3_functional_attribute",
    "R4": "rule_R4_absence_vs_sighting",
    "R5": "rule_R5_clear_view_needs_light",
    "R6": "rule_R6_opposite_conditions",
}


# ---------------------------------------------------------------- input
def parse_time(value):
    """None (no time given), 1200, "20:00", "19:50-20:10" or [lo, hi] -> [lo, hi] or None."""
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise ValueError("Time cannot be true/false.")
    if isinstance(value, int):
        lo = hi = value
    elif isinstance(value, list) and len(value) == 2:
        lo, hi = (parse_time(v)[0] for v in value)
    elif isinstance(value, str):
        parts = [p.strip() for p in value.split("-")]
        if len(parts) not in (1, 2):
            raise ValueError(f"Time '{value}' must look like 20:00 or 19:50-20:10.")
        mins = []
        for p in parts:
            hh, _, mm = p.partition(":")
            if not (hh.isdigit() and mm.isdigit()):
                raise ValueError(f"Time '{value}' must look like 20:00 or 19:50-20:10.")
            mins.append(int(hh) * 60 + int(mm))
        lo, hi = mins[0], mins[-1]
    else:
        raise ValueError(f"Unsupported time value: {value!r}")
    if not (0 <= lo <= hi <= DAY_END):
        raise ValueError(f"Time range {value!r} must be within one day and start before it ends.")
    return [lo, hi]


def fmt_time(rng) -> str:
    if rng is None:
        return "(no time given)"
    f = lambda m: f"{m // 60:02d}:{m % 60:02d}"
    return f"at {f(rng[0])}" if rng[0] == rng[1] else f"between {f(rng[0])} and {f(rng[1])}"


def normalize_case(case: dict) -> dict:
    claims = []
    for raw in case["claims"]:
        c = {
            "id": str(raw["id"]),
            "witness": raw["witness"],
            "type": raw.get("type", "seen_at"),
            "subject": raw.get("subject", raw.get("person")),
            "place": raw.get("place"),
            "time_range": parse_time(raw.get("time")),
            "view": raw.get("view"),
            "property": raw.get("property"),
            "value": raw.get("value"),
            "condition": raw.get("condition"),
            "source": raw.get("source", "eyewitness"),
            "observation_distance_m": raw.get("observation_distance_m"),
            "confidence": raw.get("confidence", "sure"),
            "text": raw.get("text", raw.get("event", "")),
        }
        claims.append(c)
    places_cfg = case.get("places", {})
    part_of = [(p, cfg["part_of"]) for p, cfg in places_cfg.items() if cfg.get("part_of")]
    roads = [tuple(r) for r in case.get("roads", [])]
    # Old format: fixed minutes -> a walking road (80 m per minute) of the same length.
    for key, minutes in case.get("travel_minutes", {}).items():
        a, b = key.split("|")
        roads.append((a, b, int(minutes) * 80))
    places = {c["place"] for c in claims if c["place"]} | set(places_cfg) | {p for pair in part_of for p in pair}
    places |= {r[0] for r in roads} | {r[1] for r in roads}
    witnesses = {name: dict(profile) for name, profile in case.get("witnesses", {}).items()}
    for c in claims:
        witnesses.setdefault(c["witness"], {"relation": "none"})
    modes = {name: cfg.get("mode", "walk") for name, cfg in case.get("subjects", {}).items()}
    return {
        "case_id": case["case_id"], "title": case.get("title", case["case_id"]),
        "claims": claims, "places": sorted(places), "part_of": part_of, "roads": roads,
        "witnesses": witnesses, "modes": modes,
    }


# ---------------------------------------------------------------- rules
class Knowledge:
    def __init__(self, case: dict, derived: dict):
        self.case = case
        self.within_pairs = derived["within"]
        self.travel = derived["travel"]
        self.reliability = derived["reliability"]

    def within(self, a, b) -> bool:
        return a == b or (a, b) in self.within_pairs

    def same_area(self, a, b) -> bool:
        return self.within(a, b) or self.within(b, a)

    def travel_info(self, subject, a, b):
        x, y = sorted((a, b))
        return self.travel.get((subject, x, y))


def outside(t, rng):
    """Z3: time t is outside the interval rng (rng None = whole day, so always False)."""
    if rng is None:
        return BoolVal(False)
    return Or(t < rng[0], t > rng[1])


def overlaps(r1, r2) -> bool:
    a = r1 or [0, DAY_END]
    b = r2 or [0, DAY_END]
    return a[0] <= b[1] and b[0] <= a[1]


def pair_rules(x: dict, y: dict, kb: Knowledge, v: dict):
    """Return [(code, z3 constraint, explanation)] for the pair x, y."""
    bx, by, tx, ty = v["b"][x["id"]], v["b"][y["id"]], v["t"][x["id"]], v["t"][y["id"]]
    both = And(bx, by)
    out = []
    types = {x["type"], y["type"]}

    if types == {"seen_at"} and x["subject"] == y["subject"] and not kb.same_area(x["place"], y["place"]):
        info = kb.travel_info(x["subject"], x["place"], y["place"])
        if info:
            need = info["minutes"]
            out.append(("R2", Implies(both, If(tx >= ty, tx - ty, ty - tx) >= need),
                        f"{x['place']} to {y['place']} is {info['meters']} m, so {x['subject']} needs at least "
                        f"{need} min ({kb.case['modes'].get(x['subject'], 'walk')}). {x['witness']} says {fmt_time(x['time_range'])}, "
                        f"{y['witness']} says {fmt_time(y['time_range'])}: not enough time."))
        else:
            out.append(("R1", Implies(both, tx != ty),
                        f"{x['subject']} cannot be at {x['place']} and {y['place']} at the same moment "
                        f"({x['witness']} {fmt_time(x['time_range'])}, {y['witness']} {fmt_time(y['time_range'])})."))

    if types == {"seen_at", "absent"} and x["subject"] == y["subject"]:
        seen, absent = (x, y) if x["type"] == "seen_at" else (y, x)
        if kb.within(seen["place"], absent["place"]):
            out.append(("R4", Implies(both, outside(v["t"][seen["id"]], absent["time_range"])),
                        f"{absent['witness']} says {seen['subject']} was NOT at {absent['place']} "
                        f"{fmt_time(absent['time_range']) if absent['time_range'] else 'all day'}, but {seen['witness']} "
                        f"saw {seen['subject']} at {seen['place']} {fmt_time(seen['time_range'])}."))

    if (types == {"attribute"} and x["subject"] == y["subject"] and x["property"] == y["property"]
            and ontology.is_functional(x["property"])
            and str(x["value"]).casefold() != str(y["value"]).casefold()):
        out.append(("R3", Implies(both, BoolVal(False)),
                    f"{x['subject']}'s {x['property']} cannot be both '{x['value']}' ({x['witness']}) and "
                    f"'{y['value']}' ({y['witness']}): the ontology defines {x['property']} as a functional property."))

    if types == {"seen_at", "condition"}:
        seen, cond = (x, y) if x["type"] == "seen_at" else (y, x)
        if seen.get("view") == "clear" and cond["condition"] == "dark" and kb.within(seen["place"], cond["place"]):
            out.append(("R5", Implies(both, outside(v["t"][seen["id"]], cond["time_range"])),
                        f"{seen['witness']} claims a clear view of {seen['subject']} at {seen['place']} "
                        f"{fmt_time(seen['time_range'])}, but {cond['witness']} says {cond['place']} was dark "
                        f"{fmt_time(cond['time_range']) if cond['time_range'] else 'all night'}."))

    if (types == {"condition"} and {x["condition"], y["condition"]} == {"dark", "lit"}
            and kb.same_area(x["place"], y["place"]) and overlaps(x["time_range"], y["time_range"])):
        out.append(("R6", Implies(both, BoolVal(False)),
                    f"{x['witness']} says {x['place']} was {x['condition']} and {y['witness']} says {y['place']} "
                    f"was {y['condition']} at overlapping times."))
    return out


def make_vars(claims):
    v = {"b": {}, "t": {}, "stmt": {}}
    for c in claims:
        b, t = Bool(f"claim_{c['id']}"), Int(f"time_{c['id']}")
        rng = c["time_range"] or [0, DAY_END]
        v["b"][c["id"]], v["t"][c["id"]] = b, t
        v["stmt"][c["id"]] = Implies(b, And(t >= rng[0], t <= rng[1]))
    return v


# ---------------------------------------------------------------- reasoning
def find_conflicts(claims, kb, v):
    conflicts = []
    for x, y in combinations(claims, 2):
        for code, expr, text in pair_rules(x, y, kb, v):
            s = Solver()
            s.assert_and_track(v["stmt"][x["id"]], f"statement_{x['id']}")
            s.assert_and_track(v["stmt"][y["id"]], f"statement_{y['id']}")
            s.assert_and_track(expr, RULES[code])
            if s.check(v["b"][x["id"]], v["b"][y["id"]]) != sat:
                conflicts.append({
                    "id": f"{kb.case['case_id']}:{x['id']}:{y['id']}:{code}",
                    "claim_ids": [x["id"], y["id"]],
                    "rule_code": code, "rule": RULES[code],
                    "unsat_core": sorted(str(i) for i in s.unsat_core()),
                    "explanation": text,
                    "self_contradiction": x["witness"] == y["witness"],
                })
    return conflicts


def weight(r: float) -> int:
    """Reliability r (probability true) -> log-odds weight, scaled to an integer for Z3."""
    return round(1000 * math.log(r / (1 - r)))


def best_story(claims, kb, v, all_rules, force=None):
    """Weighted MaxSAT: keep the most believable consistent set of claims."""
    opt = Optimize()
    for c in claims:
        opt.add(v["stmt"][c["id"]])
        opt.add_soft(v["b"][c["id"]], weight(kb.reliability[c["id"]]))
    for expr in all_rules:
        opt.add(expr)
    if force:
        cid, value = force
        opt.add(v["b"][cid] == value)
    assert opt.check() == sat
    m = opt.model()
    kept = {c["id"]: is_true(m.eval(v["b"][c["id"]], model_completion=True)) for c in claims}
    cost = sum(weight(kb.reliability[c["id"]]) for c in claims if not kept[c["id"]])
    return kept, cost


def analyze_case(raw_case: dict) -> dict:
    case = normalize_case(raw_case)
    ontology.validate_case(case)
    claims = case["claims"]

    travel_queries = sorted({(x["subject"], *sorted((x["place"], y["place"])))
                             for x, y in combinations(claims, 2)
                             if x["type"] == y["type"] == "seen_at" and x["subject"] == y["subject"]
                             and x["place"] != y["place"]})
    kb = Knowledge(case, prolog_bridge.derive(case, travel_queries))
    v = make_vars(claims)

    conflicts = find_conflicts(claims, kb, v)
    all_rules = [expr for x, y in combinations(claims, 2) for _, expr, _ in pair_rules(x, y, kb, v)]

    kept, _ = best_story(claims, kb, v, all_rules)
    p_false = {}
    for c in claims:
        _, cost_keep = best_story(claims, kb, v, all_rules, force=(c["id"], True))
        _, cost_drop = best_story(claims, kb, v, all_rules, force=(c["id"], False))
        p_false[c["id"]] = 1 / (1 + math.exp(-(cost_keep - cost_drop) / 1000))

    verdicts = prolog_bridge.verdicts(case, p_false, conflicts)

    degree = {c["id"]: 0 for c in claims}
    for conflict in conflicts:
        for cid in conflict["claim_ids"]:
            degree[cid] += 1

    out_claims = []
    for c in claims:
        p = p_false[c["id"]]
        status = "likely_false" if p >= 0.55 else "uncertain" if p >= 0.45 else "likely_true"
        out_claims.append({**c, "reliability": kb.reliability[c["id"]], "p_false": p, "status": status,
                           "kept_in_best_story": kept[c["id"]], "conflict_degree": degree[c["id"]]})

    witnesses = []
    for name, profile in case["witnesses"].items():
        own = [c for c in out_claims if c["witness"] == name]
        witnesses.append({
            "name": name, "relation": profile.get("relation", "none"),
            "verdict": verdicts[name]["verdict"], "reason": verdicts[name]["reason"],
            # Only claims caught in a contradiction count; an uncontested claim gives no evidence of lying.
            "lie_probability": max((c["p_false"] for c in own if c["conflict_degree"] > 0), default=0.0),
            "claims": [c["id"] for c in own],
        })
    witnesses.sort(key=lambda w: -w["lie_probability"])

    report = {
        "case_id": case["case_id"], "title": case["title"],
        "claims": out_claims, "conflicts": conflicts, "witnesses": witnesses,
        "most_likely_false": [c["id"] for c in sorted(out_claims, key=lambda c: -c["p_false"]) if c["status"] == "likely_false"],
        "review_priority_by_conflict_degree": sorted(
            ({"claim_id": cid, "conflict_degree": d} for cid, d in degree.items()),
            key=lambda r: (-r["conflict_degree"], r["claim_id"])),
        "places": case["places"], "part_of": case["part_of"], "roads": case["roads"],
        "travel_used": [{"subject": s, "from": a, "to": b, **(info or {"meters": None, "minutes": None})}
                        for (s, a, b), info in sorted(kb.travel.items())],
        "pipeline": {
            "ontology": f"{ontology.OWL_FILE.name}: {ontology.schema()['classes']} classes, "
                        f"{ontology.schema()['triples']} triples (rdflib + SPARQL)",
            "prolog": prolog_bridge.swipl_version(),
            "solver": "Z3 (unsat cores + weighted MaxSAT)",
        },
    }
    report["rdf_export"] = str(ontology.export_case(report, RDF_DIR).relative_to(ROOT))
    return report


def analyze(data: dict) -> dict:
    return {"cases": [analyze_case(case) for case in data["cases"]]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = analyze(json.loads(args.input.read_text(encoding="utf-8")))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    for case in report["cases"]:
        print(f"\n== {case['title']}: {len(case['conflicts'])} conflict(s)")
        for w in case["witnesses"]:
            print(f"   {w['name']:<8} {w['verdict'].upper():<10} lie probability {w['lie_probability']:.0%}  ({w['reason']})")
    print(f"\nWrote {args.output}")


if __name__ == "__main__":
    main()
