import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from correction.correct_graph import correct_candidate_graph  # noqa: E402
from etl.clean_text import clean_extracted_text  # noqa: E402
from etl.extract_text import extract_text_from_pdf  # noqa: E402
from etl.structure_text import structure_cleaned_text  # noqa: E402
from external_data_enrichement.link_wordnet import (  # noqa: E402
    link_terms_to_wordnet,
)
from graph_construction.build_graph import build_candidate_graph  # noqa: E402
from nlp.annotate_text import annotate_structured_text  # noqa: E402
from nlp.extract_terms import extract_terms  # noqa: E402
from nlp.find_references import find_references  # noqa: E402
from ontology_generation.build_ontology import build_ontology  # noqa: E402
from storage.fuseki import fuseki_is_on, upload_graphs  # noqa: E402


def main() -> None:
    extract_text_from_pdf()
    clean_extracted_text()
    structure_cleaned_text()
    annotate_structured_text()
    find_references()
    extract_terms()
    link_terms_to_wordnet()
    build_candidate_graph()
    correct_candidate_graph()
    build_ontology()

    if fuseki_is_on():
        upload_graphs()


if __name__ == "__main__":
    main()
