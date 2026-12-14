import re
import tomllib

from settings import CLEANED_DATA_DIR, CLEANING_RULES_PATH, EXTRACTED_DATA_DIR


def clean_page(page, cut_page_from, remove_lines):

    kept_lines = []
    for line in page.splitlines():
        # Replace every run of whitespace characters with a single space
        line = " ".join(line.split())
        if any(re.match(rule, line) for rule in cut_page_from):
            break
        if any(re.match(rule, line) for rule in remove_lines):
            continue
        kept_lines.append(line)

    return "\n".join(kept_lines)


def clean_extracted_text():

    with open(CLEANING_RULES_PATH, "rb") as file:
        rules = tomllib.load(file)

    for text_path in sorted(EXTRACTED_DATA_DIR.glob("*.txt")):

        # Apply cleaning rules of the act
        act_rules = rules[text_path.stem]
        pages = text_path.read_text(encoding="utf-8").split("\f")
        cleaned_pages = [
            clean_page(
                page, act_rules["cut_page_from"], act_rules["remove_lines"]
            )
            for page in pages
        ]
        text = "\n".join(cleaned_pages)

        # Join words split between lines with a soft hyphen
        text = text.replace("­\n", "")

        # Join words split between lines with a hyphen
        text = text.replace("-\n", "-")

        # Save cleaned text
        output_path = CLEANED_DATA_DIR / f"{text_path.stem}.txt"
        output_path.write_text(text, encoding="utf-8")
        print(f"Cleaned {text_path}, saved as {output_path}")
