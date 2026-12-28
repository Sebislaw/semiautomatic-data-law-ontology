import csv
from collections import Counter, defaultdict
from itertools import groupby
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

from nlp.extract_terms import find_phrases, join_words
from settings import (
    BASE_IRI,
    ENRICHED_DATA_DIR,
    GRAPH_DATA_DIR,
    NLP_DATA_DIR,
    STRUCTURED_DATA_DIR,
)

TERM = Namespace(BASE_IRI + "term/")
UNIT = Namespace(BASE_IRI + "unit/")
PROVISION = Namespace(BASE_IRI + "provision/")
ACT = Namespace(BASE_IRI + "act/")
WORDNET = Namespace(BASE_IRI + "wordnet/")
RELATION = Namespace(BASE_IRI + "relation/")
TERMS_SCHEME = URIRef(BASE_IRI + "terms")
WORDNET_SCHEME = URIRef(BASE_IRI + "wordnet")


def normalize_term(term):

    # Letter case and plural of the last word do not change a term,
    # e.g. "AI systems" is "ai system"
    words = term.lower().split()
    words[-1] = wordnet.morphy(words[-1], wordnet.NOUN) or words[-1]
    return " ".join(words)


def iri(namespace, name):

    # IRIs cannot contain spaces and special characters
    return namespace[quote(name.replace(" ", "_"))]


def term_iri(term):

    return iri(TERM, term)


def act_iri(act):

    return iri(ACT, act)


def unit_iri(act, unit_id):

    return UNIT[f"{act}_{unit_id}"]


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
            graph.add((concept, DCTERMS.source, act_iri(act)))


def add_provision(graph, act, kind, number):

    # An article or an annex is a part of its act
    provision = iri(PROVISION, f"{act}_{kind}_{number}")
    label = f"{act}, {kind} {number}"
    graph.add((provision, RDFS.label, Literal(label)))
    graph.add((provision, DCTERMS.isPartOf, act_iri(act)))
    return provision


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
                provision = add_provision(graph, act, kind, unit[kind])
                graph.add((node, DCTERMS.isPartOf, provision))
            else:
                graph.add((node, DCTERMS.isPartOf, act_iri(act)))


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
    sense = iri(WORDNET, synset)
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


def find_unit_relations(tokens, terms):

    # Term ending at a token, found with the same rule as the terms
    term_at = {}
    for phrase in find_phrases(tokens):
        term = normalize_term(join_words(token["text"] for token in phrase))
        if term in terms:
            term_at[phrase[-1]["token"]] = term

    # A verb whose subject and direct object are terms
    relations = []
    for verb in tokens:
        if verb["pos"] != "VERB":
            continue
        terms_of = defaultdict(list)
        for token in tokens:
            if token["head"] == verb["token"] and token["token"] in term_at:
                terms_of[token["dep"]].append(term_at[token["token"]])
        for subject_term in terms_of["nsubj"]:
            for object_term in terms_of["dobj"]:
                relations.append((subject_term, verb["lemma"], object_term))
    return relations


def add_relations(graph, rows_of_term):

    # Units in which every relation is found
    sources_of_relation = defaultdict(set)
    for tokens_path in sorted(NLP_DATA_DIR.glob("*_tokens.csv")):
        act = tokens_path.stem.removesuffix("_tokens")
        with open(tokens_path, encoding="utf-8", newline="") as file:
            tokens = list(csv.DictReader(file))
        units = groupby(tokens, key=lambda token: token["unit_id"])
        for unit_id, unit_tokens in units:
            relations = find_unit_relations(list(unit_tokens), rows_of_term)
            for relation in relations:
                sources_of_relation[relation].add(unit_iri(act, unit_id))

    for relation, sources in sources_of_relation.items():
        subject_term, verb, object_term = relation
        subject_concept = term_iri(subject_term)
        predicate = iri(RELATION, verb)
        object_concept = term_iri(object_term)
        graph.add((predicate, RDF.type, RDF.Property))
        graph.add((subject_concept, predicate, object_concept))

        # A statement about the relation names its source units
        statement = BNode()
        graph.add((statement, RDF.type, RDF.Statement))
        graph.add((statement, RDF.subject, subject_concept))
        graph.add((statement, RDF.predicate, predicate))
        graph.add((statement, RDF.object, object_concept))
        for source in sources:
            graph.add((statement, DCTERMS.source, source))


def add_references(graph):

    for references_path in sorted(NLP_DATA_DIR.glob("*_references.csv")):
        act = references_path.stem.removesuffix("_references")
        with open(references_path, encoding="utf-8", newline="") as file:
            references = list(csv.DictReader(file))

        for reference in references:

            # A cited act is named by its citation, e.g. Directive 95/46/EC
            target_act = reference["target_act"]
            graph.add((act_iri(target_act), RDFS.label, Literal(target_act)))

            # A unit refers to an article, an annex or a whole act
            if reference["target_article"]:
                number = reference["target_article"]
                target = add_provision(graph, target_act, "article", number)
            elif reference["target_annex"]:
                number = reference["target_annex"]
                target = add_provision(graph, target_act, "annex", number)
            else:
                target = act_iri(target_act)
            source = unit_iri(act, reference["unit_id"])
            graph.add((source, DCTERMS.references, target))


def build_candidate_graph():

    graph = Graph()
    graph.bind("term", TERM)
    graph.bind("unit", UNIT)
    graph.bind("provision", PROVISION)
    graph.bind("act", ACT)
    graph.bind("wordnet", WORDNET)
    graph.bind("relation", RELATION)

    rows_of_term = read_terms()
    add_concepts(graph, rows_of_term)
    add_units(graph)
    add_definitions(graph, rows_of_term)
    add_wordnet(graph, rows_of_term)
    add_relations(graph, rows_of_term)
    add_references(graph)

    # Save the graph in Turtle
    output_path = GRAPH_DATA_DIR / "candidates.ttl"
    graph.serialize(output_path, format="turtle")
    print(f"Built candidate graph, saved as {output_path}")
