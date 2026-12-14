import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from etl.clean_text import clean_extracted_text  # noqa: E402
from etl.extract_text import extract_text_from_pdf  # noqa: E402
from etl.structure_text import structure_cleaned_text  # noqa: E402


def main() -> None:
    extract_text_from_pdf()
    clean_extracted_text()
    structure_cleaned_text()


if __name__ == "__main__":
    main()
