import csv
import json
from pathlib import Path

from openpyxl import load_workbook

REQUIRED = ["name", "user_messages", "expected_outcome"]


# ---------- one small reader per file type ----------
def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_csv(path):
    # utf-8-sig also handles CSV files saved by Excel
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))  # each row becomes a dictionary


def read_excel(path):
    book = load_workbook(path, read_only=True, data_only=True)
    rows = list(book.active.iter_rows(values_only=True))  # first open sheet
    book.close()
    headers = rows[0]  # row 1 holds the column names
    # zip pairs each column name with its cell; any() skips blank rows
    return [dict(zip(headers, row)) for row in rows[1:] if any(row)]


# File ending -> the function that reads it
READERS = {".json": read_json, ".csv": read_csv, ".xlsx": read_excel}


# ---------- the only function other files need ----------
def load_goldens(path):  # no default: the caller must choose the file
    path = Path(path)
    reader = READERS.get(path.suffix.lower())
    if reader is None:
        raise ValueError(f"Cannot read '{path.name}'. Use one of: {list(READERS)}")

    goldens = reader(path)
    for number, golden in enumerate(goldens, start=1):
        missing = [field for field in REQUIRED if not golden.get(field)]
        if missing:
            raise ValueError(f"{path.name}, golden {number}: missing {missing}")

        # A CSV/Excel cell is one text, so split "a | b | c" into a list
        if isinstance(golden["user_messages"], str):
            golden["user_messages"] = [
                m.strip() for m in golden["user_messages"].split("|") if m.strip()
            ]
    return goldens


if __name__ == "__main__":
    import sys

    for golden in load_goldens(sys.argv[1]):
        print(golden["name"], "->", len(golden["user_messages"]), "messages")
