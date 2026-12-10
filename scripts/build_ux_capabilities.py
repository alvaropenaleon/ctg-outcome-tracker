#!/usr/bin/env python3
"""Profile structural UX evidence for the pinned CTG release; not an approval engine."""
import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
GEO = ('NSW', 'Vic', 'Qld', 'WA', 'SA', 'Tas', 'ACT', 'NT', 'Aust', 'Total', 'Total_5juris', 'Total_6juris', 'Aus Gov')
REGIONS = GEO[:8]
KEY = ('source_table', 'measure', 'unit')
RAW_KEY = ('Table_Number', 'Measure', 'Unit')
BASE = set(RAW_KEY) | {'Year', 'Data_Source'}
MARKERS = {'', '..', 'na', 'np'}  # literal tokens, not semantic classifications
KINDS = {'actual', 'trajectory', 'linear regression estimates',
         'estimated annual change', 'assessment of progress',
         'confidence in assessment of progress'}
FIELDS = ['target_id', 'indicator_id', 'series_type', 'source_table', 'measure',
          'unit', 'release_date', 'sha256', 'availability', 'export_permission',
          'reported_disaggregation', 'geography_vintage', 'suppression_rules',
          'row_count', 'headers', 'unclassified_headers', 'period_labels',
          'dimension_labels', 'description_labels', 'observed_kind_labels',
          'uncertainty_labels', 'geography_cell_counts', 'source_marker_counts',
          'numeric_zero_count', 'actual_numeric_regions', 'actual_national_rows',
          'actual_same_row_region_comparison_rows', 'actual_national_only_rows',
          'actual_repeated_period_slice_count', 'unlabelled_or_ambiguous_rows',
          'unlabelled_rows', 'conflicting_kind_rows',
          'unlabelled_same_row_region_comparison_rows',
          'unlabelled_national_only_rows', 'unlabelled_repeated_period_slice_count',
          'review_status']


def packed(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def numeric(value):
    try:
        return Decimal(value).is_finite()
    except InvalidOperation:
        return False


def profile(rows, headers):
    geos = [g for g in GEO if g in headers]
    descriptions = [h for h in headers if re.fullmatch(r'Description\d+', h)]
    # All non-core fields are evidence only; never infer their semantic role.
    dimensions = sorted(set(headers) - BASE - set(geos) - set(descriptions) - {'Uncertainty'})
    counts = {g: Counter() for g in geos}
    markers, kinds = Counter(), Counter()
    actual_regions, timelines = set(), defaultdict(set)
    zero = national = comparison = national_only = ambiguous = 0
    unlabelled = conflicting = unknown_comparison = unknown_national_only = 0
    unknown_timelines = defaultdict(set)
    for row in rows:
        labels = {row[h].strip().casefold() for h in descriptions} & KINDS
        kinds.update(labels)
        actual = labels == {'actual'} and not row.get('Uncertainty', '').strip()
        if len(labels) != 1:
            ambiguous += 1
        unlabelled += int(not labels)
        conflicting += int(len(labels) > 1)
        present = set()
        for g in geos:
            v = row[g].strip()
            if numeric(v):
                counts[g]['numeric'] += 1
                present.add(g)
                if Decimal(v) == 0:
                    zero += 1
            elif v.casefold() in MARKERS:
                counts[g]['raw_marker'] += 1
                markers[v] += 1
            else:
                counts[g]['other_text'] += 1
        regions = present & set(REGIONS)
        # Unlabelled numeric records are structural evidence, never confirmed actuals.
        # Exclude uncertainty rows and explicit non-actual/conflicting labels.
        if not labels and not row.get('Uncertainty', '').strip():
            unknown_comparison += int(len(regions) >= 2)
            unknown_national_only += int('Aust' in present and not regions)
            signature = tuple((h, row[h]) for h in headers
                              if h not in set(geos) | {'Year'})
            if row['Year'].strip():
                for g in present & (set(REGIONS) | {'Aust'}):
                    unknown_timelines[(signature, g)].add(row['Year'])
        if not actual:
            continue
        actual_regions.update(regions)
        national += int('Aust' in present)
        comparison += int(len(regions) >= 2)
        national_only += int('Aust' in present and not regions)
        # Preserve every other field in the signature. No cross-tabulation inference.
        signature = tuple((h, row[h]) for h in headers
                          if h not in set(geos) | {'Year'})
        if row['Year'].strip():
            for g in present & (set(REGIONS) | {'Aust'}):
                timelines[(signature, g)].add(row['Year'])
    def distinct(h):
        return sorted({r[h] for r in rows if r[h].strip()})
    return dict(row_count=len(rows), headers=packed(headers),
                unclassified_headers=packed(dimensions),
                period_labels=packed(distinct('Year')),
                dimension_labels=packed({h: distinct(h) for h in dimensions}),
                description_labels=packed({h: distinct(h) for h in descriptions}),
                observed_kind_labels=packed(dict(kinds)),
                uncertainty_labels=packed(distinct('Uncertainty') if 'Uncertainty' in headers else []),
                geography_cell_counts=packed({g: dict(c) for g, c in counts.items()}),
                source_marker_counts=packed(dict(markers)), numeric_zero_count=zero,
                actual_numeric_regions=packed(sorted(actual_regions)), actual_national_rows=national,
                actual_same_row_region_comparison_rows=comparison, actual_national_only_rows=national_only,
                actual_repeated_period_slice_count=sum(len(p) >= 2 for p in timelines.values()),
                unlabelled_or_ambiguous_rows=ambiguous,
                unlabelled_rows=unlabelled, conflicting_kind_rows=conflicting,
                unlabelled_same_row_region_comparison_rows=unknown_comparison,
                unlabelled_national_only_rows=unknown_national_only,
                unlabelled_repeated_period_slice_count=sum(len(p) >= 2 for p in unknown_timelines.values()),
                review_status='pending_semantic_boundary_and_rights_review')


def build(data_dir, inventory_path, manifest_path):
    # Reuse original manifest, checksums, grouping and source-table classification.
    from build_source_inventory import load_source_manifest, inspect_dataset, RELEASE_DATE
    sources = load_source_manifest(manifest_path)
    with inventory_path.open(encoding='utf-8-sig', newline='') as f:
        inventory = list(csv.DictReader(f, strict=True))
    if not inventory or {r['release_date'] for r in inventory} != {RELEASE_DATE}:
        raise ValueError('Inventory missing or release mismatch')
    profiles = {}
    for outcome, source in sorted(sources.items()):
        path = data_dir / source['filename']
        verified = inspect_dataset(path, source['source_url'], source['sha256'])
        groups = defaultdict(list)
        with path.open(encoding='utf-8-sig', newline='') as f:
            reader = csv.DictReader(f, strict=True)
            headers = reader.fieldnames or []
            if len(set(headers)) != len(headers):
                raise ValueError(f'Duplicate headers: {path}')
            for row in reader:
                groups[tuple(row[k] for k in RAW_KEY)].append(row)
        for item in verified:
            key = (item['sha256'], *(item[k] for k in KEY))
            if key in profiles:
                raise ValueError(f'Duplicate profile: {key}')
            profiles[key] = profile(groups[tuple(item[k] for k in KEY)], headers)
        print(f'Outcome {outcome}: {len(verified)} profiles; checksum PASS')
    result, seen = [], set()
    for item in inventory:
        out = {k: item.get(k, '') for k in FIELDS}
        if item['availability'] == 'source_records_present':
            key = (item['sha256'], *(item[k] for k in KEY))
            if key in seen or key not in profiles:
                raise ValueError(f'Inventory/profile mismatch: {key}')
            seen.add(key)
            out.update(profiles[key])
        else:
            if item['availability'] not in {'no_observations', 'no_source_reported', 'measurement_pending'} or item['source_table']:
                raise ValueError(f'Unexpected unavailable entry: {item}')
            out.update(row_count=0, review_status='definition_or_availability_review')
        result.append(out)
    if seen != set(profiles):
        raise ValueError('Some verified source groups are absent from inventory')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data_directory', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--inventory', type=Path, default=ROOT/'docs/data/source-inventory.csv')
    parser.add_argument('--manifest', type=Path, default=ROOT/'docs/data/source-manifest.csv')
    args = parser.parse_args()
    rows = build(args.data_directory, args.inventory, args.manifest)
    if args.output.resolve() in {args.inventory.resolve(), args.manifest.resolve()}:
        raise ValueError('Refusing to overwrite source inventory or manifest')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with NamedTemporaryFile(mode='w', encoding='utf-8', newline='', dir=args.output.parent, delete=False) as f:
            tmp = Path(f.name)
            writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        tmp.replace(args.output)
    finally:
        if tmp and tmp.exists():
            tmp.unlink()
    print(f'Capability inventory: {len(rows)} entries')
    print(f'Availability: {dict(Counter(r["availability"] for r in rows))}')
    print(f'Output: {args.output}')


if __name__ == '__main__':
    main()
