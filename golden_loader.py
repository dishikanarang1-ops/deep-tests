def load_goldens(path, column_map=None):
    path = Path(path)
    reader = READERS.get(path.suffix.lower())
    if reader is None:
        raise ValueError(f"Cannot read '{path.name}'. Use one of: {list(READERS)}")

    column_map = column_map or {}  # no map given = rename nothing
    goldens = [
        # get(column, column) = the new name if there is one, else keep the old
        {column_map.get(column, column): value for column, value in row.items()}
        for row in reader(path)
    ]

    for number, golden in enumerate(goldens, start=1):
        missing = [field for field in REQUIRED if not golden.get(field)]
        if missing:
            raise ValueError(f"{path.name}, golden {number}: missing {missing}")

        # Split "a | b | c" into a list
        for field in LIST_FIELDS:
            if isinstance(golden.get(field), str):
                golden[field] = [
                    part.strip() for part in golden[field].split("|") if part.strip()
                ]
    return goldens