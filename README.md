# semiautomatic-data-law-ontology

Semi-automatic ontology construction from EU data law (GDPR, AI Act).

The system extracts terms and relations from legal acts with NLP, enriches them with
WordNet, lets the user correct the results, and generates an OWL ontology validated
against the W3C Data Privacy Vocabulary (DPV).

## Requirements

- Python 3.12
- Java 21 or newer
- Internet connection for the installation and the validation

## Installation

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
python -m nltk.downloader wordnet
```

On Linux and macOS activate the environment with `source .venv/bin/activate`.

Download two programs into `tools/`:

- [ROBOT 1.9.11](https://github.com/ontodev/robot/releases/download/v1.9.11/robot.jar),
  saved as `tools/robot.jar`
- [Apache Jena Fuseki 6.2.0](https://archive.apache.org/dist/jena/binaries/apache-jena-fuseki-6.2.0.zip),
  unpacked to `tools/apache-jena-fuseki-6.2.0`

## Usage

```
python scripts/run_app.py
```

Open http://127.0.0.1:8000. Ctrl+C turns the application and Fuseki off.

To run the pipeline without the web interface:

```
python scripts/run_pipeline.py
```

The acts are read from `data/raw`. A new act needs rules under its file name in
`configs/cleaning.toml` and `configs/structure.toml`.

## Tests

```
python -m pytest
```

The test runs the whole pipeline and checks the answers to the competency
questions from `tests/competency`.

## Structure

- `src` - source code
- `scripts` - entry points of the application and the pipeline stages
- `configs` - cleaning, structuring and correction rules
- `data` - input acts and results of the pipeline
- `frontend` - style of the web interface
- `tests` - end-to-end test

## License

The code is released under the MIT License, see `LICENSE`. It does not cover
the external data:

- GDPR and AI Act from EUR-Lex, reused under Commission Decision 2011/833/EU
- WordNet, WordNet License
- DPV, W3C Document License