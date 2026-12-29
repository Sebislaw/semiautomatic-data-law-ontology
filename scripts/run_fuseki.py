import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from storage.fuseki import turn_fuseki_on  # noqa: E402


def main() -> None:
    turn_fuseki_on()


if __name__ == "__main__":
    main()
