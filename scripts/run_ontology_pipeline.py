import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ontology_generation.build_ontology import build_ontology  # noqa: E402


def main() -> None:
    build_ontology()


if __name__ == "__main__":
    main()
