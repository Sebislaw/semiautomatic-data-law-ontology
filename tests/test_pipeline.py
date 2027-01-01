import subprocess
import sys
from pathlib import Path

from rdflib import Graph
from rdflib.plugins import sparql

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from settings import ONTOLOGY_DATA_DIR, PROJECT_ROOT  # noqa: E402

sparql.SPARQL_LOAD_GRAPHS = False

# Values each competency query has to return, taken from the acts
EXPECTED_VALUES = {
    "definition": {
        "GDPR, article 4, point 1",
        "AI_Act, article 3, point 50",
    },
    "relations": {"http://example.org/data-law/term/authority"},
    "references": {"GDPR, article 51"},
    "common_terms": {"personal data"},
    "narrower_terms": {"supervisory authority"},
}


def test_pipeline_answers_competency_questions() -> None:

    subprocess.run(
        [sys.executable, PROJECT_ROOT / "scripts" / "run_pipeline.py"],
        check=True,
    )
    ontology = Graph().parse(ONTOLOGY_DATA_DIR / "ontology_inferred.ttl")

    for name, expected in EXPECTED_VALUES.items():
        query_path = PROJECT_ROOT / "tests" / "competency" / f"{name}.rq"
        rows = ontology.query(query_path.read_text(encoding="utf-8"))
        # Grouped units come back as one "; " separated value
        values = {
            value for row in rows for cell in row for value in cell.split("; ")
        }
        assert expected <= values, name
