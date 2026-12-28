import csv

from nltk.corpus import wordnet

from settings import ENRICHED_DATA_DIR, NLP_DATA_DIR


def find_synset(term):

    # WordNet writes multi-word entries with underscores: data_processing
    # A term missing in WordNet is looked up by its last word, the main noun
    # of an English noun phrase, e.g. "authority" in "supervisory authority"
    for word in [term.replace(" ", "_"), term.split()[-1]]:
        synsets = wordnet.synsets(word, pos=wordnet.NOUN)
        if synsets:
            # Senses are ordered from the most frequent
            return word, synsets[0]
    return "", None


def link_term(term):

    word, synset = find_synset(term)
    hypernyms = synset.hypernyms() if synset else []
    return {
        "wordnet_word": word,
        "wordnet_synset": synset.name() if synset else "",
        "wordnet_definition": synset.definition() if synset else "",
        "wordnet_hypernym": hypernyms[0].name() if hypernyms else "",
    }


def link_terms_to_wordnet():

    for terms_path in sorted(NLP_DATA_DIR.glob("*_terms.csv")):

        # Link every term to WordNet
        with open(terms_path, encoding="utf-8", newline="") as file:
            terms = list(csv.DictReader(file))
        rows = [{**term, **link_term(term["term"])} for term in terms]

        # Save every term with its WordNet columns as a csv row
        output_path = ENRICHED_DATA_DIR / terms_path.name
        with open(output_path, "w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        print(f"Linked {terms_path} to WordNet, saved as {output_path}")
