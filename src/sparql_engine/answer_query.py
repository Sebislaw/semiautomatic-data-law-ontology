from settings import ANSWERS_DATA_DIR, BASE_IRI
from storage.csv_files import write_csv
from storage.fuseki import run_query


def read_value(cell):

    value = cell["value"]
    if cell["type"] == "uri" and value.startswith(BASE_IRI):
        return value.removeprefix(BASE_IRI).replace("/", ":", 1)
    return value


def answer_query(query_path):

    query = query_path.read_text(encoding="utf-8")
    rows = [
        {name: read_value(cell) for name, cell in row.items()}
        for row in run_query(query)
    ]
    if not rows:
        print(f"No answer to {query_path}")
        return

    # Save every row of the answer as a csv row
    output_path = ANSWERS_DATA_DIR / f"{query_path.stem}.csv"
    write_csv(output_path, rows)
    print(f"Answered {query_path}, saved as {output_path}")
