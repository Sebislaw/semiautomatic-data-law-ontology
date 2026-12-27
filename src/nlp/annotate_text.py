import csv

import spacy

from settings import NLP_DATA_DIR, SPACY_MODEL, STRUCTURED_DATA_DIR


def annotate_unit(unit, doc):

    rows = []
    for sentence_id, sentence in enumerate(doc.sents):
        for token in sentence:
            rows.append(
                {
                    "act": unit["act"],
                    "unit_id": unit["unit_id"],
                    "sentence": sentence_id,
                    "token": token.i,
                    "text": token.text,
                    "lemma": token.lemma_,
                    "pos": token.pos_,
                    "dep": token.dep_,
                    "head": token.head.i,
                    "ent": token.ent_type_,
                }
            )
    return rows


def annotate_structured_text():

    model = spacy.load(SPACY_MODEL)

    for units_path in sorted(STRUCTURED_DATA_DIR.glob("*.csv")):

        # Annotate tokens of every unit
        with open(units_path, encoding="utf-8", newline="") as file:
            units = list(csv.DictReader(file))
        docs = model.pipe(unit["text"] for unit in units)
        rows = []
        for unit, doc in zip(units, docs):
            rows.extend(annotate_unit(unit, doc))

        # Save every token as a csv row
        output_path = NLP_DATA_DIR / f"{units_path.stem}_tokens.csv"
        with open(output_path, "w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        print(f"Annotated {units_path}, saved as {output_path}")
