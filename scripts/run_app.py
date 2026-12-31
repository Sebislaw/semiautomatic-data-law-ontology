import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import uvicorn  # noqa: E402
from storage.fuseki import start_fuseki  # noqa: E402


def main() -> None:

    # One switch for the whole project, Ctrl+C turns both servers off
    server = start_fuseki()
    try:
        uvicorn.run("api.app:app", host="127.0.0.1", port=8000)
    except KeyboardInterrupt:
        pass
    finally:
        server.terminate()
        server.wait()
    print("Fuseki and the web application are off")


if __name__ == "__main__":
    main()
