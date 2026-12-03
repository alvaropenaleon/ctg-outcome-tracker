
import argparse
import csv
import hashlib
import re
from collections import defaultdict
from pathlib import Path

from discover_sources import RELEASE_URL, discover_sources


RELEASE_DATE = "2026-07-29"

FIELDS = [
    "target_id",
    "indicator_id",
    "series_type",
    "source_table",
    "release_date",
    "discovery_url",
    "source_url",
    "sha256",
    "rights_holder",
    "licence",
    "attribution",
    "measure",
    "unit",
    "denominator",
    "reporting_period",
    "geography_vintage",
    "revision_date",
    "suppression_rules",
    "supported_breakdowns",
    "availability",
    "fixture_permission",
    "archive_permission",
    "export_permission",
    "disposition",
]


def classify_table(table):
    target = re.fullmatch(r"CtG(\d+)([A-Z])\.\d+", table)

    if target:
        outcome, suffix = target.groups()

        if outcome in {"9", "15"}:
            target_id = outcome + suffix
        elif suffix == "A":
            target_id = outcome
        else:
            raise ValueError(
                f"Unexpected target suffix: {table}"
            )

        return target_id, "", "target_measure"

    supporting = re.fullmatch(r"SE(\d+)([a-z])\.\d+", table)

    if supporting:
        indicator_id = "".join(supporting.groups())

        return "", indicator_id, "supporting_indicator"

    raise ValueError(f"Unrecognised source table: {table}")



def inspect_dataset(path, source_url):
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()
    groups = defaultdict(list)

    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)

        required = {
            "Table_Number",
            "Measure",
            "Unit",
            "Year",
            "Data_Source",
        }

        if not required.issubset(reader.fieldnames or []):
            raise ValueError(f"Missing required fields: {path}")

        for row in reader:
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f"Malformed CSV record: {path}")

            key = (
                row["Table_Number"],
                row["Measure"],
                row["Unit"],
            )

            groups[key].append(row)

    if not groups:
        raise ValueError(f"Empty dataset: {path}")

    inventory = []

    for (table, measure, unit), rows in sorted(groups.items()):
        target_id, indicator_id, series_type = classify_table(table)

        periods = sorted({
            row["Year"] for row in rows
            if row["Year"]
        })

        attribution = sorted({
            row["Data_Source"] for row in rows
            if row["Data_Source"]
        })

        inventory.append({
            "target_id": target_id,
            "indicator_id": indicator_id,
            "series_type": series_type,
            "source_table": table,
            "release_date": RELEASE_DATE,
            "discovery_url": RELEASE_URL,
            "source_url": source_url,
            "sha256": checksum,
            "rights_holder": "unverified",
            "licence": "unverified",
            "attribution": " | ".join(attribution),
            "measure": measure,
            "unit": unit,
            "denominator": "unverified",
            "reporting_period": " | ".join(periods),
            "geography_vintage": "unverified",
            "revision_date": "unverified",
            "suppression_rules": "unverified",
            "supported_breakdowns": "unverified",
            "availability": "source_records_present",
            "fixture_permission": "unverified",
            "archive_permission": "unverified",
            "export_permission": "unverified",
            "disposition": "pending_review",
        })

    return inventory


def main():
    parser = argparse.ArgumentParser(
        description="Build the initial CTG source inventory."
    )

    parser.add_argument("data_directory", type=Path)
    parser.add_argument("output", type=Path)

    args = parser.parse_args()

    sources = discover_sources()
    inventory = []

    for outcome, url in sorted(sources.items()):
        path = args.data_directory / f"target-{outcome}.csv"

        if not path.is_file():
            raise FileNotFoundError(path)

        records = inspect_dataset(path, url)
        inventory.extend(records)

        print(
            f"Outcome {outcome}: "
            f"{len(records)} inventory entries"
        )

    temporary = args.output.with_suffix(".tmp")

    with temporary.open(
        "w", encoding="utf-8", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(inventory)

    temporary.replace(args.output)

    print(f"\nInventory entries: {len(inventory)}")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
