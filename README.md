# Testimony Lie Detector

A knowledge-based system that reads structured witness statements, finds the statements that cannot all be true, estimates which ones are most likely false, and decides for each witness whether they are probably **lying**, **mistaken**, or **consistent**.

## How it works (one run of the pipeline)

| Step | Technique | File | What it does at run time |
|---|---|---|---|
| 1 | Ontology (OWL, rdflib + SPARQL) | `ontology/testimony.owl`, `src/ontology.py` | Validates every case. Claim types, attribute properties, source types and witness relations must exist in the ontology. Properties marked `owl:FunctionalProperty` (e.g. `jacketColor`) become rule R3. Results are exported back as RDF (`output/rdf/*.ttl`, opens in Protégé). |
| 2 | Prolog (SWI-Prolog) | `prolog/rules.pl`, `src/prolog_bridge.py` | Place hierarchy (`partOf`, transitive), shortest road distance over weighted edges → minimum travel time per travel mode, and a reliability **weight** for every claim. |
| 3 | SAT/SMT (Z3) | `src/detector.py` | Checks every pair of claims. An unsatisfiable pair is a contradiction; its unsat core names the two statements and the rule. Then weighted MaxSAT finds the most believable consistent story and the probability that each claim is false. |
| 4 | Prolog again | `prolog/rules.pl` (`verdict/3`) | Lying = a likely false claim plus self-contradiction or personal interest. Mistaken = a likely false claim with no motive. |
| 5 | Graph database (Neo4j) | `neo4j/import_report.py`, `neo4j/schema.cypher` | Stores witnesses, claims, conflicts, locations and roads, so you can query and visualise the case. |

## Claim types (time is optional)

- `seen_at`: a person seen at a place. Time can be exact (`"20:00"`), a range (`"19:50-20:10"`) or missing. Optional `"view": "clear"`.
- `absent`: a person was not at a place (no time = the whole day).
- `attribute`: a person had a property value, e.g. `jacketColor = red`. No time needed.
- `condition`: a place was `dark` or `lit` during a time range.

## Rules

| Rule | Contradiction |
|---|---|
| R1 | Same person in two different places at the same moment (no road known). |
| R2 | Two sightings too close in time for the **shortest road distance** at the person's travel speed. |
| R3 | Two different values for a **functional** property from the ontology. |
| R4 | "X was not at P" vs "X was seen at P (or inside P)" at an overlapping time. |
| R5 | A "clear view" of someone at a place that was dark at that time. |
| R6 | A place reported both dark and lit at overlapping times. |

## Weights and distance

- Reliability = base(source) × distance factor × confidence factor × interest factor (all in `rules.pl`).
  - Source: CCTV 0.95, record 0.90, eyewitness 0.75, hearsay 0.55.
  - Observation distance: ≤10 m ×1.0, ≤30 m ×0.9, ≤100 m ×0.8, >100 m ×0.65.
  - Confidence: sure ×1.0, think ×0.9, unsure ×0.75.
  - Interest: friend / relative / rival ×0.8, the suspect themself ×0.6.
- Each claim's weight in Z3 is the log-odds of its reliability, ln(r / (1 − r)). MaxSAT drops the cheapest set of claims that makes the story consistent.
- P(false) of a claim = sigmoid(cost if we keep it − cost if we drop it). A claim nobody contradicts keeps its prior.
- Distance: roads are weighted edges in metres. Prolog finds the shortest path, so a distance that was never entered (e.g. Parking → Lobby) is inferred through other places. Speeds are walk 80, run 160, motorbike 400 and car 500 metres per minute.

## Run

Needs Python 3.11+, [SWI-Prolog](https://www.swi-prolog.org/download/stable) (`swipl` on PATH, or set `SWIPL` to its path) and `pip install -r requirements.txt`.

```
python src/detector.py --input data/cases.json --output output/report.json
python src/evaluate.py
python src/demo_ui.py          # then open http://127.0.0.1:8765
python neo4j/import_report.py output/report.json   # needs NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD
```

## Current results (5 fictional labelled cases)

Conflict detection P/R/F1 = 1.00, false-claim identification P/R/F1 = 1.00, and witness verdicts 17/17. The cases and labels were written by the group, so this shows the rules work as designed. It is not accuracy on real testimony. A verdict is an inference from the evidence and weights, not proof.
