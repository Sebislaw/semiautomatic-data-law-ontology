from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Data paths
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
PARSED_DATA_DIR = PROJECT_ROOT / "data" / "parsed"
