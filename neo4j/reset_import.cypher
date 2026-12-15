// Run this only in the dedicated testimony-detector database before re-importing.
// It removes the project's Case, Claim, Conflict, Witness and Location nodes and their relationships.
MATCH (n)
WHERE n:Case OR n:Claim OR n:Conflict OR n:Witness OR n:Location
DETACH DELETE n;
