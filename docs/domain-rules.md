# Domain rules, weights and assumptions

## Facts

Each claim records a witness, a claim type (`seen_at`, `absent`, `attribute`, `condition`) and the fields that type needs. Time is optional: exact, a range, or missing. Claims are inputs to test, not verified facts.

## Contradiction rules

- **R1, one location at a time:** the same person cannot be at two places that do not contain each other at the same minute. Used when no road connects the places.
- **R2, travel time from distance:** for two sightings of the same person, the time between them must be at least shortest_road_metres / speed. Prolog computes the shortest path over the road graph.
- **R3, functional attribute:** a property declared `owl:FunctionalProperty` in the ontology has one value, so two different values conflict. Non-functional properties (`carriedItem`) never conflict.
- **R4, absence vs sighting:** "X was not at P" conflicts with "X was seen at P or inside P" when the times overlap. No time on the absence claim means the whole day.
- **R5, visibility:** a "clear view" claim conflicts with a record that the place was dark at that time.
- **R6, opposite conditions:** a place cannot be dark and lit at overlapping times.

## Weights (feedback from the proposal presentation)

Reliability = base(source) × observation-distance factor × confidence factor × interest factor, clamped to the range 0.51 to 0.99. The weight in Z3 is ln(r / (1 − r)). The values are the group's assumptions and are stated in `prolog/rules.pl`, so they can be changed without touching code.

## Lie vs mistake

A claim is likely false when P(false) ≥ 55%. It is uncertain between 45% and 55%. A witness is:
- **lying** if they made a likely false claim and either contradict themselves or have a personal interest (friend, relative, rival, the suspect);
- **mistaken** if they made a likely false claim with no motive;
- **uncertain** if the evidence is balanced (for example two equal witnesses who contradict each other);
- **consistent** otherwise.

## Limits

- Fictional cases written by the group; no real testimony.
- Weight values are assumptions, not measured.
- Pairwise rules: a contradiction that needs three or more statements at once is only handled by the MaxSAT step, not listed as its own conflict.
- Structured input only; no free-text extraction.
