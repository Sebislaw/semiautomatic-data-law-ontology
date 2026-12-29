import subprocess

from matplotlib import pyplot

from settings import ONTOLOGY_DATA_DIR, ROBOT_PATH, VALIDATION_DATA_DIR
from storage.csv_files import read_csv

CHART_METRICS = [
    "class_count",
    "individual_count",
    "obj_property_count",
    "logical_axiom_count",
]


def measure_with_robot(path):

    output_path = VALIDATION_DATA_DIR / f"{path.stem}_metrics.csv"
    measuring = [
        "java",
        "-jar",
        ROBOT_PATH,
        "measure",
        f"--input={path}",
        "--format=csv",
        f"--output={output_path}",
    ]
    subprocess.run(measuring, check=True)
    print(f"Measured {path} with ROBOT, saved as {output_path}")
    rows = read_csv(output_path)
    return {row["metric"]: row["metric_value"] for row in rows}


def measure_ontology():

    # Bars of the ontology before and after HermiT
    positions = range(len(CHART_METRICS))
    for shift, name in [(-0.2, "ontology"), (0.2, "ontology_inferred")]:
        metrics = measure_with_robot(ONTOLOGY_DATA_DIR / f"{name}.ttl")
        values = [int(metrics[metric]) for metric in CHART_METRICS]
        bars = [position + shift for position in positions]
        pyplot.bar(bars, values, width=0.4, label=name)
    pyplot.xticks(positions, CHART_METRICS, rotation=90)
    pyplot.legend()
    pyplot.tight_layout()

    chart_path = VALIDATION_DATA_DIR / "ontology_metrics.png"
    pyplot.savefig(chart_path)
    pyplot.close()
    print(f"Drew ontology metrics, saved as {chart_path}")
