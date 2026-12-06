
import argparse
import csv
import hashlib
import re
from collections import defaultdict
from pathlib import Path
from discover_sources import RELEASE_URL
from urllib.parse import parse_qs, urlsplit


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
    "official_description",
    "reported_table_reference",
    "collection_name",
    "collection_frequency",
    "reported_disaggregation",
    "metadata_source",
    "metadata_sha256",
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

def load_source_manifest(path):
    sources = {}

    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file, strict=True)

        for row in reader:
            outcome = row["outcome"]

            if outcome in sources:
                raise ValueError(
                    f"Duplicate source: {outcome}"
                )

            if row["filename"] != f"target-{outcome}.csv":
                raise ValueError(
                    f"Invalid filename: {outcome}"
                )

            if not re.fullmatch(
                r"[0-9a-f]{64}", row["sha256"]
            ):
                raise ValueError(
                    f"Invalid checksum: {outcome}"
                )

            url = urlsplit(row["source_url"])

            if (
                url.scheme != "https"
                or url.hostname != "assets.pc.gov.au"
                or not url.path.lower().endswith(".csv")
                or not parse_qs(url.query).get("VersionId")
            ):
                raise ValueError(
                    f"Invalid versioned URL: {outcome}"
                )

            sources[outcome] = row

    expected = {f"{n:02d}" for n in range(1, 18)}

    if set(sources) != expected:
        raise ValueError("Incomplete source manifest")

    return sources

def inspect_dataset(path, source_url, expected_sha256):
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()

    if checksum != expected_sha256:
        raise ValueError(
            f"Source checksum mismatch: {path.name}\n"
            f"Expected: {expected_sha256}\n"
            f"Received: {checksum}"
        )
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

def load_collection_metadata(path):
    metadata = {}

    with path.open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            identifier = row.pop("framework_id")

            if identifier in metadata:
                raise ValueError(
                    f"Duplicate metadata identifier: {identifier}"
                )

            metadata[identifier] = row

    return metadata


def enrich_inventory(inventory, metadata):
    for record in inventory:
        identifier = (
            record["target_id"] or record["indicator_id"]
        )

        # Attachment 3 combines Targets 15A and 15B.
        metadata_id = (
            "15" if identifier in {"15A", "15B"}
            else identifier
        )

        if metadata_id not in metadata:
            raise ValueError(
                f"Missing collection metadata: {identifier}"
            )

        record.update(metadata[metadata_id])

        record["disposition"] = (
            "identified_pending_semantic_and_rights_review"
        )

    return inventory

def add_unavailable_entries(inventory, metadata):
    unavailable = [
        (
            "9B",
            "",
            "target_measure",
            "no_observations",
            "No observations in the July 2026 release",
        ),
        (
            "",
            "13c",
            "supporting_indicator",
            "no_source_reported",
            "No collection or source table reported in Attachment 3",
        ),
    ]

    for number in range(1, 5):
        unavailable.append((
            f"PR{number}",
            "",
            "priority_reform",
            "measurement_pending",
            "Agreed measurement approach pending",
        ))

    for target, indicator, kind, availability, reason in unavailable:
        record = dict.fromkeys(FIELDS, "not_applicable")

        record.update({
            "target_id": target,
            "indicator_id": indicator,
            "series_type": kind,
            "source_table": "",
            "release_date": RELEASE_DATE,
            "discovery_url": RELEASE_URL,
            "source_url": "",
            "sha256": "",
            "availability": availability,
            "disposition": reason,
            "metadata_source": (
                "July 2026 Annual Data Compilation Report"
            ),
        })

        identifier = target or indicator

        if identifier in metadata:
            record.update(metadata[identifier])

        inventory.append(record)

    return inventory

def main():
    parser = argparse.ArgumentParser(
        description="Build the initial CTG source inventory."
    )

    parser.add_argument("data_directory", type=Path)
    parser.add_argument("output", type=Path)

    parser.add_argument(
        "--metadata",
        type=Path,
        default=(
            Path(__file__).resolve().parents[1]
            / "docs/data/attachment-3-metadata.csv"
        ),
    )

    parser.add_argument(
        "--manifest",
        type=Path,
        default=(
            Path(__file__).resolve().parents[1]
            / "docs/data/source-manifest.csv"
        ),
    )

    args = parser.parse_args()

    sources = load_source_manifest(args.manifest)
    inventory = []

    for outcome, source in sorted(sources.items()):
        path = args.data_directory / source["filename"]

        if not path.is_file():
            raise FileNotFoundError(path)

        records = inspect_dataset(
            path,
            source["source_url"],
            source["sha256"],
        )
        inventory.extend(records)

        print(
            f"Outcome {outcome}: "
            f"{len(records)} inventory entries"
        )

    metadata = load_collection_metadata(args.metadata)
    inventory = enrich_inventory(inventory, metadata)
    inventory = add_unavailable_entries(
        inventory,
        metadata,
    )

    temporary = args.output.with_suffix(".tmp")

    with temporary.open(
        "w", encoding="utf-8", newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=FIELDS,
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(inventory)

    temporary.replace(args.output)

    print(f"\nInventory entries: {len(inventory)}")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
