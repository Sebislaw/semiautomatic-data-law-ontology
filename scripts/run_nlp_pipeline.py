import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from nlp.annotate_text import annotate_structured_text  # noqa: E402


def main() -> None:
    annotate_structured_text()


if __name__ == "__main__":
    main()
