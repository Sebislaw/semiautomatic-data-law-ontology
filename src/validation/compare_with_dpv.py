import re
from urllib.parse import unquote

from matplotlib import pyplot
from rdflib import Graph, OWL, RDF, SKOS

from settings import BASE_IRI, ONTOLOGY_DATA_DIR, VALIDATION_DATA_DIR
from storage.csv_files import write_csv

DPV_SOURCES = [
    (
        "DPV Core",
        "https://w3c-cg.github.io/dpv/2.3/dpv/dpv.ttl",
        "https://w3id.org/dpv#",
    ),
    (
        "DPV GDPR",
        "https://w3c-cg.github.io/dpv/2.3/legal/eu/gdpr/eu-gdpr.ttl",
        "https://w3id.org/dpv/legal/eu/gdpr#",
    ),
    (
        "DPV AI Act",
        "https://w3c-cg.github.io/dpv/2.3/legal/eu/aiact/eu-aiact.ttl",
        "https://w3id.org/dpv/legal/eu/aiact#",
    ),
]
MATCH_COLUMNS = [
    "term",
    "term_iri",
    "dpv_part",
    "dpv_concept",
    "dpv_iri",
]
COUNT_COLUMNS = ["dpv_part", "match_count"]


def normalize_name(name):
    return " ".join(name.casefold().split())


def iri_name(iri):
    name = unquote(re.split(r"[#/]", str(iri))[-1])
    name = re.sub(
        r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])",
        " ",
        name,
    )
    return normalize_name(name.replace("_", " "))


def get_concepts(graph, rdf_type, namespace):
    concepts = []

    for iri in graph.subjects(RDF.type, rdf_type):
        if not str(iri).startswith(namespace):
            continue
        labels = sorted(
            {str(label) for label in graph.objects(iri, SKOS.prefLabel)},
            key=str.casefold,
        )
        if not labels:
            continue
        concepts.append(
            {
                "name": labels[0],
                "iri": str(iri),
                "names": {normalize_name(label) for label in labels}
                | {iri_name(iri)},
            }
        )
    return sorted(
        concepts,
        key=lambda concept: (concept["name"].casefold(), concept["iri"]),
    )


def compare_with_dpv():
    ontology = Graph().parse(
        ONTOLOGY_DATA_DIR / "ontology.ttl", format="turtle"
    )
    local_terms = get_concepts(ontology, OWL.Class, BASE_IRI + "term/")
    matches = []
    counts = []

    for part, url, namespace in DPV_SOURCES:
        graph = Graph().parse(url, format="turtle")
        concepts = get_concepts(graph, SKOS.Concept, namespace)
        part_matches = []
        for term in local_terms:
            for concept in concepts:
                if term["names"].isdisjoint(concept["names"]):
                    continue
                part_matches.append(
                    {
                        "term": term["name"],
                        "term_iri": term["iri"],
                        "dpv_part": part,
                        "dpv_concept": concept["name"],
                        "dpv_iri": concept["iri"],
                    }
                )
        matches.extend(part_matches)
        counts.append({"dpv_part": part, "match_count": len(part_matches)})

    matches_path = VALIDATION_DATA_DIR / "dpv_matches.csv"
    write_csv(matches_path, matches, columns=MATCH_COLUMNS)
    print(f"Compared ontology terms with DPV, saved matches to {matches_path}")

    counts_path = VALIDATION_DATA_DIR / "dpv_counts.csv"
    write_csv(counts_path, counts, columns=COUNT_COLUMNS)
    print(f"Saved DPV match counts to {counts_path}")

    pyplot.bar(
        [row["dpv_part"] for row in counts],
        [row["match_count"] for row in counts],
    )
    pyplot.ylabel("Matches")
    pyplot.tight_layout()
    chart_path = VALIDATION_DATA_DIR / "dpv_matches.png"
    pyplot.savefig(chart_path)
    pyplot.close()
    print(f"Drew DPV match counts, saved as {chart_path}")
