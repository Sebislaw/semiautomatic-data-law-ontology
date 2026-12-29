import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from settings import FUSEKI_URL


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
