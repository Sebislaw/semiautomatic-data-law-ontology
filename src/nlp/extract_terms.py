import csv
import re
from collections import Counter, defaultdict

from settings import NLP_DATA_DIR, STRUCTURED_DATA_DIR

# A term is a phrase of adjectives, nouns and proper nouns,
TERM_POS = {"ADJ", "NOUN", "PROPN"}
TERM_END_POS = {"NOUN", "PROPN"}

# Term defined in an article, e.g. "‘personal data’ means any information ..."
DEFINITION = re.compile(r"‘([^’]+)’ means (.+)")

# Term defined in brackets, e.g. "natural person (‘data subject’)"
BRACKETED_TERM = re.compile(r"\(‘([^’]+)’\)")


def join_words(words):

    # Hyphen joins words without spaces, e.g. "high-risk"
    return " ".join(words).replace(" - ", "-")


def save_phrase(phrases, phrase):

    while phrase and phrase[-1]["pos"] not in TERM_END_POS:
        phrase.pop()
    if phrase:
        phrases.append(list(phrase))
    phrase.clear()


def find_phrases(tokens):

    phrases = []
    phrase = []
    for token in tokens:
        if phrase and token["unit_id"] != phrase[-1]["unit_id"]:
            save_phrase(phrases, phrase)
        if token["pos"] in TERM_POS or (phrase and token["text"] == "-"):
            phrase.append(token)
        else:
            save_phrase(phrases, phrase)
    save_phrase(phrases, phrase)
    return phrases


def count_forms(phrases):

    # Forms differing only in letter case are one term, e.g. "Personal data"
    forms = defaultdict(Counter)
    for phrase in phrases:
        form = join_words(token["text"] for token in phrase)
        forms[form.lower()][form] += 1
    return forms


def find_definitions(units):

    # Definitions are in the articles, the ‘term’ means form comes first
    articles = [unit for unit in units if unit["part"] == "articles"]
    definitions = {}
    for unit in articles:
        for term, definition in DEFINITION.findall(unit["text"]):
            definitions.setdefault(term, (unit["unit_id"], definition))
    for unit in articles:
        for term in BRACKETED_TERM.findall(unit["text"]):
            definitions.setdefault(term, (unit["unit_id"], ""))
    return definitions


def extract_terms():

    for units_path in sorted(STRUCTURED_DATA_DIR.glob("*.csv")):

        act = units_path.stem
        with open(units_path, encoding="utf-8", newline="") as file:
            units = list(csv.DictReader(file))
        tokens_path = NLP_DATA_DIR / f"{act}_tokens.csv"
        with open(tokens_path, encoding="utf-8", newline="") as file:
            tokens = list(csv.DictReader(file))

        # Phrases the act repeats are candidate terms, named by commonest form
        forms = count_forms(find_phrases(tokens))
        terms = {}
        for key, counter in forms.items():
            if counter.total() > 1:
                terms[key] = {
                    "act": act,
                    "term": counter.most_common(1)[0][0],
                    "frequency": counter.total(),
                    "definition_unit_id": "",
                    "definition": "",
                }

        # Terms defined in the act are kept with their definitions
        for term, (unit_id, definition) in find_definitions(units).items():
            terms[term.lower()] = {
                "act": act,
                "term": term,
                "frequency": forms[term.lower()].total(),
                "definition_unit_id": unit_id,
                "definition": definition,
            }

        # Save every term as a csv row, the most frequent first
        rows = sorted(terms.values(), key=lambda row: -row["frequency"])
        output_path = NLP_DATA_DIR / f"{act}_terms.csv"
        with open(output_path, "w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        print(f"Extracted terms of {act}, saved as {output_path}")
