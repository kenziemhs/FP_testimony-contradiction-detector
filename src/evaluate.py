"""Evaluate detector output against the hand-labelled conflict pairs in cases.json."""
from __future__ import annotations

import json
from pathlib import Path

from detector import analyze


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "cases.json"
OUT_JSON = ROOT / "output" / "evaluation.json"
OUT_MD = ROOT / "output" / "evaluation.md"


def pair_set(pairs):
    return {tuple(sorted(pair)) for pair in pairs}


def evaluate(data):
    report = analyze(data)
    report_by_case = {case["case_id"]: case for case in report["cases"]}
    rows = []
    tp = fp = fn = core_ok = 0
    rank_cases = rank_hits = 0
    for case in data["cases"]:
        expected = pair_set(case.get("expected_conflict_pairs", []))
        observed_case = report_by_case[case["case_id"]]
        observed_conflicts = observed_case["conflicts"]
        observed = pair_set(conflict["claim_ids"] for conflict in observed_conflicts)
        case_tp = len(expected & observed)
        case_fp = len(observed - expected)
        case_fn = len(expected - observed)
        tp += case_tp
        fp += case_fp
        fn += case_fn
        for conflict in observed_conflicts:
            labels = set(conflict["unsat_core"])
            required = {f"statement_{claim_id}" for claim_id in conflict["claim_ids"]}
            if required.issubset(labels) and conflict["rule"].startswith("rule_R"):
                core_ok += 1
        target = case.get("expected_top_review_claims")
        if target:
            rank_cases += 1
            top_degree = observed_case["review_priority_by_conflict_degree"][0]["conflict_degree"]
            top_ids = {row["claim_id"] for row in observed_case["review_priority_by_conflict_degree"] if row["conflict_degree"] == top_degree}
            if set(target) & top_ids:
                rank_hits += 1
        rows.append({"case_id": case["case_id"], "expected": len(expected), "detected": len(observed),
                     "true_positive": case_tp, "false_positive": case_fp, "false_negative": case_fn,
                     "expected_conflict_pairs": [list(p) for p in sorted(expected)],
                     "detected_conflict_pairs": [list(p) for p in sorted(observed)]})
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    total_detected = sum(len(case["conflicts"]) for case in report["cases"])
    core_coverage = core_ok / total_detected if total_detected else 0.0
    metrics = {"cases": len(data["cases"]), "expected_conflicts": tp + fn, "detected_conflicts": tp + fp,
               "true_positive": tp, "false_positive": fp, "false_negative": fn,
               "precision": precision, "recall": recall, "f1": f1,
               "unsat_core_statement_and_rule_coverage": core_coverage,
               "ranking_priority_cases": rank_cases,
               "ranking_priority_top1_hits": rank_hits,
               "ranking_priority_top1_accuracy": rank_hits / rank_cases if rank_cases else None,
               "ranking_note": "This measures review priority by conflict degree, not truthfulness or likelihood of lying."}
    return {"metrics": metrics, "cases": rows, "report": report}


def main():
    result = evaluate(json.loads(INPUT.read_text(encoding="utf-8")))
    OUT_JSON.parent.mkdir(exist_ok=True)
    OUT_JSON.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    m = result["metrics"]
    lines = ["# Evaluation results", "", "Evaluation compares Z3 output with the labelled pairs in `data/cases.json`.", "",
             f"- Cases: {m['cases']}", f"- Expected conflicts: {m['expected_conflicts']}",
             f"- Detected conflicts: {m['detected_conflicts']}", f"- TP / FP / FN: {m['true_positive']} / {m['false_positive']} / {m['false_negative']}",
             f"- Precision: {m['precision']:.3f}", f"- Recall: {m['recall']:.3f}", f"- F1: {m['f1']:.3f}",
             f"- Unsat-core statement and rule coverage: {m['unsat_core_statement_and_rule_coverage']:.3f}",
             f"- Review-priority top-1: {m['ranking_priority_top1_hits']}/{m['ranking_priority_cases']} labelled case(s)", "",
             "## By case", "", "| Case | Expected | Detected | TP | FP | FN |", "|---|---:|---:|---:|---:|---:|"]
    lines += [f"| {r['case_id']} | {r['expected']} | {r['detected']} | {r['true_positive']} | {r['false_positive']} | {r['false_negative']} |" for r in result["cases"]]
    lines += ["", "> The ranking is a review-priority heuristic based on conflict degree. It does not estimate truthfulness or identify a liar.",
              "> This is a small synthetic evaluation on three hand-labelled fictional cases; these metrics do not establish performance on real testimony."]
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(m, indent=2))
    print(f"Saved {OUT_JSON} and {OUT_MD}")


if __name__ == "__main__":
    main()
