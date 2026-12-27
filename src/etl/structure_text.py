import csv
import re
import tomllib

from settings import (
    CLEANED_DATA_DIR,
    STRUCTURE_RULES_PATH,
    STRUCTURED_DATA_DIR,
)

# Parts of an act in order of appearance and the units of each part,
# from the largest to the smallest
PARTS = {
    "preamble": [],
    "recitals": ["recital"],
    "articles": ["chapter", "section", "article", "paragraph", "point"],
    "signatures": [],
    "annexes": ["annex", "paragraph", "point"],
}

# Units whose line is followed by a one-line title
TITLED_UNITS = ["chapter", "section", "article", "annex"]

COLUMNS = [
    "act",
    "unit_id",
    "part",
    "recital",
    "chapter",
    "chapter_title",
    "section",
    "section_title",
    "article",
    "article_title",
    "annex",
    "annex_title",
    "paragraph",
    "point",
    "text",
]


def match_part(line, rules):

    for part in PARTS:
        if part in rules and re.match(rules[part], line):
            return part
    return None


def match_unit(line, units, rules):

    for unit in units:
        match = re.match(rules[unit], line)
        if match:
            return unit, match
    return None, None


def save_unit(rows, position, unit_lines):

    if unit_lines:
        rows.append({**position, "text": " ".join(unit_lines)})
        unit_lines.clear()


def structure_act(text, rules):

    rows = []
    position = {"part": "preamble"}
    unit_lines = []
    titled_unit = None

    for line in text.splitlines():

        # Line after a chapter, section, article or annex line is its title,
        # next lines starting with a lowercase letter continue the title
        if titled_unit:
            title = f"{titled_unit}_title"
            if title not in position:
                position[title] = line
                continue
            if line[0].islower():
                position[title] += " " + line
                continue
            titled_unit = None

        # New part ends the current unit and clears the position
        part = match_part(line, rules)
        if part and part != position["part"]:
            save_unit(rows, position, unit_lines)
            position = {"part": part}

        # New unit ends the current unit and clears all smaller units
        units = PARTS[position["part"]]
        unit, match = match_unit(line, units, rules)
        if unit:
            save_unit(rows, position, unit_lines)
            position[unit] = match.group(1)
            smaller_units_start = units.index(unit) + 1
            for smaller_unit in units[smaller_units_start:]:
                position.pop(smaller_unit, None)
                position.pop(f"{smaller_unit}_title", None)
            if unit in TITLED_UNITS:
                titled_unit = unit
                position.pop(f"{unit}_title", None)
                continue
            text_start = match.end()
            line = line[text_start:]

        # Other lines continue the text of the current unit
        if line:
            unit_lines.append(line)

    save_unit(rows, position, unit_lines)
    return rows


def structure_cleaned_text():

    with open(STRUCTURE_RULES_PATH, "rb") as file:
        rules = tomllib.load(file)

    for text_path in sorted(CLEANED_DATA_DIR.glob("*.txt")):

        # Divide the act into units
        act = text_path.stem
        text = text_path.read_text(encoding="utf-8")
        rows = structure_act(text, rules[act])

        # Save every unit as a csv row
        output_path = STRUCTURED_DATA_DIR / f"{act}.csv"
        with open(output_path, "w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=COLUMNS, restval="")
            writer.writeheader()
            writer.writerows(
                {"act": act, "unit_id": unit_id, **row}
                for unit_id, row in enumerate(rows)
            )
        print(f"Structured {text_path}, saved as {output_path}")
