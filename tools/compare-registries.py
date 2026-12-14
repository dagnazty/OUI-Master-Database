"""Compare two local CSV exports by exact prefix width, status and removal date."""

import argparse
import collections
import csv
import re
from pathlib import Path


def read_csv(path):
    records = {}
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"oui", "status", "deregistered_date", "registry"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(f"{path} is missing required fields")
        for row in reader:
            key = re.sub(r"[:-]", "", row["oui"]).upper()
            if len(key) not in {6, 7, 9} or not re.fullmatch("[0-9A-F]+", key):
                raise ValueError(f"{path} has an invalid prefix on line {reader.line_num}")
            if key in records:
                raise ValueError(f"Duplicate prefix {key} in {path}")
            records[key] = row
    if not records:
        raise ValueError(f"Empty file {path}")
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("atlas", type=Path, nargs="?", default=Path("LISTS/master_oui.csv"))
    args = parser.parse_args()
    left, right = read_csv(args.upstream), read_csv(args.atlas)
    for label, rows in (("Upstream", left), ("Atlas", right)):
        statuses = collections.Counter(r["status"] for r in rows.values())
        print(label, len(rows), dict(sorted(statuses.items())))
    print("Only upstream", len(left.keys() - right.keys()))
    print("Only Atlas", len(right.keys() - left.keys()))
    common = left.keys() & right.keys()
    differences = {}
    for field in ("status", "deregistered_date", "registry"):
        differences[field] = sum(left[k][field] != right[k][field] for k in common)
        print("Differences in", field, differences[field])
    if left.keys() != right.keys() or differences["status"] or differences["deregistered_date"]:
        raise SystemExit("Coverage or history differs. Review the source dates.")


if __name__ == "__main__":
    main()
