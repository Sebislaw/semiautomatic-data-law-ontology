import csv


def read_csv(path):

    with open(path, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def write_csv(path, rows, columns=None):

    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns or rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
