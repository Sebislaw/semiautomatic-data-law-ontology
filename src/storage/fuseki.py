import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from settings import (
    BASE_IRI,
    CORRECTED_DATA_DIR,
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
        CORRECTED_DATA_DIR / "candidates.ttl",
        ONTOLOGY_DATA_DIR / "ontology.ttl",
        ONTOLOGY_DATA_DIR / "ontology_inferred.ttl",
    ]
    for path in paths:
        name = f"{BASE_IRI}{path.parent.name}/{path.stem}"
        upload_graph(path, name)
        print(f"Uploaded {path} to Fuseki as {name}")
