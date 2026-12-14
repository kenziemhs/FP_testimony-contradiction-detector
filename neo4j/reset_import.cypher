// Run this only in the dedicated testimony-detector database before re-importing.
// It removes the project's Case, Claim, and Conflict nodes and their relationships.
MATCH (n)
WHERE n:Case OR n:Claim OR n:Conflict
DETACH DELETE n;
