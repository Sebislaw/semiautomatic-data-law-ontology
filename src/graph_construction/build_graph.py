import csv
from collections import Counter, defaultdict
from urllib.parse import quote

from nltk.corpus import wordnet
from rdflib import (
    DCTERMS,
    RDF,
    RDFS,
    SKOS,
    BNode,
    Graph,
    Literal,
    Namespace,
    URIRef,
)

from settings import (
    BASE_IRI,
    ENRICHED_DATA_DIR,
    GRAPH_DATA_DIR,
    STRUCTURED_DATA_DIR,
)

TERM = Namespace(BASE_IRI + "term/")
UNIT = Namespace(BASE_IRI + "unit/")
PROVISION = Namespace(BASE_IRI + "provision/")
ACT = Namespace(BASE_IRI + "act/")
WORDNET = Namespace(BASE_IRI + "wordnet/")
TERMS_SCHEME = URIRef(BASE_IRI + "terms")
WORDNET_SCHEME = URIRef(BASE_IRI + "wordnet")


def normalize_term(term):

    # Letter case and plural of the last word do not change a term,
    # e.g. "AI systems" is "ai system"
    words = term.lower().split()
    words[-1] = wordnet.morphy(words[-1], wordnet.NOUN) or words[-1]
    return " ".join(words)


def term_iri(term):

    # IRIs cannot contain spaces and special characters
    return TERM[quote(term.replace(" ", "_"))]


def unit_iri(act, unit_id):

    return UNIT[f"{act}_{unit_id}"]


def provision_iri(act, kind, number):

    return PROVISION[f"{act}_{kind}_{number}"]


def read_terms():

    # Rows of both acts grouped by their term
    rows_of_term = defaultdict(list)
    for terms_path in sorted(ENRICHED_DATA_DIR.glob("*_terms.csv")):
        with open(terms_path, encoding="utf-8", newline="") as file:
            for row in csv.DictReader(file):
                rows_of_term[normalize_term(row["term"])].append(row)
    return rows_of_term


def add_concepts(graph, rows_of_term):

    graph.add((TERMS_SCHEME, RDF.type, SKOS.ConceptScheme))
    for term, rows in rows_of_term.items():
        concept = term_iri(term)
        graph.add((concept, RDF.type, SKOS.Concept))
        graph.add((concept, SKOS.inScheme, TERMS_SCHEME))

        # The most frequent form is the preferred label, others alternative
        forms = Counter()
        for row in rows:
            forms[row["term"]] += int(row["frequency"])
        preferred, *alternatives = [form for form, _ in forms.most_common()]
        graph.add((concept, SKOS.prefLabel, Literal(preferred, lang="en")))
        for form in alternatives:
            graph.add((concept, SKOS.altLabel, Literal(form, lang="en")))

        # Acts in which the term occurs
        for act in {row["act"] for row in rows}:
            graph.add((concept, DCTERMS.source, ACT[act]))


def add_units(graph):

    for units_path in sorted(STRUCTURED_DATA_DIR.glob("*.csv")):
        act = units_path.stem
        with open(units_path, encoding="utf-8", newline="") as file:
            units = list(csv.DictReader(file))

        for unit in units:

            # Label from the position in the act: GDPR, article 4, point 21
            node = unit_iri(act, unit["unit_id"])
            names = ["recital", "article", "annex", "paragraph", "point"]
            position = [f"{name} {unit[name]}" for name in names if unit[name]]
            label = ", ".join([act, *(position or [unit["part"]])])
            graph.add((node, RDFS.label, Literal(label)))

            # References point to articles and annexes, so they contain their
            # units, other units are parts of the act
            if unit["article"] or unit["annex"]:
                kind = "article" if unit["article"] else "annex"
                provision = provision_iri(act, kind, unit[kind])
                label = f"{act}, {kind} {unit[kind]}"
                graph.add((node, DCTERMS.isPartOf, provision))
                graph.add((provision, RDFS.label, Literal(label)))
                graph.add((provision, DCTERMS.isPartOf, ACT[act]))
            else:
                graph.add((node, DCTERMS.isPartOf, ACT[act]))


def add_definitions(graph, rows_of_term):

    # A definition is a node with its text and source unit, as a term can be
    # defined by several acts; a term defined in brackets has no own text
    for term, rows in rows_of_term.items():
        for row in rows:
            if row["definition_unit_id"]:
                definition = BNode()
                source = unit_iri(row["act"], row["definition_unit_id"])
                graph.add((term_iri(term), SKOS.definition, definition))
                graph.add((definition, DCTERMS.source, source))
                if row["definition"]:
                    text = Literal(row["definition"], lang="en")
                    graph.add((definition, RDF.value, text))


def add_sense(graph, synset):

    # A WordNet sense
    sense = WORDNET[quote(synset)]
    word = synset.rsplit(".", 2)[0].replace("_", " ")
    graph.add((sense, RDF.type, SKOS.Concept))
    graph.add((sense, SKOS.inScheme, WORDNET_SCHEME))
    graph.add((sense, SKOS.prefLabel, Literal(word, lang="en")))
    return sense


def add_wordnet(graph, rows_of_term):

    graph.add((WORDNET_SCHEME, RDF.type, SKOS.ConceptScheme))
    for term, rows in rows_of_term.items():
        for row in rows:
            if not row["wordnet_synset"]:
                continue

            # The sense with its WordNet description and broader sense
            sense = add_sense(graph, row["wordnet_synset"])
            text = Literal(row["wordnet_definition"], lang="en")
            graph.add((sense, SKOS.definition, text))
            if row["wordnet_hypernym"]:
                broader = add_sense(graph, row["wordnet_hypernym"])
                graph.add((sense, SKOS.broader, broader))

            # The sense of the whole term is close to it,
            # the sense of its last word is broader
            whole_term = row["wordnet_word"] == row["term"].replace(" ", "_")
            match = SKOS.closeMatch if whole_term else SKOS.broadMatch
            graph.add((term_iri(term), match, sense))


def build_candidate_graph():

    graph = Graph()
    graph.bind("term", TERM)
    graph.bind("unit", UNIT)
    graph.bind("provision", PROVISION)
    graph.bind("act", ACT)
    graph.bind("wordnet", WORDNET)

    rows_of_term = read_terms()
    add_concepts(graph, rows_of_term)
    add_units(graph)
    add_definitions(graph, rows_of_term)
    add_wordnet(graph, rows_of_term)

    # Save the graph in Turtle
    output_path = GRAPH_DATA_DIR / "candidates.ttl"
    graph.serialize(output_path, format="turtle")
    print(f"Built candidate graph, saved as {output_path}")
