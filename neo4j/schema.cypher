CREATE CONSTRAINT claim_id IF NOT EXISTS FOR (c:Claim) REQUIRE c.id IS UNIQUE;
CREATE CONSTRAINT conflict_id IF NOT EXISTS FOR (c:Conflict) REQUIRE c.id IS UNIQUE;

// After importing Claims and Conflict nodes with CONFLICTS relationships:
MATCH (claim:Claim)-[:CONFLICTS]->(:Conflict)
WITH claim, count(*) AS conflict_count
RETURN claim.case_id AS case_id, claim.id AS claim_id, claim.witness AS witness,
       conflict_count ORDER BY conflict_count DESC, claim_id;
