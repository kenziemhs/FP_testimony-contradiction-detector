# Manual verification record

Checks completed on 2026-12-04:

- Z3 checker ran against `data/cases.json` and reported 6 conflict pairs across 3 fictional cases. The emitted report is included at `output/report.json`.
- The report was imported into the dedicated Neo4j Desktop instance `testimony-detector`. Cypher queries showed 6 conflict nodes (12 claim-to-conflict links, two per conflict) and case-scoped claim degree values.
- `ontology/testimony.owl` opened in Protégé. The UI showed 8 classes, 8 object properties, 3 data properties, and 8 individuals. The class hierarchy included Case, Claim, Conflict, Event, Location, Person (with Witness subclass), and TimeInterval.
- SWI-Prolog loaded `prolog/rules.pl`. Manual queries returned `Required = 25`, `Elapsed = 10` for minimum travel time; `true` for same-person/same-time location conflict; and `true` for room-to-building location inference. Temporary test facts were retracted.

These were manual checks performed in the local Windows environment. Neo4j credentials are not included in this package. Run the importer with credentials configured in the shell; use `neo4j/reset_import.cypher` only in the dedicated project database before replacing an existing import.

## Week 15–16 verification

Checks repeated on 2026-12-14:

- The Z3 checker wrote 6 conflicts across the 3 fictional cases. The evaluation reported TP/FP/FN = 6/0/0, precision/recall/F1 = 1.00, full statement-and-rule coverage in the unsat cores, and 1/1 review-priority top-1 hit.
- The demo server returned HTTP 200 for `/` and `/api/cases`; `/api/cases` returned all 3 cases. Posting each case to `/api/analyze` returned 1, 2, and 3 conflicts respectively. An unknown path returned HTTP 404. These HTTP checks ran from the same Python process as the server.
- The inline demo JavaScript passed `node --check`.
- The demo's add-case endpoint saved a new fictional case, returned it in the dropdown list data, and analyzed it with the expected minimum-travel-time conflict. A duplicate statement ID was rejected with HTTP 400. The integration test used a temporary storage file and did not modify the project's `data/user_cases.json`.
- The report was inspected in WPS Office. Its evaluation table now repeats the `Measure / Result / Interpretation` header on the continuation page. The original report was open and locked, so the corrected document was saved as `output/Testimony_Contradiction_Detector_Final_Report_REPAIRED.docx`.

Limits of this check: opening the demo from the separate desktop browser timed out, so a full browser-side interaction was not confirmed. The local tool environment could not reach its own server from the desktop browser. The corrected Word report was opened and checked in WPS, but was not regenerated with `src/build_report.py` because `python-docx` was absent from the active virtual environment and package downloads were unavailable. The report's DOCX XML was patched to repeat the table headers. New cases saved from the demo are local demonstration data; they are excluded from the labelled evaluation and Neo4j import until the team reviews and adds them to those workflows. No new Neo4j or SWI-Prolog run was performed in this verification pass; see the manual checks above for the earlier runs.

The Neo4j importer now has an explicit `--include-user-cases` option to analyze and add demo-created cases without adding them to the labelled evaluation. The option was checked offline against the current 3 benchmark cases and 2 saved user cases; a live Neo4j import of those two cases has not yet been run.
