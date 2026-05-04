#!/usr/bin/env python3
"""Drug-interaction lookup against ConflictingMedications.csv (sibling file).

Lookups are case-insensitive and order-independent: (A, B) and (B, A) match the same row.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

DATA_FILE = Path(__file__).with_name("ConflictingMedications.csv")


def load_interactions(path: Path = DATA_FILE) -> list[dict]:
    with path.open(newline="") as f:
        reader = csv.DictReader(f)
        return [
            {
                "drug_a": row["drug_a"].strip().lower(),
                "drug_b": row["drug_b"].strip().lower(),
                "severity": row["severity"].strip(),
                "note": row["note"].strip(),
            }
            for row in reader
        ]


def find_conflicts(proposed: str, current: list[str], rows: list[dict]) -> list[dict]:
    p = proposed.strip().lower()
    conflicts = []
    for med in current:
        c = med.strip().lower()
        for row in rows:
            pair = {row["drug_a"], row["drug_b"]}
            if {p, c} == pair:
                conflicts.append({
                    "proposed": proposed,
                    "current": med,
                    "severity": row["severity"],
                    "note": row["note"],
                })
                break
    return conflicts


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--proposed", required=True, help="Proposed/new medication")
    p.add_argument("--current", nargs="*", default=[],
                   help="Current medications (space-separated). Empty list is allowed.")
    p.add_argument("--data", type=Path, default=DATA_FILE,
                   help=f"Path to interactions CSV (default: {DATA_FILE})")
    args = p.parse_args()

    if not args.data.exists():
        print(json.dumps({"error": f"data file not found: {args.data}"}), file=sys.stderr)
        return 2

    rows = load_interactions(args.data)
    conflicts = find_conflicts(args.proposed, args.current, rows)
    print(json.dumps(conflicts, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
