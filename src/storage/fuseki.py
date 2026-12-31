import json
import subprocess
import time
from urllib.error import URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

from settings import (
    BASE_IRI,
    CORRECTED_DATA_DIR,
    FUSEKI_DIR,
    FUSEKI_URL,
    GRAPH_DATA_DIR,
    ONTOLOGY_DATA_DIR,
)


def upload_graph(path, name):

    # Sending a graph replaces the graph of that name in Fuseki
    request = Request(
        f"{FUSEKI_URL}/data?{urlencode({'graph': name})}",
        data=path.read_bytes(),
        headers={"Content-Type": "text/turtle"},
        method="PUT",
    )
    urlopen(request).close()


def run_query(query):

    # Rows of a SELECT query, read from the SPARQL results in JSON
    request = Request(
        f"{FUSEKI_URL}/query",
        data=urlencode({"query": query}).encode(),
        headers={"Accept": "application/sparql-results+json"},
    )
    with urlopen(request) as response:
        return json.load(response)["results"]["bindings"]


def upload_graphs():

    # Every graph saved by the pipeline is named by its folder and file,
    # e.g. http://example.org/data-law/graph/candidates
    paths = [
        GRAPH_DATA_DIR / "candidates.ttl",
        CORRECTED_DATA_DIR / "corrected_candidates.ttl",
        ONTOLOGY_DATA_DIR / "ontology.ttl",
        ONTOLOGY_DATA_DIR / "ontology_inferred.ttl",
    ]
    for path in paths:
        if not path.is_file():
            continue
        name = f"{BASE_IRI}{path.parent.name}/{path.stem}"
        upload_graph(path, name)
        print(f"Uploaded {path} to Fuseki as {name}")


def clear_graphs():

    request = Request(
        f"{FUSEKI_URL}/update",
        data=urlencode({"update": "CLEAR ALL"}).encode(),
    )
    urlopen(request).close()


def fuseki_is_on():

    try:
        urlopen(f"{FUSEKI_URL}/query?{urlencode({'query': 'ASK {}'})}").close()
        return True
    except URLError:
        return False


def start_fuseki():

    # --mem keeps the graphs in memory, --update allows uploading them
    command = [
        "java",
        "-cp",
        "fuseki-server.jar",
        "org.apache.jena.fuseki.main.cmds.FusekiServerUICmd",
        "--update",
        "--mem",
        urlparse(FUSEKI_URL).path,
    ]
    server = subprocess.Popen(command, cwd=FUSEKI_DIR)
    while not fuseki_is_on():
        if server.poll() is not None:
            raise RuntimeError("Fuseki did not start, see its log above")
        time.sleep(1)
    upload_graphs()
    return server


def turn_fuseki_on():

    server = start_fuseki()
    print(f"Fuseki is on at {FUSEKI_URL}, Ctrl+C turns it off")

    # Ctrl+C stops the server too
    try:
        server.wait()
    except KeyboardInterrupt:
        server.wait()
    print("Fuseki is off")
