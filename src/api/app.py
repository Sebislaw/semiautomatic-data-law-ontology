import shutil
import subprocess
import sys
from html import escape
from pathlib import Path

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import HTMLResponse

from settings import PROJECT_ROOT, RAW_DATA_DIR
from storage.clear_pipeline_data import PIPELINE_FILES, clear_pipeline_data

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
TABS = {
    "input": "Input data",
    "correction": "Correction",
    "sparql": "SPARQL",
    "validation": "Validation",
}


def render_directory(directory):
    if not directory.is_dir():
        return ""
    entries = sorted(
        directory.iterdir(), key=lambda path: path.name.casefold()
    )
    children = []
    for path in entries:
        if path.name == ".gitkeep" or path.is_symlink():
            continue
        nested = render_directory(path) if path.is_dir() else ""
        children.append(f"<li>{escape(path.name)}{nested}</li>")
    return f"<ul>{''.join(children)}</ul>" if children else ""


def render_page(tab="input", message="", output="", status_code=200):
    navigation = ""
    for key, label in TABS.items():
        current = ' aria-current="page"' if key == tab else ""
        navigation += f'<a href="/?tab={key}"{current}>{label}</a> '
    if tab == "input":
        pipeline_tree = (
            "<ul><li>data<ul>"
            + "".join(
                f"<li>{escape(directory.name)}"
                f"{render_directory(directory)}</li>"
                for directory, _ in PIPELINE_FILES
            )
            + "</ul></li></ul>"
        )
        content = (
            "<h1>Input data</h1>"
            f"{pipeline_tree}"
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
    else:
        content = f"<h1>{TABS[tab]}</h1>"

    feedback = f"<p>{escape(message)}</p>" if message else ""
    details = f"<pre>{escape(output)}</pre>" if output else ""
    return HTMLResponse(
        "<!DOCTYPE html>"
        '<html lang="en">'
        '<head><meta charset="utf-8"><title>Data law ontology</title></head>'
        f"<body><nav>{navigation}</nav>{feedback}{details}{content}</body>"
        "</html>",
        status_code=status_code,
    )


@app.get("/", response_class=HTMLResponse)
def show_page(tab="input"):
    if tab not in TABS:
        return render_page("input", "Page not found.", status_code=404)
    return render_page(tab)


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


@app.post("/clear", response_class=HTMLResponse)
def clear_data():
    clear_pipeline_data()
    return render_page("input")
