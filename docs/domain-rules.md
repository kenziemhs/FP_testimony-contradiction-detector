# Domain rules and scope

## Represented facts

Each claim records a witness, a place, a point in time (minutes after midnight), and a described event. This first prototype uses point observations, one calendar day per case, and named locations. Claims are inputs, not facts that the system has independently verified.

## Rules implemented in the prototype

**R1 — One location at a time.** A person cannot occupy two distinct locations at the same instant. For two claims about the same person, if their times are equal and their locations differ, the pair is inconsistent.

**R2 — Minimum travel time.** If two claims concern the same person at different locations, the elapsed time between observations must be at least the configured minimum travel time between those locations. The prototype uses a symmetric, fixed minimum duration; it does not model traffic, uncertainty, or travel modes.

**R3 — Claim identity.** Each testimony is a separate claim with a stable ID. The checker names claims in constraints so the Z3 unsat core can identify the exact claims involved.

## Planned but out of the first implementation

Changes between interviews and visibility/lighting reasoning need richer evidence and domain assumptions. They are not counted as automatically detected conflicts in this prototype. Free-text/LLM extraction is also out of scope; the input is structured JSON.

## Interpretation and ranking

An unsat core is a minimal set of named assumptions sufficient for the tested pair to be inconsistent. It explains a conflict; it does not establish deception. Neo4j degree counts how many detected conflict nodes touch a claim. A high count is a review priority, not a probability that the claim is false. A reliability-weighted MaxSAT ranking is a possible extension only after the team defines defensible reliability weights and explains how they are obtained.

## Case provenance

All cases in `data/cases.json` are invented for software demonstration. Their expected conflicts are specified so the team can compare actual output to known outcomes.
