import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from storage.fuseki import upload_graphs  # noqa: E402


def main() -> None:
    upload_graphs()


if __name__ == "__main__":
    main()
