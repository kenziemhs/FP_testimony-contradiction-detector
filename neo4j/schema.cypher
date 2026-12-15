// Run once in the project database (old constraints from the first version are dropped).
DROP CONSTRAINT claim_id IF EXISTS;
CREATE CONSTRAINT claim_key IF NOT EXISTS FOR (c:Claim) REQUIRE c.key IS UNIQUE;
CREATE CONSTRAINT conflict_id IF NOT EXISTS FOR (c:Conflict) REQUIRE c.id IS UNIQUE;
CREATE CONSTRAINT witness_key IF NOT EXISTS FOR (w:Witness) REQUIRE w.key IS UNIQUE;
CREATE CONSTRAINT location_key IF NOT EXISTS FOR (l:Location) REQUIRE l.key IS UNIQUE;

// 1. Lie detector result: witnesses ranked by lie probability
MATCH (w:Witness)
RETURN w.case_id AS case_id, w.name AS witness, w.relation AS relation,
       w.verdict AS verdict, round(w.lie_probability * 100) AS lie_percent
ORDER BY case_id, lie_percent DESC;

// 2. Whole picture of one case (Graph view)
MATCH p = (w:Witness {case_id:'red_jacket_mall'})-[:MADE]->(c:Claim)
OPTIONAL MATCH q = (c)-[:CONFLICTS]->(:Conflict)
RETURN p, q;

// 3. Road network with distances (Graph view)
MATCH p = (:Location {case_id:'museum_after_hours'})-[:ROAD|PART_OF]-(:Location)
RETURN p;

// 4. Shortest road distance in Neo4j (same answer Prolog computes)
MATCH (a:Location {key:'museum_after_hours:Parking'}), (b:Location {key:'museum_after_hours:Lobby'})
MATCH p = (a)-[:ROAD*]-(b)
RETURN [n IN nodes(p) | n.name] AS route,
       reduce(d = 0, r IN relationships(p) | d + r.meters) AS meters
ORDER BY meters LIMIT 1;
