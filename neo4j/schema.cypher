// Claim IDs may repeat across cases; the importer's case-scoped key is unique.
DROP CONSTRAINT claim_id IF EXISTS;
CREATE CONSTRAINT claim_key IF NOT EXISTS FOR (c:Claim) REQUIRE c.key IS UNIQUE;
CREATE CONSTRAINT conflict_id IF NOT EXISTS FOR (c:Conflict) REQUIRE c.id IS UNIQUE;

// After importing Claims and Conflict nodes with CONFLICTS relationships:
MATCH (claim:Claim)-[:CONFLICTS]->(:Conflict)
WITH claim, count(*) AS conflict_count
RETURN claim.case_id AS case_id, claim.id AS claim_id, claim.witness AS witness,
       conflict_count ORDER BY conflict_count DESC, claim_id;
