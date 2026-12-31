from pathlib import Path

from rdflib import BNode, Graph
from rdflib.util import from_n3

from settings import CORRECTED_DATA_DIR, CORRECTION_RULES_PATH, GRAPH_DATA_DIR
from storage.csv_files import read_csv

UPDATES_DIR = Path(__file__).parent / "updates"


def read_values(rule, graph):

    values = {}
    for column in ["subject", "predicate", "object"]:
        if rule[column]:
            value = from_n3(rule[column], nsm=graph.namespace_manager)
            if isinstance(value, BNode):
                raise ValueError(f"Wrongly written value: {rule[column]}")
            values[column] = value
    return values


def correct_candidate_graph():

    graph = Graph().parse(GRAPH_DATA_DIR / "candidates.ttl")

    # Every rule runs the update of its action with the values of its row
    for rule in read_csv(CORRECTION_RULES_PATH):
        update_path = UPDATES_DIR / f"{rule['action']}.ru"
        update = update_path.read_text(encoding="utf-8")
        before = set(graph)
        graph.update(update, initBindings=read_values(rule, graph))
        after = set(graph)
        removed, added = len(before - after), len(after - before)
        print(f"{','.join(rule.values())}: {removed} removed, {added} added")

    # Save the corrected graph in Turtle
    output_path = CORRECTED_DATA_DIR / "corrected_candidates.ttl"
    graph.serialize(output_path, format="turtle")
    print(f"Corrected candidate graph, saved as {output_path}")
