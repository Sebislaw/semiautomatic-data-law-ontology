import shutil
import subprocess
import sys
from html import escape
from pathlib import Path
from urllib.error import HTTPError, URLError

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from rdflib import BNode, Graph, URIRef

from correction.correct_graph import read_values

from settings import (
    CORRECTION_RULES_PATH,
    GRAPH_DATA_DIR,
    PROJECT_ROOT,
    RAW_DATA_DIR,
    VALIDATION_DATA_DIR,
)
from storage.clear_pipeline_data import PIPELINE_FILES, clear_pipeline_data
from storage.csv_files import read_csv, write_csv
from storage.fuseki import run_query

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.mount(
    "/validation-results",
    StaticFiles(directory=VALIDATION_DATA_DIR),
    name="validation-results",
)
TABS = {
    "input": "Input data",
    "correction": "Correction",
    "sparql": "SPARQL",
    "validation": "Validation",
}
CORRECTION_COLUMNS = ["action", "subject", "predicate", "object"]


def save_correction(action, values, graph):
    rule = {"action": action}
    rule.update(
        {
            column: (
                values[column].n3(graph.namespace_manager)
                if column in values
                else ""
            )
            for column in CORRECTION_COLUMNS[1:]
        }
    )
    rules = read_csv(CORRECTION_RULES_PATH)
    if rule not in rules:
        rules.append(rule)
        write_csv(CORRECTION_RULES_PATH, rules, CORRECTION_COLUMNS)


def correction_form(action, fields, button):
    return (
        '<form action="/correction" method="post">'
        f'<input type="hidden" name="action" value="{action}">'
        f'{fields}<button type="submit">{button}</button></form>'
    )


def render_correction(search):
    search = search.strip()
    content = ["<h1>Correction</h1>"]
    if not (GRAPH_DATA_DIR / "candidates.ttl").is_file():
        return "".join(content) + "<p>Candidate graph not found.</p>"

    content.append(
        "<h2>Candidate graph</h2>"
        '<form action="/" method="get">'
        '<input type="hidden" name="tab" value="correction">'
        f'<label>Search <input name="search" value="{escape(search)}"></label>'
        '<button type="submit">Search</button></form>'
    )
    if search:
        graph = Graph().parse(GRAPH_DATA_DIR / "candidates.ttl")
        matches = []
        for triple in graph:
            if any(isinstance(value, BNode) for value in triple):
                continue
            values = tuple(
                value.n3(graph.namespace_manager) for value in triple
            )
            text = " ".join(
                f"{value} {serialized}"
                for value, serialized in zip(triple, values)
            )
            if search.casefold() in text.casefold():
                matches.append(values)
        if matches:
            content.append("<ul>")
            for triple in sorted(matches):
                fields = "".join(
                    f'<input type="hidden" name="{column}" '
                    f'value="{escape(value)}">'
                    for column, value in zip(CORRECTION_COLUMNS[1:], triple)
                )
                fields = (
                    f'<input type="hidden" name="search" '
                    f'value="{escape(search)}">' + fields
                )
                content.append(
                    f'<li>{" ".join(escape(value) for value in triple)}'
                    f'{correction_form("remove", fields, "Remove triple")}'
                    "</li>"
                )
            content.append("</ul>")
        else:
            content.append("<p>No matches.</p>")

    content.extend(
        [
            "<h2>Add triple</h2>"
            + correction_form(
                "add",
                '<label>Subject <input name="subject"></label>'
                '<label>Predicate <input name="predicate"></label>'
                '<label>Object <input name="object"></label>',
                "Add triple",
            ),
            "<h2>Replace IRI everywhere</h2>"
            + correction_form(
                "rename",
                '<label>Old IRI <input name="old_iri"></label>'
                '<label>New IRI <input name="new_iri"></label>',
                "Replace IRI",
            ),
        ]
    )

    rules = read_csv(CORRECTION_RULES_PATH)
    if rules:
        content.append(
            "<h2>Corrections</h2><ul>"
            + "".join(
                f"<li>{escape(rule['action'])}: "
                f"{escape(rule['subject'])} {escape(rule['predicate'])} "
                f"{escape(rule['object'])}</li>"
                for rule in rules
            )
            + "</ul>"
        )
        content.extend(
            [
                correction_form("apply", "", "Apply corrections"),
                correction_form("clear", "", "Clear corrections"),
            ]
        )
    return "".join(content)


def render_sparql(query="", rows=None):
    content = [
        "<h1>SPARQL</h1>"
        '<form action="/sparql" method="post">'
        f'<textarea name="query" required>{escape(query)}</textarea>'
        '<button type="submit">Run query</button></form>'
    ]
    if rows is not None:
        if rows:
            columns = rows[0].keys()
            content.append(
                "<table><thead><tr>"
                + "".join(f"<th>{escape(name)}</th>" for name in columns)
                + "</tr></thead><tbody>"
                + "".join(
                    "<tr>"
                    + "".join(
                        f"<td>{escape(row[name]['value'])}</td>"
                        for name in columns
                    )
                    + "</tr>"
                    for row in rows
                )
                + "</tbody></table>"
            )
        else:
            content.append("<p>No results.</p>")
    return "".join(content)


def render_table(rows):
    if not rows:
        return "<p>No results.</p>"
    columns = rows[0].keys()
    return (
        "<table><thead><tr>"
        + "".join(f"<th>{escape(column)}</th>" for column in columns)
        + "</tr></thead><tbody>"
        + "".join(
            "<tr>"
            + "".join(f"<td>{escape(row[column])}</td>" for column in columns)
            + "</tr>"
            for row in rows
        )
        + "</tbody></table>"
    )


def render_validation(show_results=True):
    content = [
        "<h1>Validation</h1>"
        '<form action="/validation" method="post">'
        '<button type="submit">Run validation</button></form>'
    ]
    files = [
        "ontology_metrics.csv",
        "ontology_inferred_metrics.csv",
        "dpv_counts.csv",
        "dpv_matches.csv",
        "ontology_metrics.png",
        "dpv_matches.png",
    ]
    if not show_results or not all(
        (VALIDATION_DATA_DIR / name).is_file() for name in files
    ):
        return "".join(content)

    metrics = read_csv(VALIDATION_DATA_DIR / files[0])
    inferred = {
        row["metric"]: row["metric_value"]
        for row in read_csv(VALIDATION_DATA_DIR / files[1])
    }
    content.extend(
        [
            "<h2>Ontology metrics</h2>",
            render_table(
                [
                    {
                        "Metric": row["metric"],
                        "Ontology": row["metric_value"],
                        "Ontology inferred": inferred[row["metric"]],
                    }
                    for row in metrics
                ]
            ),
            '<img src="/validation-results/ontology_metrics.png" '
            'alt="Ontology metrics">',
            "<h2>DPV match counts</h2>",
            render_table(
                [
                    {
                        "DPV part": row["dpv_part"],
                        "Match count": row["match_count"],
                    }
                    for row in read_csv(VALIDATION_DATA_DIR / files[2])
                ]
            ),
            '<img src="/validation-results/dpv_matches.png" '
            'alt="DPV match counts">',
            "<h2>DPV matches</h2>",
            render_table(
                [
                    {
                        "Term": row["term"],
                        "Term IRI": row["term_iri"],
                        "DPV part": row["dpv_part"],
                        "DPV concept": row["dpv_concept"],
                        "DPV IRI": row["dpv_iri"],
                    }
                    for row in read_csv(VALIDATION_DATA_DIR / files[3])
                ]
            ),
        ]
    )
    return "".join(content)


def render_directory(directory):
    if not directory.is_dir():
        return ""
    children = []
    for path in sorted(
        directory.iterdir(), key=lambda item: item.name.casefold()
    ):
        if path.name == ".gitkeep" or path.is_symlink():
            continue
        nested = render_directory(path) if path.is_dir() else ""
        children.append(f"<li>{escape(path.name)}{nested}</li>")
    return f"<ul>{''.join(children)}</ul>" if children else ""


def render_page(
    tab="input",
    message="",
    output="",
    status_code=200,
    search="",
    query="",
    rows=None,
):
    navigation = ""
    for key, label in TABS.items():
        current = ' aria-current="page"' if key == tab else ""
        navigation += f'<a href="/?tab={key}"{current}>{label}</a> '
    if tab == "input":
        tree = (
            "<ul><li>data<ul>"
            + "".join(
                f"<li>{escape(directory.name)}"
                f"{render_directory(directory)}</li>"
                for directory, _ in PIPELINE_FILES
            )
            + "</ul></li></ul>"
        )
        content = (
            f"<h1>Input data</h1>{tree}"
            '<form action="/upload" method="post" '
            'enctype="multipart/form-data">'
            '<input type="file" name="files" multiple required hidden '
            'onchange="this.form.submit()">'
            '<button type="button" '
            'onclick="this.previousElementSibling.click()">Add files</button>'
            "</form>"
            '<form action="/run-pipeline" method="post">'
            '<button type="submit">Run pipeline</button></form>'
            '<form action="/clear" method="post">'
            '<button type="submit">Clear</button></form>'
        )
    elif tab == "correction":
        content = render_correction(search)
    elif tab == "sparql":
        content = render_sparql(query, rows)
    elif tab == "validation":
        content = render_validation(show_results=not message)
    else:
        content = f"<h1>{TABS[tab]}</h1>"
    feedback = f"<p>{escape(message)}</p>" if message else ""
    details = f"<pre>{escape(output)}</pre>" if output else ""
    return HTMLResponse(
        '<!DOCTYPE html><html lang="en">'
        '<head><meta charset="utf-8"><title>Data law ontology</title></head>'
        f"<body><nav>{navigation}</nav>{feedback}{details}{content}</body>"
        "</html>",
        status_code=status_code,
    )


def run_correction():
    result = subprocess.run(
        [
            sys.executable,
            str(PROJECT_ROOT / "scripts" / "run_correction_pipeline.py"),
        ],
        cwd=PROJECT_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
    )
    if result.returncode:
        return render_page(
            "correction", "Correction failed.", result.stdout, status_code=500
        )
    return render_page("correction")


@app.get("/", response_class=HTMLResponse)
def show_page(tab="input", search=""):
    if tab not in TABS:
        return render_page("input", "Page not found.", status_code=404)
    return render_page(tab, search=search)


@app.post("/upload", response_class=HTMLResponse)
def upload_documents(files: list[UploadFile] = File(...)):
    names = []
    seen = set()
    for file in files:
        name = file.filename or ""
        if (
            not name
            or Path(name).name != name
            or "\\" in name
            or Path(name).suffix.casefold() != ".pdf"
        ):
            return render_page(
                "input",
                "Only PDF files can be uploaded.",
                status_code=400,
            )
        if name.casefold() in seen or (RAW_DATA_DIR / name).exists():
            return render_page(
                "input",
                f"File already exists: {name}.",
                status_code=409,
            )
        names.append(name)
        seen.add(name.casefold())

    for file, name in zip(files, names):
        with (RAW_DATA_DIR / name).open("xb") as destination:
            shutil.copyfileobj(file.file, destination)

    return render_page("input")


@app.post("/run-pipeline", response_class=HTMLResponse)
def run_pipeline():
    result = subprocess.run(
        [
            sys.executable,
            str(PROJECT_ROOT / "scripts" / "run_pipeline.py"),
        ],
        cwd=PROJECT_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
    )
    if result.returncode:
        return render_page(
            "input",
            "Pipeline failed.",
            result.stdout,
            status_code=500,
        )
    return render_page("input")


@app.post("/validation", response_class=HTMLResponse)
def run_validation():
    result = subprocess.run(
        [
            sys.executable,
            str(PROJECT_ROOT / "scripts" / "run_validation_pipeline.py"),
        ],
        cwd=PROJECT_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
    )
    if result.returncode:
        return render_page(
            "validation",
            "Validation failed.",
            result.stdout,
            status_code=500,
        )
    return render_page("validation")


@app.post("/clear", response_class=HTMLResponse)
def clear_data():
    clear_pipeline_data()
    return render_page("input")


@app.post("/sparql", response_class=HTMLResponse)
def sparql_query(query: str = Form("")):
    if not query.strip():
        return render_page("sparql", "Enter a SPARQL query.", status_code=400)
    try:
        rows = run_query(query)
    except HTTPError as error:
        return render_page(
            "sparql",
            "SPARQL query failed.",
            error.read().decode("utf-8", errors="replace"),
            status_code=400,
            query=query,
        )
    except URLError as error:
        return render_page(
            "sparql",
            "Could not connect to Fuseki.",
            str(error.reason),
            status_code=503,
            query=query,
        )
    return render_page("sparql", query=query, rows=rows)


@app.post("/correction", response_class=HTMLResponse)
def correction_action(
    action: str = Form(""),
    subject: str = Form(""),
    predicate: str = Form(""),
    object: str = Form(""),
    old_iri: str = Form(""),
    new_iri: str = Form(""),
    search: str = Form(""),
):
    if action in ("apply", "clear"):
        if action == "clear":
            write_csv(CORRECTION_RULES_PATH, [], CORRECTION_COLUMNS)
        return run_correction()
    if action not in ("add", "remove", "rename"):
        return render_page(
            "correction", "Invalid correction.", status_code=400
        )
    if action == "rename":
        rule = {
            "subject": old_iri.strip(),
            "predicate": "",
            "object": new_iri.strip(),
        }
    else:
        rule = {
            "subject": subject.strip(),
            "predicate": predicate.strip(),
            "object": object.strip(),
        }
    if (
        not rule["subject"]
        or not rule["object"]
        or (action != "rename" and not rule["predicate"])
    ):
        return render_page(
            "correction", "Complete the correction.", status_code=400
        )
    graph = Graph().parse(GRAPH_DATA_DIR / "candidates.ttl")
    try:
        values = read_values(rule, graph)
    except ValueError as error:
        return render_page("correction", str(error), status_code=400)
    if action != "rename" and not all(
        isinstance(values[column], URIRef)
        for column in ("subject", "predicate")
    ):
        return render_page(
            "correction",
            "Subject and predicate must be IRIs.",
            status_code=400,
        )
    if action == "rename" and (
        not all(
            isinstance(values[column], URIRef)
            for column in ("subject", "object")
        )
        or values["subject"] == values["object"]
    ):
        return render_page(
            "correction", "Enter two different IRIs.", status_code=400
        )
    save_correction(action, values, graph)
    return render_page("correction", search=search)
