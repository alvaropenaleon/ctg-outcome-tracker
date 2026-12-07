#!/usr/bin/env python3
"""Reproducible HTTP/SQLite regression checks for the inherited Javalin CTG app.

Run from repository root after: mvn -B -DskipTests package
Legacy application and port must be stopped. Uses standard library only.
No official government endpoint is contacted. This tests historical Census-derived data.
"""
import html
import math
import socket
import sqlite3
import subprocess
import sys
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / 'database' / 'ctg.db'
JAR = ROOT / 'target' / 'studio-project-0.1-SNAPSHOT-jar-with-dependencies.jar'
BASE = 'http://127.0.0.1:7000'
ROUTES = ('/', '/resources.html', '/info.html', '/page3.html',
          '/page4.html', '/page5.html', '/page6.html')

def parse_coordinate(value):
    return float(str(value).strip().replace(",", "."))

class Tables(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self.table = None
        self.row = None
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == 'table':
            self.table = {'id': dict(attrs).get('id'), 'rows': []}
        elif tag == 'tr' and self.table is not None:
            self.row = []
        elif tag in ('td', 'th') and self.row is not None:
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ('td', 'th') and self.cell is not None:
            self.row.append(' '.join(''.join(self.cell).split()))
            self.cell = None
        elif tag == 'tr' and self.row is not None:
            if self.row:
                self.table['rows'].append(self.row)
            self.row = None
        elif tag == 'table' and self.table is not None:
            self.tables.append(self.table)
            self.table = None


def fetch(path, form=None):
    data = None if form is None else urlencode(form).encode('utf-8')
    request = Request(BASE + path, data=data,
                      headers={'Content-Type': 'application/x-www-form-urlencoded'} if data else {})
    with urlopen(request, timeout=15) as response:
        assert response.status == 200, (path, response.status)
        return response.read().decode('utf-8', errors='replace')


def tables_of(text):
    parser = Tables()
    parser.feed(text)
    return parser.tables


def data_rows(table):
    return table['rows'][1:]


def matching_row(tables, label):
    hits = [row for table in tables for row in data_rows(table)
            if row and row[0].strip() == label]
    assert len(hits) == 1, f'Expected one row for {label!r}, found {len(hits)}'
    return hits[0]


def as_int(text):
    return int(text.replace(',', '').strip())


def check_equal(actual, expected, label):
    assert actual == expected, f'{label}: expected {expected!r}, got {actual!r}'
    print(f'PASS {label}: {actual}')


def verify_database():
    con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    try:
        for name, expected in [('lga', 563), ('outcome', 3270),
                               ('level2view', 1090), ('lgaCompareView', 530)]:
            count = con.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
            check_equal(count, expected, f'{name} row count')
        adelaide = con.execute("""SELECT SUM(outcome8_i), SUM(outcome8_ni)
            FROM level2view WHERE lga = ?""", ('Adelaide',)).fetchone()
        check_equal(tuple(map(int, adelaide)), (54, 9168), 'SQLite Adelaide employment counts')
        sa_female = con.execute("""SELECT SUM(outcome8_i), SUM(outcome8_ni)
            FROM level2view WHERE state = ? AND sex = ?""", ('SA', 'Female')).fetchone()
        check_equal(tuple(map(int, sa_female)), (4339, 351907), 'SQLite SA female employment counts')
        source = con.execute("""SELECT lga, state,
            CAST(latitude AS REAL),
            CAST(longitude AS REAL),
            lgaPopulation, populationDensity, proportionIndigenous, gapScore8
            FROM lgaCompareView WHERE lga = ?""", ('Adelaide',)).fetchone()
        assert source, 'Adelaide absent from lgaCompareView'
        return source
    finally:
        con.close()


def verify_http(source):
    for path in ROUTES:
        result = fetch(path)
        assert '<html' in result.lower(), f'{path}: missing HTML'
        print(f'PASS GET {path}')
    cases = [
        ('Adelaide employment', '/page3.html',
         {'outcomeDrop': 'outcome8', 'populationDrop': 'All', 'displayAsRadio': 'Count'}),
        ('SA female employment', '/page4.html',
         {'outcomeDrop': 'outcome8', 'populationDrop': 'Female', 'displayAsRadio': 'Count'}),
        ('Employment gap', '/page5.html',
         {'outcomeDrop': 'outcome8', 'populationDrop': 'All',
          'displayAsRadio': 'Percent', 'populationRange': '50'}),
        ('Distance comparison', '/page6.html',
         {'lgaDrop': 'Adelaide', 'outcome8': 'gapScore8',
          'comparisonRadio': 'distance', 'distanceDrop': '100'}),
    ]
    pages = {}
    for label, path, form in cases:
        parsed = tables_of(fetch(path, form))
        assert parsed, f'{label}: no HTML tables'
        pages[label] = parsed
        print(f'PASS POST {path}: {len(parsed)} HTML table(s)')

    adelaide = matching_row(pages['Adelaide employment'], 'Adelaide')
    check_equal(tuple(map(as_int, adelaide[1:3])), (54, 9168), 'HTTP Adelaide employment counts')
    sa = matching_row(pages['SA female employment'], 'SA')
    check_equal(tuple(map(as_int, sa[1:3])), (4339, 351907), 'HTTP SA female employment counts')

    gap = next((t for t in pages['Employment gap'] if t['id'] == 'table_id'), None)
    assert gap and data_rows(gap), 'Employment gap: expected populated results table'
    assert len(data_rows(gap)) == 497, "Expected 497 legacy employment-gap rows"
    for row in data_rows(gap):
        assert len(row) >= 5, f'Incomplete gap row: {row}'
        for value in row[2:5]:
            assert value and '.' in value and len(value.split('.')[-1]) == 1, (row, value)
    print(f'PASS employment gap: {len(data_rows(gap))} rows, one-decimal display')

    selected = next((t for t in pages['Distance comparison'] if t['id'] == 'table_selectedLga'), None)
    comparison = next((t for t in pages['Distance comparison'] if t['id'] == 'table_id'), None)
    assert selected and comparison, 'Distance: source/comparison table missing'
    selected_rows = data_rows(selected)
    assert len(selected_rows) == 1 and selected_rows[0][0] == 'Adelaide, SA', selected_rows
    selected_row = selected_rows[0]
    check_equal(as_int(selected_row[1]), int(source[4]), 'Distance source population')
    assert selected_row[2] == f'{source[5]:.2f}', ('source density', selected_row[2], source[5])
    assert selected_row[3] == f'{source[6]:.2f}', ('source proportion', selected_row[3], source[6])
    assert selected_row[4] == f'{source[7]:.1f}', ('source gap score', selected_row[4], source[7])
    print('PASS distance source: two-decimal density/proportion, one-decimal Gap Score')
    rows = data_rows(comparison)
    assert rows, 'Distance: expected at least one comparison LGA within 100 km'
    # Verify every returned LGA falls inside the strict 100 km radius and exclude source.
    con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    try:
        expected_nearby = set()
        lat1, lon1 = (
            math.radians(parse_coordinate(source[2])),
            math.radians(parse_coordinate(source[3])),
        )
        for name, state, lat, lon in con.execute('SELECT lga, state, CAST(latitude AS REAL), CAST(longitude AS REAL) FROM lgaCompareView'):
            if name == 'Adelaide':
                continue
            lat2, lon2 = (
                math.radians(parse_coordinate(lat)),
                math.radians(parse_coordinate(lon)),
            )
            a = math.sin((lat2-lat1)/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
            km = 2*6371*math.asin(min(1, math.sqrt(a)))
            if km < 100:
                expected_nearby.add(f'{name}, {state}')
        actual = {row[0] for row in rows}
        check_equal(actual, expected_nearby, 'Distance LGA selection (<100 km)')
        assert len(actual) == 20, "Expected 20 legacy distance-comparison LGAs"
        for row in rows:
            assert len(row) >= 5
            assert len(row[2].split('.')[-1]) == 2, row
            assert len(row[3].split('.')[-1]) == 2, row
            assert len(row[4].split('.')[-1]) == 1, row
        print('PASS distance comparison rounding: 2dp / 2dp / 1dp')
    finally:
        con.close()


def main():
    if not DB.is_file() or not JAR.is_file():
        sys.exit('Missing legacy DB/JAR. Run from repository root: mvn -B -DskipTests package')
    source = verify_database()
    with socket.socket() as sock:
        if sock.connect_ex(('127.0.0.1', 7000)) == 0:
            sys.exit('Port 7000 is occupied. Stop Javalin/AirPlay Receiver before test.')
    process = subprocess.Popen(['java', '-jar', str(JAR)], cwd=ROOT,
                               stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    try:
        for _ in range(70):
            if process.poll() is not None:
                raise RuntimeError(f'Legacy server exited with code {process.returncode}')
            try:
                fetch('/')
                break
            except (URLError, TimeoutError):
                time.sleep(.2)
        else:
            raise RuntimeError('Legacy Javalin server did not start on port 7000')
        verify_http(source)
        print('\nPASS legacy HTTP/SQLite regression baseline')
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


if __name__ == '__main__':
    main()
