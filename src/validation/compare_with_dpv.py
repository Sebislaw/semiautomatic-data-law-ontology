import re
from urllib.parse import unquote

from matplotlib import pyplot
from rdflib import Graph, OWL, RDF, RDFS, SKOS, URIRef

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
COUNT_COLUMNS = [
    "dpv_part",
    "match_count",
    "matched_terms",
    "terms_in_dpv_percent",
    "matched_concepts",
    "dpv_concepts",
    "concepts_found_percent",
]
HIERARCHY_COLUMNS = ["term", "parent_term", "in_dpv"]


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


def percent(part, whole):
    return round(100 * part / whole, 1) if whole else 0


def count_matches(part, matches, terms, concepts):
    matched_terms = len({match["term_iri"] for match in matches})
    matched_concepts = len({match["dpv_iri"] for match in matches})
    return {
        "dpv_part": part,
        "match_count": len(matches),
        "matched_terms": matched_terms,
        "terms_in_dpv_percent": percent(matched_terms, len(terms)),
        "matched_concepts": matched_concepts,
        "dpv_concepts": len(concepts),
        "concepts_found_percent": percent(matched_concepts, len(concepts)),
    }


def draw_bars(labels, values, label, file_name):
    pyplot.bar(labels, values)
    pyplot.ylabel(label)
    pyplot.tight_layout()
    chart_path = VALIDATION_DATA_DIR / file_name
    pyplot.savefig(chart_path)
    pyplot.close()
    print(f"Drew {label}, saved as {chart_path}")


def compare_hierarchy(ontology, dpv, matches):
    # A pair "term is a kind of parent" agrees with DPV when the concept
    # of the parent is broader than the concept of the term, at any level
    matched = {}
    for match in matches:
        concepts = matched.setdefault(URIRef(match["term_iri"]), set())
        concepts.add(URIRef(match["dpv_iri"]))

    rows = []
    for term, parent in ontology.subject_objects(RDFS.subClassOf):
        if term not in matched or parent not in matched:
            continue
        broader = set()
        for concept in matched[term]:
            broader.update(dpv.transitive_objects(concept, SKOS.broader))
        rows.append(
            {
                "term": str(ontology.value(term, SKOS.prefLabel)),
                "parent_term": str(ontology.value(parent, SKOS.prefLabel)),
                "in_dpv": "yes" if broader & matched[parent] else "no",
            }
        )
    rows.sort(key=lambda row: (row["term"], row["parent_term"]))

    hierarchy_path = VALIDATION_DATA_DIR / "dpv_hierarchy.csv"
    write_csv(hierarchy_path, rows, columns=HIERARCHY_COLUMNS)
    print(f"Compared hierarchy with DPV, saved pairs to {hierarchy_path}")
    answers = [row["in_dpv"] for row in rows]
    draw_bars(
        ["in DPV", "not in DPV"],
        [answers.count("yes"), answers.count("no")],
        "Term pairs",
        "dpv_hierarchy.png",
    )


def compare_with_dpv():
    ontology = Graph().parse(
        ONTOLOGY_DATA_DIR / "ontology.ttl", format="turtle"
    )
    local_terms = get_concepts(ontology, OWL.Class, BASE_IRI + "term/")
    dpv = Graph()
    dpv_concepts = []
    matches = []
    counts = []

    for part, url, namespace in DPV_SOURCES:
        graph = Graph().parse(url, format="turtle")
        dpv += graph
        concepts = get_concepts(graph, SKOS.Concept, namespace)
        dpv_concepts.extend(concepts)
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
        counts.append(count_matches(part, part_matches, local_terms, concepts))

    matches_path = VALIDATION_DATA_DIR / "dpv_matches.csv"
    write_csv(matches_path, matches, columns=MATCH_COLUMNS)
    print(f"Compared ontology terms with DPV, saved matches to {matches_path}")

    draw_bars(
        [row["dpv_part"] for row in counts],
        [row["concepts_found_percent"] for row in counts],
        "DPV concepts found [%]",
        "dpv_matches.png",
    )
    counts.append(count_matches("All DPV", matches, local_terms, dpv_concepts))
    counts_path = VALIDATION_DATA_DIR / "dpv_counts.csv"
    write_csv(counts_path, counts, columns=COUNT_COLUMNS)
    print(f"Saved DPV match counts to {counts_path}")

    compare_hierarchy(ontology, dpv, matches)
