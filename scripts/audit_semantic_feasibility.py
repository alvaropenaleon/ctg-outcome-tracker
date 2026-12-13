#!/usr/bin/env python3
"""Local, release-pinned semantic feasibility audit; no inferred actuals or publication."""
import argparse
import csv
import hashlib
import io
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from decimal import Decimal, InvalidOperation
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
GEO = ('NSW','Vic','Qld','WA','SA','Tas','ACT','NT','Aust','Total','Total_5juris','Total_6juris','Aus Gov')
KINDS = {'actual','trajectory','linear regression estimates','estimated annual change','assessment of progress','confidence in assessment of progress'}
IDENTITY = ('target_id','indicator_id','series_type','source_table','measure','unit','release_date','availability','sha256')
RAW_KEY = ('Table_Number','Measure','Unit')

def read(path, expected_sha256=None):
    raw = path.read_bytes()
    if expected_sha256 and hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError(f'Source changed during audit: {path}')
    with io.TextIOWrapper(io.BytesIO(raw), encoding='utf-8-sig', newline='') as f:
        reader=csv.DictReader(f, strict=True)
        headers=reader.fieldnames or []
        if len(headers)!=len(set(headers)): raise ValueError(f'Duplicate headers: {path}')
        rows=list(reader)
    if any(None in r or any(v is None for v in r.values()) for r in rows): raise ValueError(f'Malformed rows: {path}')
    return headers,rows

def packed(x): return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(',',':'))

def cell_kind(v):
    v=v.strip()
    if not v: return 'blank'
    if v.casefold() in {'..','na','np'}: return 'marker:'+v.casefold()
    try:
        if Decimal(v).is_finite(): return 'numeric'
    except InvalidOperation: pass
    return 'other_text'

def role(row, descriptions):
    labels={row[h].strip().casefold() for h in descriptions}&KINDS
    return next(iter(labels)) if len(labels)==1 else 'conflicting' if labels else 'unlabelled'

def profile(rows, headers):
    descriptions=[h for h in headers if re.fullmatch(r'Description\d+',h)]
    geos=[h for h in GEO if h in headers]
    dimensions=sorted(set(headers)-set(GEO)-set(descriptions)-set(RAW_KEY)-{'Year','Data_Source','Uncertainty'})
    roles=Counter(); cells=Counter(); signatures=Counter(); duplicate_keys=Counter(); periods=defaultdict(set); region_rows=Counter(); national_rows=Counter(); description_values=defaultdict(set); uncertainty=Counter(); dimension_values=defaultdict(set); aggregate_cells=Counter(); normalized=0
    for row in rows:
        kind=role(row, descriptions); roles[kind]+=1
        populated=tuple(h for h in descriptions if row[h].strip())
        signatures[(kind,populated, bool(row.get('Uncertainty','').strip()))]+=1
        u=row.get('Uncertainty','').strip()
        if u: uncertainty[u]+=1
        for h in descriptions:
            if row[h].strip(): description_values[h].add(row[h])
        for h in dimensions:
            if row[h].strip(): dimension_values[h].add(row[h])
        # Preserve all source metadata in the identity. Never merge rows by guessed semantics.
        sig=tuple((h,row[h]) for h in headers if h not in GEO and h!='Year')
        present=[]
        for g in geos:
            v=row[g]; c=cell_kind(v); cells[c]+=1; normalized+=1
            duplicate_keys[(sig,row['Year'],g)]+=1
            if g in GEO[9:] and c=='numeric': aggregate_cells[g]+=1
            if c=='numeric': present.append(g)
            if c=='numeric' and row['Year'].strip() and g in GEO[:9] and not u:
                periods[(kind,sig,g)].add(row['Year'])
        if not u:
            if len(set(present)&set(GEO[:8]))>=2: region_rows[kind]+=1
            if 'Aust' in present and not set(present)&set(GEO[:8]): national_rows[kind]+=1
    return dict(rows=len(rows),wide_cells=normalized,roles=dict(roles),cell_types=dict(cells),
                shape_counts={packed(k):v for k,v in signatures.items()},
                description_cardinalities={k:len(v) for k,v in description_values.items()},
                dimension_cardinalities={k:len(v) for k,v in dimension_values.items()},
                uncertainty_labels=dict(uncertainty),aggregate_numeric_cells=dict(aggregate_cells),
                repeated_period_candidates=dict(Counter(k[0] for k,v in periods.items() if len(v)>=2)),
                regional_candidates=dict(region_rows),national_only_row_candidates=dict(national_rows),
                duplicate_source_metadata_cell_keys=sum(v-1 for v in duplicate_keys.values() if v>1),
                headers=sorted(headers))

def audit(data_dir, manifest, inventory, ux, collect=None):
    from build_source_inventory import load_source_manifest, inspect_dataset
    sources=load_source_manifest(manifest)
    _,inv=read(inventory); _,uxrows=read(ux)
    a=Counter(tuple(r[k] for k in IDENTITY) for r in inv); b=Counter(tuple(r[k] for k in IDENTITY) for r in uxrows)
    if a!=b or any(v!=1 for v in a.values()): raise ValueError('Source and UX inventory identities differ or duplicate')
    expected={(r['sha256'],r['source_table'],r['measure'],r['unit']) for r in inv if r['availability']=='source_records_present'}
    seen=set(); tables=[]; groups_out=[]; shape_tables=defaultdict(set); total_rows=0; total_cells=0
    for outcome,src in sorted(sources.items()):
        path=data_dir/src['filename']; verified=inspect_dataset(path,src['source_url'],src['sha256'])
        headers,rows=read(path,src['sha256']); by_table=defaultdict(list); by_group=defaultdict(list)
        if collect:
            collect(src, headers, rows)
        for row in rows:
            by_table[row['Table_Number']].append(row); by_group[tuple(row[k] for k in RAW_KEY)].append(row)
        for item in verified:
            key=(src['sha256'],item['source_table'],item['measure'],item['unit'])
            if key in seen or key not in expected: raise ValueError(f'Unexpected group {key}')
            seen.add(key); p=profile(by_group[key[1:]],headers)
            groups_out.append(dict(outcome=outcome,source_table=key[1],measure=key[2],unit=key[3],**p))
        for table,records in sorted(by_table.items()):
            p=profile(records,headers); total_rows+=p['rows']; total_cells+=p['wide_cells']
            for shape in p['shape_counts']: shape_tables[shape].add(table)
            tables.append(dict(outcome=outcome,source_table=table,sha256=src['sha256'],source_url=src['source_url'],group_count=sum(k[0]==table for k in by_group),**p))
        print(f'Outcome {outcome}: {len(by_table)} tables, {len(rows)} rows; checksum PASS')
    if seen!=expected: raise ValueError('Missing source groups')
    if len({t['source_table'] for t in tables})!=len(tables): raise ValueError('Table IDs overlap across files')
    summary=dict(files=len(sources),tables=len(tables),groups=len(groups_out),inventory_entries=len(inv),rows=total_rows,wide_cells=total_cells,structural_shapes=len(shape_tables),roles=dict(sum((Counter(t['roles']) for t in tables),Counter())),cell_types=dict(sum((Counter(t['cell_types']) for t in tables),Counter())),tables_with_unlabelled=sum('unlabelled' in t['roles'] for t in tables),tables_with_duplicate_metadata_keys=sum(t['duplicate_source_metadata_cell_keys']>0 for t in tables),semantic_approval='not established',rights_approval='not established')
    shapes=[dict(shape=json.loads(k),table_count=len(v),tables=sorted(v)) for k,v in sorted(shape_tables.items())]
    return summary,tables,groups_out,shapes

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data_directory', type=Path)
    parser.add_argument('output_directory', type=Path)
    for option, filename in [('manifest','source-manifest.csv'), ('inventory','source-inventory.csv'),
                             ('ux','ux-capabilities.csv')]:
        parser.add_argument('--' + option, type=Path, default=ROOT / 'docs/data' / filename)
    parser.add_argument('--capability-rules', type=Path, help='Release-bound analytical assessment registry')
    parser.add_argument('--abs-directory', type=Path, help='Private ABS capture directory')
    parser.add_argument('--historical-directory', type=Path, help='Private July 2025 PC directory')
    parser.add_argument('--review-directory', type=Path, help='Also verify the dated publisher evidence review')
    args = parser.parse_args()
    start = perf_counter()
    inputs = (args.capability_rules, args.abs_directory, args.historical_directory)
    if (any(inputs) or args.review_directory) and not all(inputs):
        parser.error('Specify all three analytical assessment inputs together')

    datasets = {}
    def collect(source, headers, rows):
        datasets[source['outcome']] = (source, headers, rows)

    summary, tables, groups, shapes = audit(args.data_directory, args.manifest, args.inventory,
                                            args.ux, collect if all(inputs) else None)
    reports = {'summary.json': summary, 'tables.json': tables, 'groups.json': groups,
               'structural-shapes.json': shapes}
    if all(inputs):
        from analytical_capabilities import assess
        reports.update(assess(datasets, args.data_directory, args.inventory, *inputs, review_directory=args.review_directory))
    out = args.output_directory
    out.mkdir(parents=True, exist_ok=True)
    for name in [*reports, 'mapping-review.csv']:
        if (out / name).exists():
            raise FileExistsError(f'Use a new output directory: {out / name}')
    for name, obj in reports.items():
        with (out / name).open('x', encoding='utf-8') as stream:
            json.dump(obj, stream, ensure_ascii=False, sort_keys=True,
                      indent=None if name == 'analytical-coverage.json' else 2)
            stream.write('\n')
    fields=['outcome','source_table','group_count','rows','explicit_actual_rows','unlabelled_rows','structural_shape_count','methodology_reference','mapping_rule_id','review_status','review_minutes','notes']
    with (out/'mapping-review.csv').open('x',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
        for t in tables: w.writerow({**{k:t[k] for k in fields[:4]},'explicit_actual_rows':t['roles'].get('actual',0),'unlabelled_rows':t['roles'].get('unlabelled',0),'structural_shape_count':len(t['shape_counts']),'review_status':'pending'})
    print(json.dumps(summary,indent=2)); print(f'Elapsed seconds: {perf_counter()-start:.2f}'); print(f'Local audit: {out}')
if __name__=='__main__': main()
