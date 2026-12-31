import subprocess
from pathlib import Path

from rdflib import OWL, RDF, Graph, URIRef

from settings import (
    BASE_IRI,
    CORRECTED_DATA_DIR,
    ONTOLOGY_DATA_DIR,
    ROBOT_PATH,
    VALIDATION_DATA_DIR,
)
from storage.data_status import result_files

QUERIES_DIR = Path(__file__).parent / "queries"


def build_ontology():

    # Validation results of the previous ontology are removed
    for path in result_files(VALIDATION_DATA_DIR):
        path.unlink()

    # The ontology keeps the prefixes of the candidate graph
    candidates = Graph().parse(CORRECTED_DATA_DIR / "corrected_candidates.ttl")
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

    # The HermiT reasoner checks that the ontology has no contradictions,
    # otherwise ROBOT stops the pipeline with an error
    inferred_path = ONTOLOGY_DATA_DIR / "ontology_inferred.ttl"
    reasoning = [
        "java",
        "-jar",
        ROBOT_PATH,
        "reason",
        "--reasoner=HermiT",
        "--include-indirect=true",
        "--remove-redundant-subclass-axioms=false",
        "--exclude-owl-thing=true",
        f"--input={output_path}",
        f"--output={inferred_path}",
    ]
    subprocess.run(reasoning, check=True)
    print(f"Reasoned with HermiT, saved as {inferred_path}")
