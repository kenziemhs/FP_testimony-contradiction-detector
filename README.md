# Testimony Contradiction Detector

This is the final project package for weeks 11–16. The scope is deliberately limited to structured testimony and two mechanically checkable contradiction types: incompatible simultaneous locations and impossible travel time. It does not decide whether somebody lied. The graph rank means “review first because this claim participates in many detected conflicts.”

## Components

- `docs/domain-rules.md`: explicit assumptions and rules to validate with the instructor/team.
- `data/cases.json`: three fictional cases with expected conflicts.
- `ontology/testimony.owl`: OWL vocabulary and a small example case, editable in Protégé.
- `prolog/rules.pl`: reusable Prolog predicates for place hierarchy and contradiction reasoning.
- `src/detector.py`: pairwise Z3 checker. It emits a JSON conflict report with an unsat core for each pair.
- `neo4j/import_report.py`: imports claims and conflicts into Neo4j and calculates conflict degree.
- `neo4j/schema.cypher`: equivalent constraints and queries for interactive use.
- `src/demo_ui.py` and `src/demo.html`: local browser demo using the Z3 checker.
- `src/evaluate.py`: evaluates detection and explanation against labelled fictional cases.
- `src/build_report.py`: builds the final Word report from the saved evaluation results.
- `output/Testimony_Contradiction_Detector_Final_Report.docx`: final report.
- `output/Testimony_Contradiction_Detector_Final_Presentation.pptx`: final 10-slide presentation with speaker notes.
- `output/evaluation.md` and `output/evaluation.json`: evaluation summary and detailed output.

## Run

Use Python 3.11+ and install `requirements.txt`. Run `python src/detector.py --input data/cases.json --output output/report.json`. To load the labelled benchmark report, set `NEO4J_URI`, `NEO4J_USER`, and `NEO4J_PASSWORD`, then run `python neo4j/import_report.py output/report.json`. To also add cases created in the web demo to Neo4j, run `python neo4j/import_report.py output/report.json --include-user-cases`.

The checker treats each pair of distinct claims as a small consistency problem. This makes the reported core easy to explain and lets the demo report all pairwise conflicts instead of just the first global core. A core contains the two claim labels and the applicable domain rule. Time values are minutes after midnight; travel durations are symmetric, fixed minimum durations supplied by the fictional case. These simplifying assumptions should be stated in the presentation.

## Week plan

1. Review the assumptions in `docs/domain-rules.md` and edit the fictional cases as a team.
2. Open `ontology/testimony.owl` in Protégé and inspect its classes, properties, and sample individuals.
3. Walk through `prolog/rules.pl` and connect the predicates to the rules taught in class.
4. Run the Z3 checker, inspect each core, then import the resulting graph into a local Neo4j instance.

`data/cases.json` is the shared source for the runnable demo; the ontology example is a small hand-authored specimen to demonstrate the schema. Claim graph keys are case-scoped (`case_id:claim_id`) so labels reused in different cases remain separate. Before re-importing over an older graph created by the first importer, run `neo4j/reset_import.cypher` in the dedicated project database, then run the importer again.

## Week 15–16 demo and evaluation

- Run `python src/evaluate.py` to regenerate `output/evaluation.json` and `output/evaluation.md`.
- Run `python src/demo_ui.py`, then open `http://127.0.0.1:8765` in a browser. Stop the server with `Ctrl+C`.
- Choose a case from the dropdown, then click **Analyze selected case** to display its results. Changing the selection clears the previous result without running a new analysis.
- Use **Add a new fictional case** in the demo to enter a title, statements, and optional travel rules. The demo saves these additions to `data/user_cases.json`; the three labelled benchmark cases in `data/cases.json` stay unchanged. After saving, click **Analyze selected case** to view the new case's result.
- Added demo cases are available in the web UI after saving and on later launches. They stay out of the labelled evaluation; pass `--include-user-cases` to add them to Neo4j. These user-created cases have no expected-conflict labels, so importing them does not change the benchmark metrics.
- Run `python src/build_report.py` to regenerate the Word report after changing cases or evaluation logic.
- Current labelled-case results: 6/6 expected conflicts detected, precision/recall/F1 = 1.00, and unsat-core statement-plus-rule coverage = 1.00. These are three synthetic cases, not a real-world accuracy claim.
- The UI demonstrates the three fictional structured cases. Conflict-degree ranking is a review-priority cue; it does not estimate truthfulness.
