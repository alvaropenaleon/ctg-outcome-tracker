"""Slice evidence and review decisions for the optional Issue 3 semantic audit."""
import hashlib
import json
from collections import Counter, defaultdict

from analytical_sources import checked_bytes, historical_evidence, workbook_cells, workbook_series
from audit_semantic_feasibility import GEO, RAW_KEY, cell_kind, packed, read, role
from compatibility_sources import SourceCell
from profile_abs_target_08 import build_review, compare_values

CLASSIFICATIONS = {'reviewed_exact_equivalent', 'reviewed_compatible_comparison',
                   'contextual_only', 'incompatible', 'unverified'}
COMPARISON_AXES = {'definition','population','denominator','indigenous_status','age','sex',
                   'period','unit','geography','boundary_edition','method','availability'}
COMPARABLE = {'reviewed_exact_equivalent', 'reviewed_compatible_comparison'}


def fingerprint(value):
    return hashlib.sha256(packed(value).encode('utf-8')).hexdigest()


def structural_slices(rows, headers):
    """Group only identical non-period metadata; keep duplicate records and original tokens."""
    qualifiers = [h for h in headers if h not in GEO and h not in (*RAW_KEY, 'Year')]
    descriptions = [h for h in headers if h.startswith('Description')]
    geographies = [h for h in GEO if h in headers]
    groups = defaultdict(dict)
    for record, row in enumerate(rows, 1):
        group = tuple(row[k] for k in RAW_KEY)
        key = tuple(row[k] for k in qualifiers)
        slices = groups[group]
        if key not in slices:
            slices[key] = {'joint_dimensions_and_qualifications':dict(zip(qualifiers, key)),
                           'role':role(row, descriptions), 'periods':[]}
        values = {g:row[g] for g in geographies}
        numeric = [g for g in GEO[:9] if g in values and cell_kind(values[g]) == 'numeric']
        slices[key]['periods'].append({'period':row['Year'], 'record':record, 'values':values,
                                      'numeric_regions':numeric})
    for slices in groups.values():
        for entry in slices.values():
            periods = defaultdict(list)
            counts = Counter(p['period'] for p in entry['periods'])
            for obs in entry['periods']:
                eligible = (entry['role'] == 'actual' and obs['period'].strip() and
                            not entry['joint_dimensions_and_qualifications'].get('Uncertainty','').strip()
                            and counts[obs['period']] == 1)
                obs['jurisdiction_comparison_candidates'] = [
                    g for g in obs['numeric_regions'] if g in GEO[:8]] if eligible else []
                if len(obs['jurisdiction_comparison_candidates']) < 2:
                    obs['jurisdiction_comparison_candidates'] = []
                if eligible:
                    for g in obs['numeric_regions']:
                        periods[g].append(obs['period'])
            entry['trend_period_candidates'] = {g:p for g,p in periods.items() if len(p)>1}
    return groups


def coverage(datasets, inventory):
    series = {}
    for outcome, (source, headers, rows) in datasets.items():
        for group, slices in structural_slices(rows, headers).items():
            series[(source['sha256'], *group)] = (outcome, list(slices.values()))
    entries = []
    for row in inventory:
        outcome, slices = (None, [])
        if row['availability'] == 'source_records_present':
            outcome, slices = series.pop(tuple(row[k] for k in ('sha256','source_table','measure','unit')))
        entries.append(dict(inventory=row, outcome=outcome, slices=slices))
    if series:
        raise ValueError('Unrepresented source groups')
    definitions = sorted({r['target_id'] for r in inventory if r['target_id']})
    return dict(definitions=definitions, outcomes=sorted(datasets), series=entries,
                default_review='structural_candidate', default_compatibility='unverified',
                default_operations=[], default_ui=[], public_display='unverified', export='unverified',
                source_manifests={k:s for k,(s,_,_) in datasets.items()})


def validate_pc_operation(operation, slices):
    if len(slices) < 2 or any(s['role'] != 'actual' or s['value_kind'] != 'numeric'
                              or s['dimensions'].get('Uncertainty', '').strip() for s in slices):
        raise ValueError('PC comparisons require multiple unqualified explicit actual cells')
    if operation == 'within_pc_compare':
        if (len({(s['source'], s['record']) for s in slices}) != 1 or
                len({s['geography'] for s in slices}) != len(slices) or
                any(s['geography'] not in GEO[:8] for s in slices)):
            raise ValueError('Jurisdiction comparison requires distinct regions on the same source record')
    else:
        identities = {(s['source'], s['geography'], packed({k:v for k,v in s['dimensions'].items()
                                                           if k != 'Year'})) for s in slices}
        periods = {s['period'] for s in slices}
        if len(identities) != 1 or len(periods) != len(slices) or '' in periods:
            raise ValueError('Trend requires distinct periods for the same joint statistical slice')


def signed_off(value):
    return isinstance(value, str) and bool(value.strip()) and value != 'pending'


def decision(rule, dependencies):
    """A stored digest binds the enumerated observations and the entire review decision."""
    material = {k:v for k,v in rule.items() if k != 'evidence_sha256'}
    digest = fingerprint([material, dependencies])
    status = rule['review']['status']
    permitted = rule['operations']
    classification = rule['compatibility']
    if classification not in CLASSIFICATIONS or status not in {'engineering_review', 'maintainer_approved'}:
        raise ValueError('Unknown review vocabulary')
    if not rule['review']['reviewer'] or not rule['methodology'] or not dependencies['slices']:
        raise ValueError('Review requires an identified reviewer, methodology and exact slices')
    valid_ops = {'inspect_pair', 'standalone', 'within_pc_compare', 'inspect_roles',
                 'release_lookup', 'definition', 'method_reference', 'inspect_marker',
                 'trend', 'difference', 'cross_source_compare'}
    if set(permitted) - valid_ops or set(rule['ui']) - set(permitted):
        raise ValueError('Unknown operation or UI without a supporting operation')
    rights = rule['rights']
    if any(rights[k] not in {'permitted','restricted','unverified'} for k in ('display','export')):
        raise ValueError('Unknown rights decision')
    if status == 'maintainer_approved' and not signed_off(rule['review']['statistical_signoff']):
        raise ValueError('Missing statistical sign-off')
    if classification in COMPARABLE and status != 'maintainer_approved':
        raise ValueError('Positive equivalence or comparison requires statistical sign-off')
    if classification in COMPARABLE:
        axes = rule['methodology'].get('comparison_axes', {})
        allowed = {'agrees'} if classification == 'reviewed_exact_equivalent' else {'agrees','qualified'}
        if not COMPARISON_AXES.issubset(axes) or any(
                axes[k].get('status') not in allowed or not axes[k].get('evidence')
                for k in COMPARISON_AXES):
            raise ValueError('Reviewed comparison requires evidence for each statistical axis')
    if 'cross_source_compare' in permitted and classification not in COMPARABLE:
        raise ValueError('Cross-publisher comparison requires a reviewed relationship')
    if rule['relationship'] not in {'within_pc_release','within_pc_across_releases','pc_abs','pc_abs_method_reference'}:
        raise ValueError('Unknown source relationship')
    if rule['relationship'].startswith('pc_abs') and {'difference','trend','within_pc_compare'} & set(permitted):
        raise ValueError('Cross-source analysis requires the explicit cross_source_compare operation')
    if classification in {'contextual_only','incompatible'} and {'difference','cross_source_compare'} & set(permitted):
        raise ValueError('Comparison incompatible with this relationship')
    if classification == 'incompatible' and 'trend' in permitted:
        raise ValueError('Trend across a methodological break')
    availability = rule['availability']
    if availability not in {'observed','source_marker_unresolved','reviewed_suppressed',
                             'no_observations','reference_only'}:
        raise ValueError('Unknown statistical availability')
    if availability in {'source_marker_unresolved','reviewed_suppressed'} and set(permitted) - {'inspect_marker'}:
        raise ValueError('A qualified marker cannot be used as a numerical observation')
    if availability == 'reviewed_suppressed' and not signed_off(rule['review']['statistical_signoff']):
        raise ValueError('Suppression interpretation requires a reviewed source key')
    if availability in {'no_observations','reference_only'} and set(permitted) - {'definition','method_reference'}:
        raise ValueError('Definition and metadata references cannot supply observations')
    for operation in ('within_pc_compare','trend'):
        if rule['relationship'] == 'within_pc_release' and operation in permitted:
            validate_pc_operation(operation, dependencies['slices'])
    if digest != rule['evidence_sha256']:
        return dict(status='revalidation_required', availability='unverified', compatibility='unverified', operations=[], ui={},
                    public_display=False, public_ui={}, export=False, observed_sha256=digest)
    signed = status == 'maintainer_approved' and signed_off(rule['review']['rights_signoff'])
    public = signed and rights['display'] == 'permitted'
    return dict(status=status, availability=availability, compatibility=classification, operations=permitted, ui=rule['ui'],
                public_display=public, public_ui={op:view for op,view in rule['ui'].items()
                                                  if public and op != 'inspect_pair'},
                export=signed and rights['export'] == 'permitted', observed_sha256=digest)


def pc_slice(datasets, outcome, record, geo):
    source, headers, rows = datasets[outcome]
    if record < 1 or geo not in GEO:
        raise ValueError('Invalid PC cell locator')
    row = rows[record-1]
    return dict(source=source['filename'], record=record, geography=geo, period=row['Year'],
                role=role(row, [h for h in headers if h.startswith('Description')]),
                dimensions={k:v for k,v in row.items() if k not in GEO},
                geography_cell_kinds={g:cell_kind(row[g]) for g in headers if g in GEO},
                value=row[geo], value_kind=cell_kind(row[geo]))


def workbook_evidence(rule, datasets, series):
    outcome = rule['outcome']
    result = []
    paired_records = set()
    for obs in workbook_cells(series, rule['workbook_items']):
        cell = pc_slice(datasets, outcome, obs['pc_record'], 'Vic')
        if cell['record'] in paired_records:
            raise ValueError(f"Duplicate Victoria PC cell in workbook comparison: {cell['record']}")
        paired_records.add(cell['record'])
        unit = {'percent':'%', 'persons':'no.'}[obs['unit']]
        if (cell['period'] != obs['period'] or cell['dimensions']['Unit'] != unit or
                cell['role'] != 'actual' or cell['dimensions'].get('Uncertainty', '').strip() or
                cell['dimensions']['Table_Number'] != f'CtG{int(outcome)}A.1'):
            raise ValueError(f"PC and ABS locator disagreement for {obs['item']}")
        left = SourceCell(cell['source'], cell['record'], 'value', cell['role'], cell)
        # The workbook has no SDMX status fields. Its raw cell text supplies the value kind.
        right = SourceCell('STE_2.xlsx', obs['item_list_row'], 'value', 'unlabelled',
                           dict(obs, OBS_STATUS='', OBS_COMMENT=''))
        result.append(dict(pc=cell, abs=obs, **compare_values(left, right)))
    return result


def effective_rule(registry, record):
    rule = dict(record)
    # The later publisher review has its own version and evidence binding.
    rule.pop("publisher_review", None)
    rule['review'] = registry['review_profiles'][rule.pop('review_profile')]
    rule['rights'] = registry['rights_profiles'][rule.pop('rights_profile')]
    if 'axes_profile' in rule:
        shared = registry['comparison_axes'][rule.pop('axes_profile')]
        method = dict(rule['methodology'])
        method['comparison_axes'] = {**shared, **method['comparison_axes']}
        rule['methodology'] = method
    return rule


def assess(datasets, current_dir, inventory_path, rules_path, abs_dir, historical_dir, review_directory=None):
    rules = json.loads(rules_path.read_text())
    if rules['format'] != 1:
        raise ValueError('Unsupported analytical capability contract')
    capture = json.loads(checked_bytes(abs_dir/'manifest.json', rules['abs_manifest_sha256']))
    artifacts = {a['filename']:a for a in capture['artifacts']}
    def captured(name):
        return checked_bytes(abs_dir/name, artifacts[name]['sha256'])
    book, items = captured('STE_2.xlsx'), captured('14100DO0010_2011-25.xlsx')
    contract_path = rules_path.parent/'target-08-compatibility-v1.json'
    spec = json.loads(checked_bytes(contract_path, rules['target_08_contract_sha256']))
    extracts = spec['abs']['extracts']
    if any(spec['abs'][k] != capture[k] for k in ('collection','release','updated_at','dataflow')):
        raise ValueError('Target 8 contract and ABS archive disagree')
    employment = build_review(contract_path, current_dir/'target-08.csv', [abs_dir/n for n in extracts])
    if (any(employment['pc_source'][k] != datasets['08'][0][k] for k in ('source_url','release','sha256'))
            or any(artifacts[n]['sha256'] != extracts[n]['sha256'] for n in extracts)):
        raise ValueError('Target 8 pilot provenance differs from audit inputs')
    history = historical_evidence(historical_dir, datasets, rules['historical_sources'], rules['historical_cases'])
    _, inventory = read(inventory_path)
    structural = coverage(datasets, inventory)
    selected = [item for record in rules['rules'] for item in record.get('workbook_items', {})]
    regional = workbook_series(book, items, selected)
    api_series = {}
    for entry in [*employment['pairs'], *employment['context']]:
        item = entry['slice']['item']
        series = api_series.setdefault(item, dict(mapping=employment['measures'][item], cells=[]))
        series['cells'].append(dict(slice=entry['slice'], observation=entry['abs']))
    structural['abs'] = dict(workbook_series=regional, sdmx_series=api_series,
                             capture={k:capture[k] for k in ('publisher','collection','release','updated_at',
                                                            'dataflow','artifacts','rights')},
                             scope='Selected Census items only; workbook values are for Victoria.')
    if sorted(structural['definitions']) != sorted(rules['definitions']) or len(structural['outcomes']) != 17:
        raise ValueError('Framework coverage changed')
    if any(r['release_date'] != rules['pc_release'] for r in inventory) or any(
            s['release'] != rules['pc_release'] for s,_,_ in datasets.values()):
        raise ValueError('PC release differs from analytical registry')
    results = {}
    for record in rules['rules']:
        rule = effective_rule(rules, record)
        case = rule['id']
        if case in results:
            raise ValueError(f'Duplicate capability rule {case}')
        outcome = rule['outcome']
        deps = {'mapping_version':rules['mapping_version'], 'pc_source':datasets[outcome][0],
                'pc_release':rules['pc_release'], 'methodology':rule['methodology'],
                'pc_series_metadata':[r for r in inventory if r['source_table'] in rule['tables']]}
        if 'workbook_items' in rule:
            slices = workbook_evidence(rule, datasets, regional)
        elif case == 'employment-pairs':
            slices = employment['pairs']
        elif case == 'employment-context':
            slices = employment['context']
        elif case == 'essential-services':
            slices = [r for r in inventory if r['target_id'] == '9B']
            if len(slices) != 1 or slices[0]['availability'] != 'no_observations':
                raise ValueError('Changed Target 9B availability')
        elif case == 'employment-history':
            slices = history[outcome]['national_actuals']
        elif 'historical_cases' in rule:
            slices = [s for s in history[outcome]['slices'] if s['name'] in rule['historical_cases']]
            if len(slices) != len(rule['historical_cases']):
                raise ValueError(f'Missing historical slice for {case}')
        else:
            slices = [pc_slice(datasets, outcome, n, geo) for n, geo in rule['pc_cells']]
        if 'workbook_items' in rule or case in {'employment-pairs','employment-context'}:
            deps['abs_release'] = {k:capture[k] for k in ('collection','release','updated_at','dataflow','rights')}
            deps['abs_artifacts'] = {k:artifacts[k] for k in rule['abs_artifacts']}
            if case.startswith('employment'):
                deps['target_08_contract_sha256'] = rules['target_08_contract_sha256']
        if case == 'employment-history' or 'historical_cases' in rule:
            deps['previous_source'] = history[outcome]['previous']
        deps['slices'] = slices
        results[case] = dict(decision=decision(rule, deps), evidence=deps, review=rule['review'],
                             rights=rule['rights'], relationship=rule['relationship'])
    review = dict(mapping_version=rules['mapping_version'], evidence_type='pinned_private_originals',
                  pc_authority='official target observations and assessments', rules=results,
                  historical_releases=history, target_08_summary=employment['summary'])
    if review_directory is not None:
        from review_publisher_evidence import verify_review
        review['publisher_review'] = verify_review(rules, results, review_directory)
    return {'analytical-review.json':review, 'analytical-coverage.json':structural}
