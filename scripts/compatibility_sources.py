"""Read pinned publisher CSVs without changing source values or inferring dimensions."""

import csv
import hashlib
import io
import re
from dataclasses import dataclass
from typing import NamedTuple
from urllib.parse import parse_qs, urlsplit

from audit_semantic_feasibility import role
from build_source_inventory import load_source_manifest
from build_ux_capabilities import GEO, REGIONS
from reconcile_target_08 import select_one


class Slice(NamedTuple):
    item: str
    region_type: str
    region_code: str
    period: str


@dataclass(frozen=True)
class SourceCell:
    artifact: str
    record: int  # One-based CSV data record, excluding the header.
    column: str
    observation_role: str
    fields: dict

    @property
    def value(self):
        return self.fields[self.column]


def csv_records(raw, expected_headers, artifact):
    # Parse the same bytes that were fingerprinted, including quoted multiline fields.
    with io.TextIOWrapper(io.BytesIO(raw), encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != expected_headers or len(set(expected_headers)) != len(expected_headers):
            raise ValueError(f"Unknown CSV schema in {artifact}: {reader.fieldnames}")
        for record, fields in enumerate(reader, 1):
            if None in fields or None in fields.values():
                raise ValueError(f"Malformed CSV in {artifact}, data record {record}")
            yield record, fields


def read_abs_cells(paths, spec, measures):
    extracts = spec["extracts"]
    by_hash = {extract["sha256"]: name for name, extract in extracts.items()}
    if not extracts or len(by_hash) != len(extracts):
        raise ValueError("Missing or ambiguous ABS artifact fingerprints in contract")
    cells = {}
    for path in paths:
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        name = by_hash.pop(digest, None)
        if name is None:
            raise ValueError(f"Unknown or repeated ABS artifact checksum: {path.name} ({digest})")
        extract = extracts[name]
        if not extract["items"] or not extract["periods"]:
            raise ValueError(f"Empty observation selection in contract for {name}")
        # Only the item/period combinations declared for this one extract are expected.
        required = {Slice(item, extract["region_type"], extract["region_code"], period)
                    for item in extract["items"] for period in extract["periods"]}
        for record, row in csv_records(raw, spec["headers"], name):
            key = Slice(row["MEASURE"], row["REGIONTYPE"], row[spec["geography_field"]], row["TIME_PERIOD"])
            if key in cells:
                raise ValueError(f"Duplicate ABS observation in {name}, data record {record}: {key}")
            if key not in required or key.item not in measures:
                raise ValueError(f"Unexpected ABS observation in {name}, data record {record}: {key}")
            expected = {"DATAFLOW": spec["dataflow"], "FREQUENCY": spec["frequency"],
                        "UNIT_MULT": spec["unit_multiplier"], "UNIT_MEASURE": measures[key.item]["unit"]}
            for field, value in expected.items():
                if row[field] != value:
                    raise ValueError(f"Unexpected {field} in {name}, data record {record}: {row[field]!r}")
            cells[key] = SourceCell(name, record, "OBS_VALUE", "unlabelled", row)
            required.remove(key)
        if required:
            raise ValueError(f"Missing ABS observations in {name}: {sorted(required)}")
    if by_hash:
        raise ValueError(f"Missing ABS artifacts: {sorted(by_hash.values())}")
    return cells


def read_pc_actuals(path, spec, manifest_path):
    source = load_source_manifest(manifest_path)[spec["outcome"]]
    manifest_release = source.get("release")
    if not manifest_release or manifest_release != spec["release"]:
        raise ValueError(f"PC release mismatch: manifest {manifest_release!r}, contract {spec['release']!r}")
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != source["sha256"]:
        raise ValueError(f"PC checksum mismatch: {path.name} ({digest})")
    descriptions = [field for field in spec["headers"] if re.fullmatch(r"Description\d+", field)]
    actuals = []
    for record, row in csv_records(raw, spec["headers"], source["filename"]):
        if not all(row[field] == value for field, value in spec["selector"].items()):
            continue
        if role(row, descriptions) == "actual" and not row.get("Uncertainty", "").strip():
            actuals.append(dict(row, _record=record))
    revision = parse_qs(urlsplit(source["source_url"]).query)["VersionId"][0]
    return actuals, dict(source, publisher_revision_id=revision)


def pc_cell(actuals, artifact, key, geography_columns, selector):
    column = geography_columns[key.region_type][key.region_code]
    if column not in (*REGIONS, "Aust"):
        raise ValueError(f"Unreviewed PC comparison geography: {column}")
    row = select_one(actuals, Year=key.period, **selector)
    fields = {k: v for k, v in row.items() if k != "_record" and (k not in GEO or k == column)}
    return SourceCell(artifact, row["_record"], column, "actual", fields)
