% Testimony Contradiction Detector — starter inference rules.
% Times are minutes after midnight. Distances are minimum travel minutes.

:- dynamic claim/5.
:- dynamic minimum_travel/3.
:- dynamic part_of/2.

% claim(ClaimId, Person, Place, Time, Witness).
% minimum_travel(Place1, Place2, Minutes).
% part_of(SmallerPlace, LargerPlace).

ancestor_place(Place, Place).
ancestor_place(Place, Parent) :- part_of(Place, Parent).
ancestor_place(Place, Ancestor) :-
    part_of(Place, Parent),
    ancestor_place(Parent, Ancestor).

travel_time(A, B, T) :- minimum_travel(A, B, T).
travel_time(A, B, T) :- minimum_travel(B, A, T).

% Two claims conflict by location only at exactly the same time.
same_time_location_conflict(Id1, Id2, Person) :-
    claim(Id1, Person, Place1, Time, _),
    claim(Id2, Person, Place2, Time, _),
    Id1 @< Id2,
    Place1 \= Place2.

% Two claims conflict by travel when the elapsed time is below the minimum.
travel_time_conflict(Id1, Id2, Person, Required, Elapsed) :-
    claim(Id1, Person, Place1, Time1, _),
    claim(Id2, Person, Place2, Time2, _),
    Id1 @< Id2,
    Place1 \= Place2,
    travel_time(Place1, Place2, Required),
    Elapsed is abs(Time2 - Time1),
    Elapsed < Required.

% A person observed in a room is also observed in any containing location.
located_in(ClaimId, Place) :- claim(ClaimId, _, DirectPlace, _, _),
    ancestor_place(DirectPlace, Place).
