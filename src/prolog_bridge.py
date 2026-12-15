"""Run prolog/rules.pl in SWI-Prolog for each case.

The case facts are written to a temporary .pl file, SWI-Prolog is started as a
subprocess, and its output lines ("kind|a|b|...") are parsed back into Python.
Set the SWIPL environment variable if swipl is not on PATH.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "prolog" / "rules.pl"

WINDOWS_PATHS = [r"C:\Program Files\swipl\bin\swipl.exe", r"C:\Program Files (x86)\swipl\bin\swipl.exe"]


@lru_cache(maxsize=1)
def swipl_path() -> str:
    candidates = [os.environ.get("SWIPL"), shutil.which("swipl"), *WINDOWS_PATHS]
    for path in candidates:
        if path and Path(path).exists():
            return path
    raise RuntimeError("SWI-Prolog not found. Install it from swi-prolog.org or set SWIPL to the swipl executable.")


@lru_cache(maxsize=1)
def swipl_version() -> str:
    out = subprocess.run([swipl_path(), "--version"], capture_output=True, text=True, timeout=20)
    return out.stdout.strip()


def atom(value) -> str:
    text = str(value).replace("\\", "\\\\").replace("'", "\\'")
    return f"'{text}'"


def run(facts: list[str], goal: str) -> list[list[str]]:
    with tempfile.TemporaryDirectory() as tmp:
        fact_file = Path(tmp) / "facts.pl"
        fact_file.write_text("\n".join(facts) + "\n", encoding="utf-8")
        rules = RULES.as_posix()
        program = f"consult('{rules}'), consult('{fact_file.as_posix()}'), {goal}"
        result = subprocess.run(
            [swipl_path(), "-q", "-f", "none", "-g", program, "-t", "halt"],
            capture_output=True, text=True, timeout=60,
        )
    if result.returncode != 0:
        raise RuntimeError(f"Prolog failed: {result.stderr.strip() or result.stdout.strip()}")
    return [line.split("|") for line in result.stdout.splitlines() if "|" in line]


def case_facts(case: dict) -> list[str]:
    facts = []
    places = set(case["places"])
    for p in sorted(places):
        facts.append(f"place({atom(p)}).")
    for child, parent in case["part_of"]:
        facts.append(f"part_of({atom(child)}, {atom(parent)}).")
    for a, b, meters in case["roads"]:
        facts.append(f"road({atom(a)}, {atom(b)}, {int(meters)}).")
    for subject, mode in case.get("modes", {}).items():
        facts.append(f"subject_mode({atom(subject)}, {mode}).")
    for name, profile in case["witnesses"].items():
        facts.append(f"witness({atom(name)}).")
        facts.append(f"relation({atom(name)}, {profile.get('relation', 'none')}).")
    for c in case["claims"]:
        facts.append(f"claim({atom(c['id'])}, {c['type']}).")
        facts.append(f"made_by({atom(c['id'])}, {atom(c['witness'])}).")
        facts.append(f"source({atom(c['id'])}, {c.get('source', 'eyewitness')}).")
        if c.get("observation_distance_m") is not None:
            facts.append(f"obs_distance({atom(c['id'])}, {int(c['observation_distance_m'])}).")
        facts.append(f"confidence({atom(c['id'])}, {c.get('confidence', 'sure')}).")
    return facts


def derive(case: dict, travel_queries: list[tuple[str, str, str]]) -> dict:
    """Place hierarchy, reliability weights and travel times from Prolog."""
    facts = case_facts(case)
    query = "[" + ", ".join(f"{atom(s)}-{atom(a)}-{atom(b)}" for s, a, b in travel_queries) + "]"
    lines = run(facts, f"derive, travel({query})")
    within, reliability, travel = set(), {}, {}
    for row in lines:
        if row[0] == "within":
            within.add((row[1], row[2]))
        elif row[0] == "reliability":
            reliability[row[1]] = float(row[2])
        elif row[0] == "travel":
            travel[(row[1], row[2], row[3])] = {"meters": int(row[4]), "minutes": int(row[5])}
        elif row[0] == "no_route":
            travel[(row[1], row[2], row[3])] = None
    return {"within": within, "reliability": reliability, "travel": travel}


def verdicts(case: dict, p_false: dict[str, float], conflicts: list[dict]) -> dict:
    facts = case_facts(case)
    for cid, p in p_false.items():
        facts.append(f"p_false({atom(cid)}, {round(p * 100)}).")
    for c in conflicts:
        a, b = c["claim_ids"]
        facts.append(f"conflict({atom(a)}, {atom(b)}, {c['rule_code']}).")
    out = {}
    for row in run(facts, "verdicts"):
        if row[0] == "verdict":
            out[row[1]] = {"verdict": row[2], "reason": row[3]}
    return out
