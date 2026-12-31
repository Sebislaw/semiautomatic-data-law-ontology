from settings import ONTOLOGY_DATA_DIR, VALIDATION_DATA_DIR


def result_files(directory):
    if not directory.is_dir():
        return []
    return sorted(
        (
            path
            for path in directory.iterdir()
            if path.is_file()
            and path.name != ".gitkeep"
            and not path.is_symlink()
        ),
        key=lambda path: path.name.casefold(),
    )


def ontology_status():
    outputs = [
        ONTOLOGY_DATA_DIR / "ontology.ttl",
        ONTOLOGY_DATA_DIR / "ontology_inferred.ttl",
    ]
    return "ready" if all(path.is_file() for path in outputs) else "not ready"


def validation_status():
    outputs = [
        "ontology_metrics.csv",
        "ontology_inferred_metrics.csv",
        "dpv_counts.csv",
        "dpv_matches.csv",
        "ontology_metrics.png",
        "dpv_matches.png",
    ]
    return (
        "ready"
        if all((VALIDATION_DATA_DIR / name).is_file() for name in outputs)
        else "not ready"
    )
