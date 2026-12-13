"""Read the pinned Victoria workbook and compare bounded PC publication snapshots offline."""
import csv
import hashlib
import io
import re
from decimal import Decimal
from pathlib import PurePosixPath
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from audit_semantic_feasibility import GEO, cell_kind, role


def checked_bytes(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f'Unknown source fingerprint for {path.name}')
    return raw


def sheet_rows(raw, sheet_name, last_row=None):
    # Resolve worksheet relationships. Sheet ordinal and display order are independent.
    with ZipFile(io.BytesIO(raw)) as book:
        sheets = ET.fromstring(book.read('xl/workbook.xml')).findall('.//{*}sheet')
        sheet, = [s for s in sheets if s.get('name') == sheet_name]
        relationship = sheet.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']
        rels = ET.fromstring(book.read('xl/_rels/workbook.xml.rels'))
        target, = [r.attrib['Target'] for r in rels if r.attrib['Id'] == relationship]
        member = PurePosixPath('xl') / target if not target.startswith('/') else target[1:]
        strings = [''.join(s.itertext()) for s in ET.fromstring(book.read('xl/sharedStrings.xml'))]
        rows = {}
        with book.open(str(member)) as stream:
            for _, row in ET.iterparse(stream, events=('end',)):
                if not row.tag.endswith('}row') and row.tag != 'row':
                    continue
                index = int(row.attrib['r'])
                if last_row is not None and index > last_row:
                    break
                fields = {}
                for cell in row.findall('{*}c'):
                    col, = re.findall(r'^([A-Z]+)\d+$', cell.attrib['r'])
                    value = cell.findtext('{*}v', '')
                    if cell.get('t') == 'inlineStr':
                        value = ''.join(cell.find('{*}is').itertext())
                    elif cell.get('t') == 's':
                        value = strings[int(value)]
                    fields[col] = value
                rows[index] = fields
                row.clear()
        return rows


def workbook_series(book, items, selected):
    observations = sheet_rows(book, 'ING_POP')
    catalogue = sheet_rows(items, 'Aboriginal&TorresStraitIslander')
    header = observations[3]
    if [header[k] for k in 'ABC'] != ['Measure code', 'Parent Description', 'Measure Description']:
        raise ValueError('Unfamiliar ABS observation columns')
    if [catalogue[7][k] for k in 'ABCDEF'] != [
        'Data item label', 'Units', 'Variable name', 'Geographies', 'Years', 'LGA boundary'
    ]:
        raise ValueError('Unfamiliar ABS data item columns')
    result = {}
    for item in sorted(selected):
        (number, row), = [(n, r) for n, r in observations.items() if r.get('A') == item]
        (meta_number, meta), = [(n, r) for n, r in catalogue.items() if r.get('C') == item]
        label = row['B'] + ' : ' + row['C']
        if meta['A'] != label or 'STE' not in meta['D'].split(', '):
            raise ValueError(f'ABS catalogue disagreement for {item}')
        periods = {}
        for column, year in header.items():
            if column in {'A','B','C'}:
                continue
            numeric = Decimal(year)
            if not numeric.is_finite() or numeric != numeric.to_integral_value():
                raise ValueError(f'Unexpected workbook period {year}')
            period = str(int(numeric))
            if period in periods:
                raise ValueError(f'Duplicate workbook period {period}')
            value = row[column]
            periods[period] = dict(workbook_cell=f'ING_POP!{column}{number}', value=value,
                                   value_kind=cell_kind(value))
        result[item] = dict(label=label, unit=meta['B'], item_list_row=meta_number,
                            geography_list=meta['D'], item_list_years=meta['E'],
                            lga_boundary_label=meta['F'], region_type='STE', region_code='2',
                            observation_role='unlabelled', periods=periods)
    return result


def workbook_cells(series, mapping):
    selected = []
    for item, periods in mapping.items():
        metadata = {k:v for k,v in series[item].items() if k != 'periods'}
        for period, record in periods.items():
            if period not in metadata['item_list_years'].split(', '):
                raise ValueError(f'Period absent from ABS data item list for {item}')
            selected.append(dict(metadata, item=item, period=period, pc_record=record,
                                 **series[item]['periods'][period]))
    return selected


def structural_changes(before, after):
    def difference(left, right):
        return {'removed':sorted(left-right), 'added':sorted(right-left)}
    old, new = before[0].keys(), after[0].keys()
    result = {'columns': difference(old, new), 'column_order_changed':list(old) != list(new)}
    # Includes changes to qualifications, source, geography and substantive labels.
    for key in sorted((old | new) - set(GEO)):
        labels = difference({r[key] for r in before if key in r}, {r[key] for r in after if key in r})
        if any(labels.values()):
            result[key] = labels
    result['geography_columns'] = difference(set(GEO) & old, set(GEO) & new)
    return result


def employment_snapshot(rows):
    observations = {}
    for index, row in enumerate(rows, 1):
        if row['Table_Number'] != 'CtG8A.1' or cell_kind(row['Aust']) != 'numeric':
            continue
        if role(row, (k for k in row if k.startswith('Description'))) != 'actual':
            continue
        keys = [row[k] for k in ('Year','Age','Sex','Indigenous_Status','Remoteness','Description1','Unit')]
        if keys[3] == 'Unknown Indigenous status':
            keys[3] = 'Indigenous status not stated'
        key = tuple(keys)
        if key in observations:
            raise ValueError(f'Ambiguous historical employment observation {key}')
        observations[key] = {'record':index, 'value':row['Aust']}
    return observations


def historical_evidence(directory, current, sources, cases):
    history = {}
    for outcome, contract in sources.items():
        raw = checked_bytes(directory / contract['filename'], contract['sha256'])
        reader = csv.DictReader(io.StringIO(raw.decode(contract['decoding']), newline=''), strict=True)
        before = list(reader)
        if len(reader.fieldnames) != len(set(reader.fieldnames)) or any(None in r or None in r.values() for r in before):
            raise ValueError('Invalid historical CSV')
        source, _, after = current[outcome]
        entry = {'previous':contract, 'current':source, 'record_counts':[len(before),len(after)],
                 'structural_changes':structural_changes(before, after)}
        if outcome == '08':
            old, new = employment_snapshot(before), employment_snapshot(after)
            if not old or old.keys() != new.keys():
                raise ValueError('Historical employment slice keys changed')
            entry['national_actuals'] = [dict(key=k, previous=old[k], current=new[k],
                                              equal=Decimal(old[k]['value']) == Decimal(new[k]['value']))
                                         for k in sorted(old)]
        else:
            entries = []
            for case in cases[outcome]:
                previous, now = before[case['previous_record']-1], after[case['current_record']-1]
                geo = case['geography']
                def extract(row):
                    return dict(dimensions={k:v for k,v in row.items() if k not in GEO},
                                value=row[geo], value_kind=cell_kind(row[geo]))
                if 'period' in case and (previous['Year'], now['Year']) != (case['period'], case['period']):
                    raise ValueError(f"Historical PC period changed for {case['name']}")
                entries.append(dict(case, previous=extract(previous), current=extract(now)))
            entry['slices'] = entries
        history[outcome] = entry
    return history
