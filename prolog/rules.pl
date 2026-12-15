% Testimony Contradiction Detector - Prolog knowledge base.
% The detector calls this file at run time through SWI-Prolog (src/prolog_bridge.py):
%   1. derive/0  : place hierarchy, shortest road distance and travel time,
%                  and the reliability weight of every claim.
%   2. verdicts/0: decides per witness whether they are likely lying,
%                  likely mistaken, uncertain or consistent.
% Facts are generated per case by the bridge (place/1, part_of/2, road/3, ...).

:- dynamic place/1, part_of/2, road/3, subject_mode/2, claim/2, made_by/2,
           source/2, obs_distance/2, confidence/2, relation/2, witness/1,
           p_false/2, conflict/3.
:- discontiguous derive/0.

% ------------------------------------------------------------------
% Place hierarchy (partOf is transitive, as in the ontology)
% ------------------------------------------------------------------
within(P, P).
within(P, A) :- part_of(P, Parent), within(Parent, A).

% Two places are the "same area" if one contains the other.
same_area(A, B) :- within(A, B), !.
same_area(A, B) :- within(B, A).

% ------------------------------------------------------------------
% Distance: roads are symmetric (weighted edges in metres).
% Shortest path = minimum over simple paths, so a distance that was never
% entered directly (Parking -> Lobby) is inferred through other places.
% ------------------------------------------------------------------
edge(A, B, D) :- road(A, B, D).
edge(A, B, D) :- road(B, A, D).

path(A, B, D) :- path(A, B, [A], D).
path(A, B, _, D) :- edge(A, B, D).
path(A, B, Seen, D) :-
    edge(A, C, D1), C \== B, \+ memberchk(C, Seen),
    path(C, B, [C|Seen], D2), D is D1 + D2.

shortest_meters(A, B, D) :- aggregate_all(min(X), path(A, B, X), D).

% Speed in metres per minute for each travel mode.
speed(walk, 80).         % ~4.8 km/h
speed(run, 160).
speed(motorbike, 400).   % ~24 km/h in city traffic
speed(car, 500).

mode_of(Subject, Mode) :- subject_mode(Subject, Mode), !.
mode_of(_, walk).

% Minimum minutes for Subject to move between A and B (never less than 1).
travel_minutes(Subject, A, B, Meters, Minutes) :-
    shortest_meters(A, B, Meters),
    mode_of(Subject, Mode), speed(Mode, V),
    Minutes is max(1, ceiling(Meters / V)).

% ------------------------------------------------------------------
% Reliability weight of a claim (probability that it is true).
% reliability = base(source) x distance factor x confidence factor x interest factor
% ------------------------------------------------------------------
base(cctv, 0.95).
base(record, 0.90).
base(eyewitness, 0.75).
base(hearsay, 0.55).

distance_factor(C, F) :- obs_distance(C, M), !, distance_band(M, F).
distance_factor(_, 1.0).
distance_band(M, 1.0)  :- M =< 10, !.
distance_band(M, 0.9)  :- M =< 30, !.
distance_band(M, 0.8)  :- M =< 100, !.
distance_band(_, 0.65).

confidence_factor(C, F) :- confidence(C, L), !, conf(L, F).
confidence_factor(_, 1.0).
conf(sure, 1.0).
conf(think, 0.9).
conf(unsure, 0.75).

% A witness with a personal stake in the case is trusted less.
interest(none, 1.0).
interest(friend, 0.8).
interest(relative, 0.8).
interest(rival, 0.8).
interest(suspect, 0.6).

interest_factor(C, F) :- made_by(C, W), relation(W, R), interest(R, F), !.
interest_factor(_, 1.0).

source_base(C, B) :- source(C, S), base(S, B), !.
source_base(_, 0.75).

reliability(C, R) :-
    source_base(C, B), distance_factor(C, F1),
    confidence_factor(C, F2), interest_factor(C, F3),
    R0 is B * F1 * F2 * F3,
    R is max(0.51, min(0.99, R0)).

% ------------------------------------------------------------------
% derive/0 prints everything the Z3 layer needs, one fact per line.
% ------------------------------------------------------------------
derive :-
    forall(( place(A), place(B), A \== B, within(A, B) ),
           format("within|~w|~w~n", [A, B])),
    forall(( claim(C, _), reliability(C, R) ),
           format("reliability|~w|~4f~n", [C, R])).

% travel/1 is called with the list of Subject-A-B triples the Z3 layer needs.
travel(Queries) :-
    forall(( member(S-A-B, Queries),
             ( travel_minutes(S, A, B, M, T)
               -> format("travel|~w|~w|~w|~w|~w~n", [S, A, B, M, T])
               ;  format("no_route|~w|~w|~w~n", [S, A, B]) ) ), true).

% ------------------------------------------------------------------
% Verdict rules (run after Z3 has computed p_false for every claim).
% p_false is given as an integer percentage.
% ------------------------------------------------------------------
likely_false(C) :- p_false(C, P), P >= 55.
uncertain(C)    :- p_false(C, P), P >= 45, P < 55.

self_contradiction(W) :- conflict(C1, C2, _), made_by(C1, W), made_by(C2, W).
has_interest(W) :- relation(W, R), R \== none.

verdict(W, lying, self_contradiction) :-
    made_by(C, W), likely_false(C), self_contradiction(W), !.
verdict(W, lying, personal_interest) :-
    made_by(C, W), likely_false(C), has_interest(W), !.
verdict(W, mistaken, no_motive) :-
    made_by(C, W), likely_false(C), !.
verdict(W, uncertain, evidence_balanced) :-
    made_by(C, W), uncertain(C), !.
verdict(_, consistent, no_false_claim).

verdicts :-
    forall(witness(W), ( verdict(W, V, Why), format("verdict|~w|~w|~w~n", [W, V, Why]) )).

% ------------------------------------------------------------------
% Old predicates kept for the course demo / manual queries.
% claim/5 style: claim5(Id, Person, Place, Time, Witness).
% ------------------------------------------------------------------
:- dynamic claim5/5, minimum_travel/3.
same_time_location_conflict(Id1, Id2, Person) :-
    claim5(Id1, Person, Place1, Time, _), claim5(Id2, Person, Place2, Time, _),
    Id1 @< Id2, \+ same_area(Place1, Place2).
