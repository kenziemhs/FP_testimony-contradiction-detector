"""Load the OWL ontology at run time, validate cases against it, export results as RDF.

The ontology decides the vocabulary: which claim types exist, which attribute
properties exist, which of them are functional (one value only), and which
source types and witness relations are allowed. Everything is read with SPARQL.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from rdflib import Graph, Literal, Namespace, RDF, URIRef
from rdflib.namespace import OWL, RDFS, XSD

ROOT = Path(__file__).resolve().parents[1]
OWL_FILE = ROOT / "ontology" / "testimony.owl"
T = Namespace("https://example.org/testimony#")

# JSON claim "type" -> ontology class
TYPE_TO_CLASS = {
    "seen_at": "SightingClaim",
    "absent": "AbsenceClaim",
    "attribute": "AttributeClaim",
    "condition": "ConditionClaim",
}

PREFIX = """
PREFIX : <https://example.org/testimony#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
"""


def local(uri) -> str:
    return str(uri).split("#")[-1]


@lru_cache(maxsize=1)
def schema() -> dict:
    g = Graph()
    g.parse(OWL_FILE, format="xml")
    claim_classes = {local(r.c) for r in g.query(PREFIX + "SELECT ?c WHERE { ?c rdfs:subClassOf+ :Claim }")}
    attributes = {local(r.p) for r in g.query(PREFIX + "SELECT ?p WHERE { ?p rdfs:subPropertyOf+ :hasAttribute }")}
    functional = {local(r.p) for r in g.query(PREFIX + """
        SELECT ?p WHERE { ?p rdfs:subPropertyOf+ :hasAttribute . ?p a owl:FunctionalProperty }""")}
    sources = {local(r.i) for r in g.query(PREFIX + "SELECT ?i WHERE { ?i a :SourceType }")}
    relations = {local(r.i) for r in g.query(PREFIX + "SELECT ?i WHERE { ?i a :WitnessRelation }")}
    return {
        "triples": len(g),
        "classes": len(set(g.subjects(RDF.type, OWL.Class))),
        "claim_classes": claim_classes,
        "attribute_properties": attributes,
        "functional_properties": functional,
        "source_types": sources,
        "relations": relations,
    }


def validate_case(case: dict) -> None:
    """Raise ValueError if the case uses anything the ontology does not define."""
    s = schema()
    for claim in case["claims"]:
        cid = claim["id"]
        cls = TYPE_TO_CLASS.get(claim["type"])
        if cls is None or cls not in s["claim_classes"]:
            raise ValueError(f"{cid}: claim type '{claim['type']}' is not a Claim subclass in the ontology.")
        if claim["type"] == "attribute" and claim.get("property") not in s["attribute_properties"]:
            raise ValueError(f"{cid}: property '{claim.get('property')}' is not defined in the ontology "
                             f"(allowed: {', '.join(sorted(s['attribute_properties']))}).")
        if claim.get("source", "eyewitness") not in s["source_types"]:
            raise ValueError(f"{cid}: source '{claim.get('source')}' is not a SourceType in the ontology.")
    for name, profile in case.get("witnesses", {}).items():
        if profile.get("relation", "none") not in s["relations"]:
            raise ValueError(f"Witness {name}: relation '{profile.get('relation')}' is not in the ontology.")


def is_functional(prop: str) -> bool:
    return prop in schema()["functional_properties"]


def export_case(case_report: dict, out_dir: Path) -> Path:
    """Write the analysed case as RDF (Turtle) using the ontology's vocabulary."""
    g = Graph()
    g.bind("", T)
    cid = case_report["case_id"]
    node = lambda kind, name: URIRef(f"{T}{cid}_{kind}_{str(name).replace(' ', '_')}")
    case_node = node("case", "")
    g.add((case_node, RDF.type, T.Case))
    g.add((case_node, RDFS.label, Literal(case_report["title"])))
    for loc in case_report.get("places", []):
        g.add((node("loc", loc), RDF.type, T.Location))
    for child, parent in case_report.get("part_of", []):
        g.add((node("loc", child), T.partOf, node("loc", parent)))
    for a, b, meters in case_report.get("roads", []):
        g.add((node("loc", a), T.roadTo, node("loc", b)))
    for claim in case_report["claims"]:
        c = node("claim", claim["id"])
        g.add((case_node, T.hasClaim, c))
        g.add((c, RDF.type, T[TYPE_TO_CLASS[claim["type"]]]))
        g.add((c, T.madeBy, node("person", claim["witness"])))
        g.add((node("person", claim["witness"]), RDF.type, T.Witness))
        if claim.get("subject"):
            g.add((c, T.aboutPerson, node("person", claim["subject"])))
        if claim.get("place"):
            g.add((c, T.atLocation, node("loc", claim["place"])))
        g.add((c, T.hasSource, T[claim.get("source", "eyewitness")]))
        g.add((c, T.claimText, Literal(claim.get("text", ""))))
        if claim.get("time_range"):
            g.add((c, T.timeFrom, Literal(claim["time_range"][0], datatype=XSD.integer)))
            g.add((c, T.timeTo, Literal(claim["time_range"][1], datatype=XSD.integer)))
        g.add((c, T.reliability, Literal(round(claim["reliability"], 4), datatype=XSD.decimal)))
        g.add((c, T.falseProbability, Literal(round(claim["p_false"], 4), datatype=XSD.decimal)))
        if claim["status"] == "likely_false":
            g.add((c, RDF.type, T.LikelyFalseClaim))
    for conflict in case_report["conflicts"]:
        a, b = conflict["claim_ids"]
        g.add((node("claim", a), T.conflictsWith, node("claim", b)))
    verdict_class = {"lying": T.LikelyLiar, "mistaken": T.LikelyMistaken, "consistent": T.ConsistentWitness}
    for w in case_report["witnesses"]:
        wn = node("person", w["name"])
        if w["verdict"] in verdict_class:
            g.add((wn, RDF.type, verdict_class[w["verdict"]]))
        g.add((wn, T.verdictReason, Literal(w["reason"])))
        g.add((wn, T.hasRelation, T[w["relation"]]))
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{cid}.ttl"
    g.serialize(path, format="turtle")
    return path
