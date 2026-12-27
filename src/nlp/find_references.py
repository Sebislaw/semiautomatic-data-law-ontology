import csv
import re

from settings import NLP_DATA_DIR, STRUCTURED_DATA_DIR

# Number of an EU act, e.g. "2016/679"
ACT_NUMBER = r"\d+/\d+"

# Citation of an EU act, e.g. "Regulation (EU) 2016/679", "Directive 95/46/EC"
ACT = (
    r"(?:Regulation|Directive|Decision)"
    rf"(?: \([\w, ]+\))?(?: No)? {ACT_NUMBER}(?:/[A-Z]+)?"
)

# Reference to an article of this act or of the act cited after it,
# to an annex of this act, or to another act
REFERENCE = re.compile(
    rf"Articles? (?P<article>\d+)(?:\(\d+\))*(?: of (?P<article_act>{ACT}))?"
    rf"|Annex (?P<annex>[IVXLC]+)\b"
    rf"|(?P<act>{ACT})"
)


def find_unit_references(unit, act_names):

    rows = []
    for match in REFERENCE.finditer(unit["text"]):
        cited_act = match["article_act"] or match["act"]
        if cited_act:
            number = re.search(ACT_NUMBER, cited_act).group()
            target_act = act_names.get(number, cited_act)
        else:
            target_act = unit["act"]
        rows.append(
            {
                "act": unit["act"],
                "unit_id": unit["unit_id"],
                "reference": match.group(),
                "target_act": target_act,
                "target_article": match["article"],
                "target_annex": match["annex"],
            }
        )
    return rows


def find_references():

    acts = {}
    for units_path in sorted(STRUCTURED_DATA_DIR.glob("*.csv")):
        with open(units_path, encoding="utf-8", newline="") as file:
            acts[units_path.stem] = list(csv.DictReader(file))

    # Act names by numbers, taken from titles at the start of the preambles,
    act_names = {
        re.search(ACT_NUMBER, units[0]["text"]).group(): act
        for act, units in acts.items()
    }

    for act, units in acts.items():

        # Find references in every unit
        rows = []
        for unit in units:
            rows.extend(find_unit_references(unit, act_names))

        # Save every reference as a csv row
        output_path = NLP_DATA_DIR / f"{act}_references.csv"
        with open(output_path, "w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        print(f"Found references in {act}, saved as {output_path}")
