import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from correction.correct_graph import correct_candidate_graph  # noqa: E402


def main() -> None:
    correct_candidate_graph()


if __name__ == "__main__":
    main()
