import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from correction.correct_graph import correct_candidate_graph  # noqa: E402
from ontology_generation.build_ontology import build_ontology  # noqa: E402
from storage.fuseki import fuseki_is_on, upload_graphs  # noqa: E402


def main() -> None:
    correct_candidate_graph()
    build_ontology()

    if fuseki_is_on():
        upload_graphs()


if __name__ == "__main__":
    main()
