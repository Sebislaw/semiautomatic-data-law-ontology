from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Data paths
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
EXTRACTED_DATA_DIR = PROJECT_ROOT / "data" / "extracted"
CLEANED_DATA_DIR = PROJECT_ROOT / "data" / "cleaned"
STRUCTURED_DATA_DIR = PROJECT_ROOT / "data" / "structured"
NLP_DATA_DIR = PROJECT_ROOT / "data" / "nlp"
ENRICHED_DATA_DIR = PROJECT_ROOT / "data" / "enriched"
GRAPH_DATA_DIR = PROJECT_ROOT / "data" / "graph"
CORRECTED_DATA_DIR = PROJECT_ROOT / "data" / "corrected"
ONTOLOGY_DATA_DIR = PROJECT_ROOT / "data" / "ontology"
ANSWERS_DATA_DIR = PROJECT_ROOT / "data" / "answers"
VALIDATION_DATA_DIR = PROJECT_ROOT / "data" / "validation"

# Config paths
CLEANING_RULES_PATH = PROJECT_ROOT / "configs" / "cleaning.toml"
STRUCTURE_RULES_PATH = PROJECT_ROOT / "configs" / "structure.toml"
CORRECTION_RULES_PATH = PROJECT_ROOT / "configs" / "correction.csv"

# Static files of the web interface
FRONTEND_DIR = PROJECT_ROOT / "frontend"

# spaCy language model
SPACY_MODEL = "en_core_web_sm"

# Base of the graph IRIs
BASE_IRI = "http://example.org/data-law/"

# ROBOT ontology tool from https://robot.obolibrary.org, run with Java
ROBOT_PATH = PROJECT_ROOT / "tools" / "robot.jar"

# Fuseki server from https://jena.apache.org, run with Java
FUSEKI_DIR = PROJECT_ROOT / "tools" / "apache-jena-fuseki-6.2.0"

# Fuseki dataset with the graphs
FUSEKI_URL = "http://localhost:3030/data-law"
