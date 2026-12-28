import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from external_data_enrichement.link_wordnet import (  # noqa: E402
    link_terms_to_wordnet,
)


def main() -> None:
    link_terms_to_wordnet()


if __name__ == "__main__":
    main()
