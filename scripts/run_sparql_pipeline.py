import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sparql_engine.answer_query import answer_query  # noqa: E402


def main() -> None:
    answer_query(Path(sys.argv[1]))


if __name__ == "__main__":
    main()
