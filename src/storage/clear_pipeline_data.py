from settings import (
    CLEANED_DATA_DIR,
    CORRECTED_DATA_DIR,
    ENRICHED_DATA_DIR,
    EXTRACTED_DATA_DIR,
    GRAPH_DATA_DIR,
    NLP_DATA_DIR,
    ONTOLOGY_DATA_DIR,
    RAW_DATA_DIR,
    STRUCTURED_DATA_DIR,
)

PIPELINE_FILES = [
    (RAW_DATA_DIR, ".pdf"),
    (EXTRACTED_DATA_DIR, ".txt"),
    (CLEANED_DATA_DIR, ".txt"),
    (STRUCTURED_DATA_DIR, ".csv"),
    (NLP_DATA_DIR, ".csv"),
    (ENRICHED_DATA_DIR, ".csv"),
    (GRAPH_DATA_DIR, ".ttl"),
    (CORRECTED_DATA_DIR, ".ttl"),
    (ONTOLOGY_DATA_DIR, ".ttl"),
]


def clear_pipeline_data():
    removed = 0
    for directory, suffix in PIPELINE_FILES:
        if not directory.exists():
            continue
        for path in directory.iterdir():
            if path.is_file() and path.suffix.casefold() == suffix:
                path.unlink()
                removed += 1
    return removed
