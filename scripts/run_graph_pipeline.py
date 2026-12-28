import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from graph_construction.build_graph import build_candidate_graph  # noqa: E402


def main() -> None:
    build_candidate_graph()


if __name__ == "__main__":
    main()
