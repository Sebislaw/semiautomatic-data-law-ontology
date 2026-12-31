import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from validation.compare_with_dpv import compare_with_dpv  # noqa: E402
from validation.diff_ontology import diff_ontology  # noqa: E402
from validation.measure_ontology import measure_ontology  # noqa: E402


def main() -> None:
    measure_ontology()
    diff_ontology()
    compare_with_dpv()


if __name__ == "__main__":
    main()
