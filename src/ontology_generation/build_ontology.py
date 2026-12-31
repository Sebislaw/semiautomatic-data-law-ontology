import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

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


def explain_contradiction(ontology_path):

    # ROBOT lists the axioms that leave a class without possible instances
    with TemporaryDirectory() as directory:
        explanation_path = Path(directory) / "explanation.md"
        explaining = [
            "java",
            "-jar",
            ROBOT_PATH,
            "explain",
            "--reasoner=HermiT",
            "--mode=unsatisfiability",
            "--unsatisfiable=root",
            f"--input={ontology_path}",
            f"--explanation={explanation_path}",
        ]
        subprocess.run(explaining, check=True)
        print(explanation_path.read_text(encoding="utf-8"))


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
    # otherwise the axioms that cause them are printed and the pipeline stops
    inferred_path = ONTOLOGY_DATA_DIR / "ontology_inferred.ttl"
    inferred_path.unlink(missing_ok=True)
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
    if subprocess.run(reasoning).returncode:
        explain_contradiction(output_path)
        raise SystemExit("The ontology has contradictions, see above")
    print(f"Reasoned with HermiT, saved as {inferred_path}")
