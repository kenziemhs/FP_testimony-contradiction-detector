"""Evaluate the detector against the hand-labelled cases in data/cases.json.

Three things are measured:
  1. Conflict detection: precision / recall / F1 of the detected claim pairs.
  2. False-claim identification: are the claims marked likely_false the planted false ones?
  3. Witness verdicts: does each witness get the expected verdict (lying / mistaken / consistent)?
"""
from __future__ import annotations

import json
from pathlib import Path

from detector import analyze

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "cases.json"
OUT_JSON = ROOT / "output" / "evaluation.json"
OUT_MD = ROOT / "output" / "evaluation.md"


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 1.0
    r = tp / (tp + fn) if tp + fn else 1.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def evaluate(data):
    report = analyze(data)
    by_id = {c["case_id"]: c for c in report["cases"]}
    rows = []
    tot = {"c_tp": 0, "c_fp": 0, "c_fn": 0, "f_tp": 0, "f_fp": 0, "f_fn": 0, "v_ok": 0, "v_n": 0}
    for case in data["cases"]:
        out = by_id[case["case_id"]]
        exp_pairs = {frozenset(p) for p in case.get("expected_conflict_pairs", [])}
        got_pairs = {frozenset(c["claim_ids"]) for c in out["conflicts"]}
        exp_false = set(case.get("expected_false_claims", []))
        got_false = {c["id"] for c in out["claims"] if c["status"] == "likely_false"}
        exp_v = case.get("expected_verdicts", {})
        got_v = {w["name"]: w["verdict"] for w in out["witnesses"]}
        v_ok = sum(got_v.get(w) == v for w, v in exp_v.items())
        row = {
            "case_id": case["case_id"],
            "conflicts_tp": len(exp_pairs & got_pairs), "conflicts_fp": len(got_pairs - exp_pairs),
            "conflicts_fn": len(exp_pairs - got_pairs),
            "false_tp": len(exp_false & got_false), "false_fp": len(got_false - exp_false),
            "false_fn": len(exp_false - got_false),
            "verdicts_correct": v_ok, "verdicts_total": len(exp_v),
            "verdicts": got_v,
        }
        rows.append(row)
        for k_out, k_row in [("c_tp", "conflicts_tp"), ("c_fp", "conflicts_fp"), ("c_fn", "conflicts_fn"),
                             ("f_tp", "false_tp"), ("f_fp", "false_fp"), ("f_fn", "false_fn"),
                             ("v_ok", "verdicts_correct"), ("v_n", "verdicts_total")]:
            tot[k_out] += row[k_row]
    cp, cr, cf = prf(tot["c_tp"], tot["c_fp"], tot["c_fn"])
    fp_, fr, ff = prf(tot["f_tp"], tot["f_fp"], tot["f_fn"])
    metrics = {
        "cases": len(data["cases"]),
        "conflict_precision": cp, "conflict_recall": cr, "conflict_f1": cf,
        "false_claim_precision": fp_, "false_claim_recall": fr, "false_claim_f1": ff,
        "verdict_accuracy": tot["v_ok"] / tot["v_n"] if tot["v_n"] else None,
        "verdicts_correct": tot["v_ok"], "verdicts_total": tot["v_n"], **tot,
    }
    return {"metrics": metrics, "cases": rows}


def main():
    result = evaluate(json.loads(INPUT.read_text(encoding="utf-8")))
    OUT_JSON.parent.mkdir(exist_ok=True)
    OUT_JSON.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    m = result["metrics"]
    lines = [
        "# Evaluation results", "",
        f"Labelled fictional cases: {m['cases']}", "",
        "| Measure | Precision | Recall | F1 |", "|---|---:|---:|---:|",
        f"| Conflict pairs detected | {m['conflict_precision']:.2f} | {m['conflict_recall']:.2f} | {m['conflict_f1']:.2f} |",
        f"| False claims identified | {m['false_claim_precision']:.2f} | {m['false_claim_recall']:.2f} | {m['false_claim_f1']:.2f} |",
        "", f"Witness verdict accuracy: {m['verdicts_correct']}/{m['verdicts_total']}", "",
        "| Case | Conflicts TP/FP/FN | False claims TP/FP/FN | Verdicts correct |", "|---|---|---|---|",
    ]
    lines += [f"| {r['case_id']} | {r['conflicts_tp']}/{r['conflicts_fp']}/{r['conflicts_fn']} | "
              f"{r['false_tp']}/{r['false_fp']}/{r['false_fn']} | {r['verdicts_correct']}/{r['verdicts_total']} |"
              for r in result["cases"]]
    lines += ["", "> The cases and labels were written by the group, so these numbers show the rules work as designed,",
              "> not accuracy on real testimony. A verdict is an inference from the given evidence and weights, not proof."]
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
