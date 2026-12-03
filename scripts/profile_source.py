
import argparse
import csv
import hashlib
from collections import Counter
from pathlib import Path


def profile_source(path: Path) -> None:
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()

    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        fields = reader.fieldnames or []
        rows = list(reader)

    print(f"File: {path.name}")
    print(f"SHA-256: {checksum}")
    print(f"Records: {len(rows)}")
    print(f"Columns: {len(fields)}")

    for field in fields:
        counts = Counter(row[field] for row in rows)

        print(f"\n--- {field} ---")
        print(f"Distinct values: {len(counts)}")

        for value, count in counts.most_common(30):
            print(f"  {value!r}: {count}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Profile an official Closing the Gap CSV dataset."
    )
    parser.add_argument("source", type=Path)
    args = parser.parse_args()

    profile_source(args.source)


if __name__ == "__main__":
    main()
