import shutil
from html import escape
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError, URLError
from zipfile import ZipFile

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    RedirectResponse,
    Response,
)
from fastapi.staticfiles import StaticFiles
from rdflib import BNode, Graph, URIRef

from api.jobs import (
    forget_job,
    has_failed,
    is_running,
    job,
    job_report,
    start_job,
)
from correction.correct_graph import read_values

from settings import (
    ANSWERS_DATA_DIR,
    CORRECTION_RULES_PATH,
    FRONTEND_DIR,
    GRAPH_DATA_DIR,
    RAW_DATA_DIR,
    VALIDATION_DATA_DIR,
)
from storage.clear_pipeline_data import PIPELINE_FILES, clear_pipeline_data
from storage.csv_files import read_csv, write_csv
from storage.data_status import (
    ontology_status,
    result_files,
    validation_status,
)
from storage.fuseki import clear_graphs, fuseki_is_on, run_query

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/frontend", StaticFiles(directory=FRONTEND_DIR), name="frontend")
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


def correction_form(action, fields, button, question=""):
    confirm = f" onsubmit=\"return confirm('{question}')\"" if question else ""
    return (
        f'<form action="/correction" method="post"{confirm}>'
        f'<input type="hidden" name="action" value="{action}">'
        f'{fields}<button type="submit">{button}</button></form>'
    )


def render_html_table(columns, rows):
    # Cells are already HTML, a wide table scrolls inside its own box
    head = "".join(f"<th>{escape(column)}</th>" for column in columns)
    body = "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>"
        for row in rows
    )
    return (
        f'<div class="table"><table><thead><tr>{head}</tr></thead>'
        f"<tbody>{body}</tbody></table></div>"
    )


def find_triples(search):
    graph = Graph().parse(GRAPH_DATA_DIR / "candidates.ttl")
    matches = []
    for triple in graph:
        if any(isinstance(value, BNode) for value in triple):
            continue
        values = tuple(value.n3(graph.namespace_manager) for value in triple)
        text = " ".join(
            f"{value} {serialized}"
            for value, serialized in zip(triple, values)
        )
        if search.casefold() in text.casefold():
            matches.append(values)
    return sorted(matches)


def render_matches(search):
    matches = find_triples(search)
    if not matches:
        return "<p>No matches.</p>"
    rows = []
    for triple in matches:
        fields = (
            f'<input type="hidden" name="search" value="{escape(search)}">'
        )
        fields += "".join(
            f'<input type="hidden" name="{column}" value="{escape(value)}">'
            for column, value in zip(CORRECTION_COLUMNS[1:], triple)
        )
        rows.append(
            [escape(value) for value in triple]
            + [correction_form("remove", fields, "Remove")]
        )
    table = render_html_table(["Subject", "Predicate", "Object", ""], rows)
    return f'<div class="matches">{table}</div>'


def render_saved_corrections():
    content = ["<h2>Saved corrections</h2>"]
    rules = read_csv(CORRECTION_RULES_PATH)
    if not rules:
        return "".join(content) + "<p>No corrections yet.</p>"
    content.append(
        "<p>The ontology changes after Apply to ontology.</p>"
        '<div class="actions">'
        + correction_form("apply", "", "Apply to ontology")
        + correction_form(
            "clear", "", "Delete all corrections", "Delete all corrections?"
        )
        + "</div>"
    )
    content.append(
        render_html_table(
            ["Action", "Subject", "Predicate", "Object"],
            [
                [escape(rule[column]) for column in CORRECTION_COLUMNS]
                for rule in rules
            ],
        )
    )
    return "".join(content)


def render_correction(search):
    search = search.strip()
    content = ["<h1>Correction</h1>"]
    if not (GRAPH_DATA_DIR / "candidates.ttl").is_file():
        return "".join(content) + (
            "<p>Run the pipeline first, there is nothing to correct yet.</p>"
        )

    # Prefixes are the ones bound to the candidate graph
    content.append(
        "<p>Write an IRI with its prefix, for example "
        "<code>term:personal_data</code> for a term, "
        "<code>relation:accept</code> for a relation or "
        "<code>skos:broader</code> for a broader term. An IRI shown in "
        "&lt;&gt; in the search results is written the same way. Write text "
        'in quotes with its language: <code>"personal data"@en</code>.</p>'
    )
    content.extend(
        [
            "<h2>Add triple</h2>"
            + correction_form(
                "add",
                '<label>Subject <input name="subject" '
                'placeholder="term:personal_data"></label>'
                '<label>Predicate <input name="predicate" '
                'placeholder="skos:broader"></label>'
                '<label>Object <input name="object" '
                'placeholder="term:data"></label>',
                "Add",
            ),
            "<h2>Rename IRI in all triples</h2>"
            + correction_form(
                "rename",
                '<label>Current IRI <input name="old_iri" '
                'placeholder="term:such_personal_data"></label>'
                '<label>New IRI <input name="new_iri" '
                'placeholder="term:personal_data"></label>',
                "Rename",
            ),
            '<h2 id="remove">Remove triple</h2>'
            '<form action="/#remove" method="get">'
            '<input type="hidden" name="tab" value="correction">'
            "<label>Find triples containing "
            f'<input name="search" value="{escape(search)}" '
            'placeholder="personal data"></label>'
            '<button type="submit">Search</button></form>',
        ]
    )
    if search:
        content.append(render_matches(search))

    # The list is the result of the three actions above, so it is last
    content.append(render_saved_corrections())
    return "".join(content)


def query_columns(rows):
    return list(dict.fromkeys(name for row in rows for name in row))


def read_cell(row, name):
    # A variable of an OPTIONAL pattern is missing from a row without a value
    return row.get(name, {}).get("value", "")


def render_sparql(query="", rows=None):
    content = [
        "<h1>SPARQL</h1>"
        '<form action="/sparql" method="post">'
        '<textarea name="query" rows="12" required>'
        f"{escape(query)}</textarea>"
        '<button type="submit">Run query</button>'
        '<button type="submit" formaction="/export/sparql">Export CSV</button>'
        "</form>"
    ]
    if rows is not None:
        content.append("<h2>Results</h2>")
        if rows:
            columns = query_columns(rows)
            content.append(
                render_html_table(
                    columns,
                    [
                        [escape(read_cell(row, name)) for name in columns]
                        for row in rows
                    ],
                )
            )
        else:
            content.append("<p>No results.</p>")
    return "".join(content)


def render_table(rows):
    if not rows:
        return "<p>No results.</p>"
    columns = list(rows[0])
    return render_html_table(
        columns,
        [[escape(row[column]) for column in columns] for row in rows],
    )


def render_validation(show_results=True):
    paths = result_files(VALIDATION_DATA_DIR)
    content = [
        "<h1>Validation</h1>"
        '<div class="actions">'
        '<form action="/validation" method="post">'
        '<button type="submit">Run validation</button></form>'
    ]
    if paths:
        content.append(
            '<form action="/export/validation" method="get">'
            '<button type="submit">Export report</button></form>'
        )
    content.append("</div>")
    if not show_results or not paths:
        return "".join(content)

    # ROBOT metrics of both ontologies are compared in one table
    metrics_paths = [
        VALIDATION_DATA_DIR / "ontology_metrics.csv",
        VALIDATION_DATA_DIR / "ontology_inferred_metrics.csv",
    ]
    if all(path in paths for path in metrics_paths):
        metrics, inferred_metrics = map(read_csv, metrics_paths)
        inferred = {
            row["metric"]: row["metric_value"] for row in inferred_metrics
        }
        content.append(
            "<h2>Ontology metrics</h2>"
            + render_table(
                [
                    {
                        "Metric": row["metric"],
                        "Ontology": row["metric_value"],
                        "Ontology inferred": inferred.get(row["metric"], ""),
                    }
                    for row in metrics
                ]
            )
        )

    # Every other file of the report is shown the way its type allows
    for path in paths:
        if path in metrics_paths:
            continue
        title = path.stem.replace("_", " ").capitalize()
        title = title.replace("Dpv", "DPV")
        source = f"/validation-results/{escape(path.name)}"
        content.append(f"<h2>{escape(title)}</h2>")
        if path.suffix == ".csv":
            content.append(render_table(read_csv(path)))
        elif path.suffix == ".png":
            content.append(f'<img src="{source}" alt="{escape(title)}">')
        else:
            content.append(f'<a href="{source}">{escape(path.name)}</a>')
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


def render_input():
    tree = "".join(
        f"<li>{escape(directory.name)}{render_directory(directory)}</li>"
        for directory, _ in PIPELINE_FILES
    )
    content = [
        "<h1>Input data</h1>"
        '<div class="actions">'
        '<form action="/upload" method="post" '
        'enctype="multipart/form-data">'
        '<input type="file" name="files" multiple required hidden '
        'onchange="this.form.submit()">'
        '<button type="button" '
        'onclick="this.previousElementSibling.click()">Add files</button>'
        "</form>"
        '<form action="/run-pipeline" method="post">'
        '<button type="submit">Run pipeline</button></form>'
        '<form action="/clear" method="post" '
        "onsubmit=\"return confirm('Remove all data files?')\">"
        '<button type="submit">Clear</button></form>'
    ]
    if data_files():
        content.append(
            '<form action="/export/data" method="get">'
            '<button type="submit">Export files</button></form>'
        )
    content.append(f"</div><h2>Files</h2><ul>{tree}</ul>")
    return "".join(content)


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
    running = is_running()
    refresh = ""
    if job["tab"] == tab and not message:
        message, output = job_report()
        if running:
            # The page reloads itself to show the progress of the script
            refresh = (
                '<meta http-equiv="refresh" ' f'content="1; url=/?tab={tab}">'
            )
    if tab == "input":
        content = render_input()
    elif tab == "correction":
        content = render_correction(search)
    elif tab == "sparql":
        content = render_sparql(query, rows)
    else:
        content = render_validation(
            show_results=not running and not has_failed(tab)
        )
    # Buttons that change the files are blocked while a script runs
    if running and tab != "sparql":
        content = f"<fieldset disabled>{content}</fieldset>"
    status = (
        f"<p>Ontology: {ontology_status()}, "
        f"validation: {validation_status()}</p>"
    )
    feedback = f"<p>{escape(message)}</p>" if message else ""
    details = f"<pre>{escape(output)}</pre>" if output else ""
    return HTMLResponse(
        '<!DOCTYPE html><html lang="en">'
        '<head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"{refresh}<title>Data law ontology</title>"
        '<link rel="stylesheet" href="/frontend/style.css"></head>'
        f"<body><header><nav>{navigation}</nav>{status}</header>"
        f"<main>{feedback}{details}{content}</main></body>"
        "</html>",
        status_code=status_code,
    )


def busy_page(tab):
    return render_page(
        tab, "Wait until the running task ends.", status_code=409
    )


def run_script(name, tab, script):
    if not start_job(name, tab, script):
        return busy_page(tab)
    # Redirect, so that reloading the page does not start the script again
    return RedirectResponse(f"/?tab={tab}", status_code=303)


def data_files():
    directories = [directory for directory, _ in PIPELINE_FILES]
    directories += [VALIDATION_DATA_DIR, ANSWERS_DATA_DIR]
    return [
        path for directory in directories for path in result_files(directory)
    ]


def zip_response(paths, file_name):
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        for path in paths:
            archive.write(path, path.relative_to(RAW_DATA_DIR.parent))
    return Response(
        buffer.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{file_name}"'},
    )


@app.get("/", response_class=HTMLResponse)
def show_page(tab="input", search=""):
    if tab not in TABS:
        return render_page("input", "Page not found.", status_code=404)
    return render_page(tab, search=search)


@app.post("/upload", response_class=HTMLResponse)
def upload_documents(files: list[UploadFile] = File(...)):
    if is_running():
        return busy_page("input")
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
    return run_script("Pipeline", "input", "run_pipeline.py")


@app.post("/validation", response_class=HTMLResponse)
def run_validation():
    return run_script("Validation", "validation", "run_validation_pipeline.py")


@app.post("/clear", response_class=HTMLResponse)
def clear_data():
    if is_running():
        return busy_page("input")
    clear_pipeline_data()
    forget_job()
    if fuseki_is_on():
        clear_graphs()
    return render_page("input")


def ask_fuseki(query):
    # Returns the rows of the answer or a page that explains the failure
    if not query.strip():
        return None, render_page(
            "sparql", "Enter a SPARQL query.", status_code=400
        )
    try:
        return run_query(query), None
    except HTTPError as error:
        return None, render_page(
            "sparql",
            "SPARQL query failed.",
            error.read().decode("utf-8", errors="replace"),
            status_code=400,
            query=query,
        )
    except URLError as error:
        return None, render_page(
            "sparql",
            "Could not connect to Fuseki.",
            str(error.reason),
            status_code=503,
            query=query,
        )


@app.post("/sparql", response_class=HTMLResponse)
def sparql_query(query: str = Form("")):
    rows, error_page = ask_fuseki(query)
    return error_page or render_page("sparql", query=query, rows=rows)


@app.post("/export/sparql")
def export_sparql(query: str = Form("")):
    rows, error_page = ask_fuseki(query)
    if error_page:
        return error_page
    if not rows:
        return render_page("sparql", query=query, rows=rows)
    columns = query_columns(rows)
    path = ANSWERS_DATA_DIR / "gui_query.csv"
    write_csv(
        path,
        [{name: read_cell(row, name) for name in columns} for row in rows],
        columns,
    )
    return FileResponse(path, filename="sparql_results.csv")


@app.get("/export/validation")
def export_validation():
    paths = result_files(VALIDATION_DATA_DIR)
    if not paths:
        return render_page(
            "validation", "Run validation first.", status_code=404
        )
    return zip_response(paths, "validation.zip")


@app.get("/export/data")
def export_data():
    paths = data_files()
    if not paths:
        return render_page("input", "No files.", status_code=404)
    return zip_response(paths, "data.zip")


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
    if is_running():
        return busy_page("correction")
    if action in ("apply", "clear"):
        if action == "clear":
            write_csv(CORRECTION_RULES_PATH, [], CORRECTION_COLUMNS)
        return run_script("Corrections", "correction", "run_apply_pipeline.py")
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
    return render_page("correction", "Correction saved.", search=search)
