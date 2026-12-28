from pathlib import Path

from rdflib import OWL, RDF, Graph, URIRef

from settings import BASE_IRI, GRAPH_DATA_DIR, ONTOLOGY_DATA_DIR

QUERIES_DIR = Path(__file__).parent / "queries"


def build_ontology():

    # The ontology keeps the prefixes of the candidate graph
    candidates = Graph().parse(GRAPH_DATA_DIR / "candidates.ttl")
    ontology = Graph()
    for prefix, namespace in candidates.namespaces():
        ontology.bind(prefix, namespace)
    ontology.add((URIRef(BASE_IRI + "ontology"), RDF.type, OWL.Ontology))

    # Every query turns one part of the candidate graph into OWL
    for query_path in sorted(QUERIES_DIR.glob("*.rq")):
        query = query_path.read_text(encoding="utf-8")
        ontology += candidates.query(query).graph

    # Save the ontology in Turtle
    output_path = ONTOLOGY_DATA_DIR / "ontology.ttl"
    ontology.serialize(output_path, format="turtle")
    print(f"Built ontology, saved as {output_path}")
