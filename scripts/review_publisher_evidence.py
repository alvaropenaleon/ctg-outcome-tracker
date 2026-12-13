"""Apply dated engineering findings to already verified slices, without granting publication rights."""
from collections import Counter
from decimal import Decimal
import hashlib

from analytical_sources import checked_bytes, sheet_rows
from audit_semantic_feasibility import packed

BLOCKED = 'unverified_due_to_specific_missing_evidence'
FINDINGS = {'reviewed_exact_equivalent', 'reviewed_compatible_comparison', 'contextual_only',
            'incompatible', BLOCKED}


def digest(value):
    return hashlib.sha256(packed(value).encode('utf-8')).hexdigest()


def june_denominator(rows):
    """Persons aged 10–17 in the two June columns surrounding December 2023."""
    if 'Australia' not in rows[3]['A'] or rows[6]['B'] != 'At 30 June':
        raise ValueError('Wrong population or reference date in ABS population workbook')
    if rows[144]['A'] != 'Persons' or [rows[7][c] for c in ('N', 'O')] != ['2023', '2024']:
        raise ValueError('Wrong sex scope or years in population selection')
    if [rows[i]['A'] for i in range(155, 163)] != [str(i) for i in range(10, 18)]:
        raise ValueError('Wrong ages in ABS population selection')
    sums = [sum(Decimal(rows[i][c]) for i in range(155, 163)) for c in ('N', 'O')]
    return dict(june_totals=list(map(str, sums)), december_midpoint=str(sum(sums) / 2))


def source_finding(spec, slices):
    """Each exception selects concrete cells within the pinned original decision."""
    counts = Counter()
    findings = []
    for index, cell in enumerate(slices):
        scope = cell.get('slice', {})
        choice = spec
        for key, exception in enumerate(spec.get('exceptions', [])):
            selector = exception['match']
            if not selector or not set(selector) <= {'period','item','region_code','region_type'}:
                raise ValueError('Unsupported exception selector')
            if all(scope.get(k) == v for k, v in selector.items()):
                if choice is not spec:
                    raise ValueError('Overlapping slice decisions')
                counts[key] += 1
                choice = exception
        classification = spec['default_classification'] if choice is spec else choice['classification']
        if classification not in FINDINGS:
            raise ValueError('Unknown engineering classification')
        if classification == BLOCKED and not all(choice.get(k) for k in ('missing','consulted','action')):
            raise ValueError('Unresolved relationship needs a source, missing evidence and resolution action')
        findings.append(dict(evidence_index=index, classification=classification,
                             **{k:choice[k] for k in ('missing','consulted','action') if k in choice}))
    for i, exception in enumerate(spec.get('exceptions', [])):
        if counts[i] != exception['expected_cells']:
            raise ValueError('Exception coverage differs from the reviewed evidence')
    return findings


def verify_review(registry, evidence, directory):
    edition = registry['publisher_review']
    inputs = {k:checked_bytes(directory / s['filename'], s['sha256'])
              for k, s in edition['artifacts'].items()}
    table = sheet_rows(inputs['abs_cube'], 'Table 1', last_row=57)
    confirmation = {}
    locations = {('2','2016'):20, ('2','2021'):22, ('AUS','2016'):10, ('AUS','2021'):12}
    for case in ('attainment','engagement','employment-pairs','housing'):
        for pair in evidence[case]['evidence']['slices']:
            obs = pair['abs']
            selector = pair.get('slice', obs)
            item, region, period = (selector[k] for k in ('item','region_code','period'))
            row = locations[region, period]
            col = edition['cube_columns'][item]
            raw = table[row][col]
            external = obs['fields']['OBS_VALUE'] if 'fields' in obs else obs['value']
            if (table[row]['A'],table[row]['C']) != (region,period):
                raise ValueError('Unexpected ABS geography or period')
            # XLSX serialises some one-decimal published percentages as binary floating-point text.
            value = Decimal(raw)
            if item in edition['percentage_items']:
                value = value.quantize(Decimal('0.1'))
            if value != Decimal(external):
                raise ValueError(f'ABS formats disagree at Table 1!{col}{row}')
            confirmation[f'{col}{row}'] = dict(item=item, geography=region, period=period,
                                                cube_text=raw, extract_text=external)
    if len(confirmation) != 30:
        raise ValueError('Missing or duplicate Census pairs')
    territories = {}
    for row in (55, 57):
        values = table[row]
        if (values['A'], values['B']) != ('9', 'Other Territories'):
            raise ValueError('Other Territories evidence differs from the reviewed geography')
        territories[values['C']] = dict(employed=values['CS'], applicable=values['CU'],
                                        published_percent=values['CT'])
    pc8 = sheet_rows(inputs['pc8'], 'Table CtG8A.1', last_row=23)
    if pc8[23]['O'] != '11300' or table[20]['CS'] != '11306':
        raise ValueError('Target 8 count evidence changed')
    vic = {p['slice']['item']:p for p in evidence['employment-pairs']['evidence']['slices']
           if p['slice']['region_code'] == '2' and p['slice']['period'] == '2016'}
    counts = [Decimal(vic['ING_LFSP1']['pc']['fields']['Vic']), Decimal(table[20]['CS'])]
    den = Decimal(table[20]['CU'])
    if str(counts[0]) != pc8[23]['O'] or Decimal(vic['ING_LFSP3']['pc']['fields']['Vic']) != den:
        raise ValueError('Victoria count or denominator differs between inspected representations')
    discrepancy = dict(pc_count=str(counts[0]), abs_count=str(counts[1]), denominator=str(den),
                       published_percent=[vic['ING_LFSP2']['pc']['fields']['Vic'],table[20]['CT']],
                       percent_from_released_counts=[str((n * 100 / den).quantize(Decimal('0.1')))
                                                     for n in counts], cause='unresolved')
    police = sheet_rows(inputs['pc11'], 'Table SE11c.1')
    justice = sheet_rows(inputs['pc11'], 'Table CtG11A.1')
    languages = sheet_rows(inputs['pc16'], 'Table CtG16A.2')
    qualifications = {
        'pc11_Table_SE11c.1': {'O6': police[6]['O'], 'key': police[47]['C'],
                              'quality_note': police[50]['C']},
        'pc11_Table_CtG11A.1': {'AD95': justice[95]['AD'], 'AE95': justice[95]['AE'],
                               'interval_note': justice[120]['C'], 'code_key': justice[121]['C']},
        'pc16_Table_CtG16A.2': {'N6:V6':[languages[6][c] for c in 'NOPQRSTUV'],
                                'key':languages[43]['C']}
    }
    population = june_denominator(sheet_rows(inputs['abs_population'], 'Table 9', last_row=162))
    pc_denominator, = evidence['detention-population']['evidence']['slices']
    population['pc_published'] = pc_denominator['value']
    if Decimal(population['december_midpoint']).quantize(Decimal('1')) != Decimal(pc_denominator['value']):
        raise ValueError('ABS December midpoint differs at PC published precision')

    reviewed = {}
    for record in registry['rules']:
        case = record['id']
        decision = evidence[case]['decision']
        spec = record['publisher_review']
        if (decision['status'] == 'revalidation_required' or
                decision['observed_sha256'] != spec['base_evidence_sha256']):
            raise ValueError(f'{case} requires review against its new base evidence')
        references = {key:edition['references'][key] for key in spec['references']}
        rights = {key:edition['rights'][key] for key in spec['rights']}
        material = {k:v for k,v in spec.items() if k != 'review_sha256'}
        binding = [edition['version'], edition['date'], edition['reviewer'], edition['artifacts'],
                   edition['cube_columns'], edition['percentage_items'], references, rights, material]
        if digest(binding) != spec['review_sha256']:
            raise ValueError(f'Publisher evidence or review changed for {case}')
        findings = source_finding(spec, evidence[case]['evidence']['slices'])
        reviewed[case] = dict(spec, findings=findings, reviewer=edition['reviewer'],
                              rights_findings=rights, cited_evidence=references)
    return dict(version=edition['version'], date=edition['date'], reviewer=edition['reviewer'],
                artifacts=edition['artifacts'], decisions=reviewed, cube_cells=confirmation,
                population_check=population, victoria_2016=discrepancy,
                publisher_qualifications=qualifications, other_territories=territories)
