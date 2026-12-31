import subprocess

from settings import ONTOLOGY_DATA_DIR, ROBOT_PATH, VALIDATION_DATA_DIR


def diff_ontology():

    # ROBOT lists the axioms that HermiT added to the ontology
    output_path = VALIDATION_DATA_DIR / "ontology_diff.txt"
    comparing = [
        "java",
        "-jar",
        ROBOT_PATH,
        "diff",
        f"--left={ONTOLOGY_DATA_DIR / 'ontology.ttl'}",
        f"--right={ONTOLOGY_DATA_DIR / 'ontology_inferred.ttl'}",
        f"--output={output_path}",
    ]
    subprocess.run(comparing, check=True)
    print(f"Compared ontologies with ROBOT, saved as {output_path}")
