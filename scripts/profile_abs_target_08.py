#!/usr/bin/env python3
"""Compare release-pinned ABS and PC cells offline and write a private review report."""

import argparse
import csv
import hashlib
import json
import os
from collections import Counter
from dataclasses import asdict
from decimal import Decimal, localcontext
from pathlib import Path
from tempfile import NamedTemporaryFile

from audit_semantic_feasibility import cell_kind
from compatibility_sources import pc_cell, read_abs_cells, read_pc_actuals

DEFAULT_CONTRACT = Path(__file__).resolve().parents[1] / "docs/data/target-08-compatibility-v1.json"


def classification(mapping):
    disposition = mapping["classification"]
    if disposition == "contextual_only" and "pc_selector" not in mapping:
        return disposition
    if disposition == "unverified" and mapping.get("pc_selector"):
        return disposition
    raise ValueError(f"Unsupported comparison mapping: {mapping!r}")


def compare_values(pc, abs_cell):
    kinds = {"pc": cell_kind(pc.value), "abs": cell_kind(abs_cell.value)}
    # A status or comment can qualify even a numeric value. Keep it for review.
    qualified = abs_cell.fields["OBS_STATUS"] or abs_cell.fields["OBS_COMMENT"]
    if qualified or any(kind != "numeric" for kind in kinds.values()):
        return {"result": "not_compared", "abs_minus_pc": None, "value_kinds": kinds}
    left, right = Decimal(abs_cell.value), Decimal(pc.value)
    with localcontext() as ctx:
        # Align both decimal scales and allow a carry without rounding the difference.
        lowest_place = min(left.as_tuple().exponent, right.as_tuple().exponent)
        ctx.prec = max(left.adjusted(), right.adjusted()) - lowest_place + 2
        difference = left - right
    return {"result": "different" if difference else "equal",
            "abs_minus_pc": str(difference), "value_kinds": kinds}


def build_review(contract_path, pc_path, abs_paths):
    raw_contract = contract_path.read_bytes()
    spec = json.loads(raw_contract)
    if spec["contract_format"] != 1:
        raise ValueError(f"Unsupported contract format: {spec['contract_format']}")
    pc, abs_spec, measures = spec["pc"], spec["abs"], spec["measures"]
    dispositions = {item: classification(mapping) for item, mapping in measures.items()}
    actuals, pc_source = read_pc_actuals(pc_path, pc, contract_path.parent / pc["manifest"])
    cells = read_abs_cells(abs_paths, abs_spec, measures)
    if {key.item for key in cells} != set(measures):
        raise ValueError("Measure mappings and observed ABS items differ")
    pairs, context = [], []
    used_pc_cells = set()
    counts = Counter()
    for key, abs_cell in sorted(cells.items()):
        mapping = measures[key.item]
        disposition = dispositions[key.item]
        entry = {"slice": key._asdict(), "abs": asdict(abs_cell), "classification": disposition}
        if disposition == "contextual_only":
            context.append(entry)
            continue
        official = pc_cell(actuals, pc_source["filename"], key, spec["pc_geography_columns"],
                           mapping["pc_selector"])
        locator = (official.record, official.column)
        if locator in used_pc_cells:
            raise ValueError(f"Multiple ABS observations paired to PC cell {locator}")
        used_pc_cells.add(locator)
        comparison = compare_values(official, abs_cell)
        counts[comparison["result"]] += 1
        pairs.append(dict(entry, pc=asdict(official), **comparison))
    return {
        "mapping_version": spec["mapping_version"],
        "contract_sha256": hashlib.sha256(raw_contract).hexdigest(),
        "approval_status": "unapproved",
        "application_publication_snapshot": None,
        "pc_source": {**{k: pc[k] for k in ("publisher", "collection", "release")}, **pc_source},
        "abs_source": {k: v for k, v in abs_spec.items() if k != "headers"},
        "measures": measures,
        "unresolved": spec["unresolved"],
        "summary": {"paired_cells": len(pairs), "numerical_agreements": counts["equal"],
                    "numerical_differences": counts["different"], "not_compared": counts["not_compared"],
                    "contextual_cells": len(context), "approved_exact_equivalents": 0},
        "pairs": pairs,
        "context": context,
    }


def write_review(output, report):
    payload = (json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    output.parent.mkdir(parents=True, exist_ok=True)
    # Link the complete file into place without racing an existing or concurrent writer.
    with NamedTemporaryFile(dir=output.parent) as tmp:
        tmp.write(payload)
        tmp.flush()
        try:
            os.link(tmp.name, output)
        except FileExistsError:
            if output.read_bytes() != payload:
                raise FileExistsError(f"Different evidence already exists at {output}. Use a new path.")
    return hashlib.sha256(payload).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract", type=Path, default=DEFAULT_CONTRACT)
    parser.add_argument("--pc", type=Path, required=True, help="PC release CSV")
    parser.add_argument("--abs", dest="abs_paths", type=Path, action="append", required=True,
                        help="One captured ABS SDMX-CSV response. Repeat for each extract.")
    parser.add_argument("--output", type=Path, required=True, help="Private review JSON")
    args = parser.parse_args(argv)
    try:
        report = build_review(args.contract, args.pc, args.abs_paths)
        digest = write_review(args.output, report)
    except (ValueError, KeyError, OSError, csv.Error) as exc:
        parser.exit(1, f"Review failed: {exc}\n")
    print(json.dumps(report["summary"], sort_keys=True))
    print(f"SHA-256 {digest}  {args.output}")


if __name__ == "__main__":
    main()
