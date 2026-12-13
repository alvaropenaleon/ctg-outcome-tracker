"""Offline capability fixtures. All example observations, workbooks and approvals are synthetic."""
import copy
import hashlib
import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from analytical_capabilities import COMPARISON_AXES, decision, effective_rule, fingerprint, structural_slices, validate_pc_operation, workbook_evidence
from analytical_sources import checked_bytes, employment_snapshot, structural_changes, workbook_cells, workbook_series
from audit_semantic_feasibility import cell_kind
from profile_abs_target_08 import write_review
from review_publisher_evidence import BLOCKED, june_denominator, source_finding


def observed(**values):
    row = dict(Table_Number='TEST', Measure='Test measure', Unit='persons', Year='alpha',
               Age='adult', Sex='all', Description1='Actual', Uncertainty='', NSW='0', Vic='4',
               Aust='7', Total_5juris='9')
    return {**row, **values}


def workbook(sheet, records, shared=False):
    content = io.BytesIO()
    with ZipFile(content, 'w') as book:
        index = ET.Element('workbook')
        sheets = ET.SubElement(index, 'sheets')
        ET.SubElement(sheets, 'sheet', name=sheet, attrib={
            '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id':'test'})
        book.writestr('xl/workbook.xml', ET.tostring(index))
        book.writestr('xl/_rels/workbook.xml.rels','<Relationships><Relationship Id="test" '
                      'Target="worksheets/sample.xml"/></Relationships>')
        root = ET.Element('worksheet')
        data = ET.SubElement(root, 'sheetData')
        strings = ET.Element('sst')
        for number, fields in records:
            row = ET.SubElement(data,'row',r=str(number))
            for col, value in fields.items():
                cell = ET.SubElement(row,'c',r=f'{col}{number}')
                if shared:
                    cell.set('t','s')
                    ET.SubElement(cell,'v').text = str(len(strings))
                    ET.SubElement(ET.SubElement(strings,'si'),'t').text = value
                else:
                    cell.set('t','inlineStr')
                    ET.SubElement(ET.SubElement(cell,'is'),'t').text = value
        book.writestr('xl/worksheets/sample.xml',ET.tostring(root))
        book.writestr('xl/sharedStrings.xml',ET.tostring(strings))
    return content.getvalue()


class CoverageTests(unittest.TestCase):
    def test_joint_breakdowns_and_qualified_periods(self):
        source = [observed(), observed(Year='beta'), observed(Sex='women',NSW='np'),
                  observed(Age='child', Vic=''), observed(Description1=''),
                  observed(Description1='Trajectory'), observed(Uncertainty='mock interval')]
        entries = next(iter(structural_slices(source,list(source[0])).values()))
        self.assertEqual(len(entries),6)
        actual = next(e for e in entries.values() if e['trend_period_candidates'])
        self.assertEqual(actual['trend_period_candidates'],dict(NSW=['alpha','beta'],
                                                               Vic=['alpha','beta'],Aust=['alpha','beta']))
        p = actual['periods'][0]
        self.assertEqual(p['jurisdiction_comparison_candidates'],['NSW','Vic'])
        self.assertEqual(p['values']['NSW'],'0')
        self.assertNotIn('Total_5juris',p['numeric_regions'])
        for e in entries.values():
            if e is not actual:
                self.assertEqual(e['periods'][0]['jurisdiction_comparison_candidates'],[])
        self.assertFalse(any(e['joint_dimensions_and_qualifications']['Age']=='child' and
                             e['joint_dimensions_and_qualifications']['Sex']=='women' for e in entries.values()))

    def test_duplicate_period_and_suppression(self):
        source = [observed(), observed(), observed(Year='beta',Vic='withheld*')]
        entry, = next(iter(structural_slices(source,list(source[0])).values())).values()
        self.assertEqual(entry['trend_period_candidates'],{})
        self.assertEqual(entry['periods'][0]['jurisdiction_comparison_candidates'],[])
        self.assertEqual(entry['periods'][2]['values']['Vic'],'withheld*')
        self.assertEqual(cell_kind('withheld*'),'other_text')
        self.assertNotIn('Vic',entry['periods'][2]['numeric_regions'])
        self.assertEqual(len(entry['periods']),3)


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.rule = dict(availability='observed', compatibility='contextual_only', relationship='pc_abs', operations=['standalone'],
                         ui={'standalone':'point'}, rights={'display':'permitted','export':'restricted'},
                         review=dict(status='maintainer_approved',reviewer='test reviewer',
                                     statistical_signoff='test approval A',rights_signoff='test approval B'),
                         methodology={'release_note':'synthetic method'}, evidence_sha256='')
        self.deps = dict(release='mock-1', sha256='1'*64, mapping_version='example-v1',
                         slices=[{'item':'example','geography':'test area','vintage':'mock 1',
                                  'dimensions':{'sex':'all'},'value':'30'}])

    def bind(self):
        material = {k:v for k,v in self.rule.items() if k!='evidence_sha256'}
        self.rule['evidence_sha256'] = fingerprint([material,self.deps])

    def test_context_can_display_without_comparison_or_export(self):
        self.bind()
        result = decision(self.rule,self.deps)
        self.assertEqual(result['public_ui'],{'standalone':'point'})
        self.assertFalse(result['export'])
        for operation in ['cross_source_compare','difference','trend','within_pc_compare']:
            bad = dict(self.rule,operations=[operation],ui={})
            with self.subTest(operation=operation),self.assertRaises(ValueError):
                decision(bad,self.deps)

    def test_rights_and_review_independent(self):
        self.rule['rights'] = dict(display='restricted',export='permitted')
        self.bind()
        result = decision(self.rule,self.deps)
        self.assertEqual(result['public_ui'],{})
        self.assertTrue(result['export'])
        for kind in ['rights_signoff','status']:
            rule = copy.deepcopy(self.rule)
            rule['review'][kind] = 'pending' if kind=='rights_signoff' else 'engineering_review'
            result = decision(rule,self.deps)
            self.assertFalse(result['export'])
            self.assertFalse(result['public_display'])

    def test_material_changes_revoke_old_review(self):
        self.bind()
        for key,value in [('release','mock-2'), ('sha256','2'*64), ('mapping_version','v2'),
                          ('slices',[dict(self.deps['slices'][0],value='31')]),
                          ('slices',[dict(self.deps['slices'][0],vintage='unknown')]),
                          ('slices',[dict(self.deps['slices'][0],dimensions={'gender':'all'})])]:
            with self.subTest(key=key,value=value):
                result=decision(self.rule,dict(self.deps,**{key:value}))
                self.assertEqual((result['status'],result['operations'],result['public_ui']),
                                 ('revalidation_required',[],{}))
        for key,value in [('methodology',{'release_note':'different reference population'}),
                          ('rights',dict(display='permitted',export='permitted')),
                          ('review',dict(self.rule['review'],reviewer='another reviewer'))]:
            self.assertEqual(decision(dict(self.rule,**{key:value}),self.deps)['status'],'revalidation_required')

    def test_reviewed_suppression_has_a_table_state(self):
        self.deps['slices'] = [{'value':'W', 'source':'synthetic source', 'record':2, 'region':'A'}]
        self.rule.update(availability='reviewed_suppressed', operations=['inspect_marker'],
                         methodology={'marker_key':'W means suppressed in this synthetic release'},
                         ui={'inspect_marker':'suppression_explanation'})
        self.bind()
        result = decision(self.rule,self.deps)
        self.assertEqual(result['availability'],'reviewed_suppressed')
        self.assertEqual(result['public_ui'],{'inspect_marker':'suppression_explanation'})
        with self.assertRaises(ValueError):
            decision(dict(self.rule,operations=['standalone'],ui={}),self.deps)

    def test_invalid_geographic_and_historical_selections(self):
        a = dict(source='test.csv',record=1,geography='Vic',period='a',role='actual',
                 value_kind='numeric',dimensions={'Year':'a','Sex':'all'})
        validate_pc_operation('within_pc_compare',[a,dict(a,geography='NSW')])
        b = dict(a,record=2,period='b',dimensions={'Year':'b','Sex':'all'})
        validate_pc_operation('trend',[a,b])
        for op, other in [('trend',dict(b,dimensions={'Year':'b','Sex':'women'})),
                          ('within_pc_compare',dict(a,geography='Total_5juris')),
                          ('within_pc_compare',dict(a,geography='NSW',record=2)),
                          ('trend',dict(b,role='unlabelled'))]:
            with self.subTest(op=op,other=other),self.assertRaises(ValueError):
                validate_pc_operation(op,[a,other])

    def test_positive_classifications_require_dimension_evidence(self):
        self.rule.update(compatibility='reviewed_compatible_comparison',operations=['cross_source_compare'],
                         ui={'cross_source_compare':'paired_table'})
        with self.assertRaises(ValueError):
            decision(self.rule,self.deps)
        axes = {k:{'status':'agrees','evidence':'synthetic specification 1'} for k in COMPARISON_AXES}
        self.rule['methodology']['comparison_axes']=axes
        axes['method']['status']='qualified'
        self.bind()
        self.assertTrue(decision(self.rule,self.deps)['public_ui'])
        self.rule['compatibility']='reviewed_exact_equivalent'
        with self.assertRaises(ValueError):
            decision(self.rule,self.deps)
        axes['method']['status']='agrees'
        axes['rights']={'status':'unverified','evidence':'third-party attribution review outstanding'}
        self.rule['rights']={'display':'unverified','export':'unverified'}
        self.bind()
        self.assertFalse(decision(self.rule,self.deps)['public_ui'])
        self.assertEqual(decision(self.rule,self.deps)['compatibility'],'reviewed_exact_equivalent')

    def test_incompatible_break_rejects_trend_and_unknown_actions(self):
        self.rule.update(compatibility='incompatible',relationship='within_pc_across_releases',ui={})
        for op in ['trend','derive_official_assessment','replace_pc_observation']:
            with self.subTest(op=op), self.assertRaises(ValueError):
                decision(dict(self.rule,operations=[op]),self.deps)

    def test_previous_evidence_and_future_schema(self):
        old = [observed()]
        future = [observed(Vic='6', ReferencePopulation='new population')]
        future[0]['AgeBand'] = future[0].pop('Age')
        diff = structural_changes(old,future)
        self.assertEqual(diff['columns'],dict(added=['AgeBand','ReferencePopulation'],removed=['Age']))
        self.bind()
        with TemporaryDirectory() as directory:
            original = Path(directory)/'review.json'
            report=decision(self.rule,self.deps)
            first=write_review(original,report)
            self.assertEqual(write_review(original,report),first)
            with self.assertRaises(FileExistsError):
                write_review(original,decision(self.rule,dict(self.deps,slices=future)))
            self.assertEqual(hashlib.sha256(original.read_bytes()).hexdigest(),first)
            with self.assertRaises(ValueError):
                checked_bytes(original,'2'*64)

    def test_registry_has_no_public_approvals(self):
        path=Path(__file__).resolve().parents[1]/'docs/data/analytical-capability-rules-v1.json'
        registry=json.loads(path.read_bytes())
        ids=set()
        for record in registry['rules']:
            rule=effective_rule(registry,record)
            self.assertNotIn(rule['id'],ids)
            ids.add(rule['id'])
            self.assertRegex(rule['evidence_sha256'],r'^[0-9a-f]{64}$')
            self.assertEqual(rule['review']['status'],'engineering_review')
            self.assertEqual(rule['rights'],dict(display='unverified',export='unverified'))
        self.assertEqual(len(registry['definitions']),23)


class SourceTests(unittest.TestCase):
    def test_workbook_joins_code_and_period_not_row_numbers(self):
        header=dict(A='Measure code',B='Parent Description',C='Measure Description',D='2021.0',F='2016.0')
        row=dict(A='TEST',B='Test parent',C='test label',D='np',F='0.00')
        book=workbook('ING_POP',[(3,header),(37,row)])
        labels=dict(zip('ABCDEF',['Data item label','Units','Variable name','Geographies','Years','LGA boundary']))
        meta=dict(zip('ABCDEF',['Test parent : test label','persons','TEST','STE','2016, 2021','mock']))
        def catalogue(records):
            return workbook('Aboriginal&TorresStraitIslander',[(7,labels),*records],shared=True)
        selection={'TEST':{'2016':2,'2021':7}}
        series=workbook_series(book,catalogue([(20,meta)]),selection)
        a,b=workbook_cells(series,selection)
        self.assertEqual((a['workbook_cell'],a['value'],b['value']),('ING_POP!F37','0.00','np'))
        for records in [[],[(20,meta),(21,meta)],[(20,dict(meta,A='different definition'))]]:
            with self.subTest(records=records),self.assertRaises(ValueError):
                workbook_series(book,catalogue(records),selection)

    def test_workbook_comparison_rejects_reused_or_qualified_pc_cells(self):
        pc = observed(Table_Number='CtG5A.1', Unit='no.', Year='2021')
        data = {'05':({'filename':'test.csv'}, list(pc), [pc])}
        item = dict(unit='persons', item_list_years='2021', item_list_row=4, periods={
            '2021':dict(value='4',workbook_cell='TEST!D2')})
        series = {'TEST_A':item, 'TEST_B':item}
        rule = dict(outcome='05', workbook_items={'TEST_A':{'2021':1},'TEST_B':{'2021':1}})
        with self.assertRaisesRegex(ValueError,'Duplicate Victoria'):
            workbook_evidence(rule, data, series)
        pc['Uncertainty'] = 'mock interval'
        with self.assertRaisesRegex(ValueError,'locator disagreement'):
            workbook_evidence(rule, data, series)

    def test_duplicate_historical_cell_is_rejected(self):
        row=observed(Table_Number='CtG8A.1', Indigenous_Status='mock', Remoteness='all')
        with self.assertRaisesRegex(ValueError,'Ambiguous'):
            employment_snapshot([row,row])


class PublisherReviewTests(unittest.TestCase):
    def setUp(self):
        self.exception = dict(match={'item':'TEST_COUNT','period':'old','region_code':'X'},
                              expected_cells=1, classification=BLOCKED, missing='Input revision',
                              consulted=['fixture'], action='Obtain the two input revisions')
        self.spec = dict(default_classification='reviewed_compatible_comparison',
                         exceptions=[self.exception])
        self.slices = [dict(slice={'item':'TEST_COUNT','period':period,'region_code':'X'})
                       for period in ('old','new')]

    def test_one_discrepant_slice_does_not_contaminate_the_series(self):
        result = source_finding(self.spec, self.slices)
        self.assertEqual([r['classification'] for r in result], [BLOCKED,'reviewed_compatible_comparison'])
        self.assertNotIn('public_display',result[1])

    def test_employment_review_covers_the_two_geographies_independently(self):
        path = Path(__file__).resolve().parents[1] / 'docs/data/analytical-capability-rules-v1.json'
        registry = json.loads(path.read_bytes())
        spec, = [r['publisher_review'] for r in registry['rules'] if r['id'] == 'employment-pairs']
        keys = [dict(item=item, period=year, region_code=region) for item in
                ('ING_LFSP1', 'ING_LFSP2', 'ING_LFSP3') for region in ('AUS', '2')
                for year in ('2016', '2021')]
        findings = source_finding(spec, [dict(slice=k) for k in keys])
        unresolved = [keys[f['evidence_index']] for f in findings if f['classification'] == BLOCKED]
        self.assertEqual(unresolved, [dict(item='ING_LFSP1', period='2016', region_code='2')])
        self.assertEqual(sum(f['classification']=='reviewed_compatible_comparison' for f in findings),11)
        self.assertEqual(registry['publisher_review']['reviewer']['statistical_signoff'],'pending')

    def test_missing_or_overlapping_exception_requires_review(self):
        with self.assertRaisesRegex(ValueError,'coverage'):
            source_finding(self.spec,self.slices[1:])
        with self.assertRaisesRegex(ValueError,'Overlapping'):
            source_finding(dict(self.spec,exceptions=[self.exception,self.exception]),self.slices)

    def test_blocker_requires_an_action_and_official_evidence(self):
        for key in ('action','consulted','missing'):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError,'resolution action'):
                source_finding(dict(self.spec,exceptions=[dict(self.exception,**{key:None})]),self.slices)

    def test_december_interpolation_keeps_fraction_and_age_scope(self):
        rows = {3:{'A':'Australia'},6:{'B':'At 30 June'},7:{'N':'2023','O':'2024'},144:{'A':'Persons'}}
        rows.update({155+i:{'A':str(10+i),'N':'1','O':'1'} for i in range(8)})
        rows[155]['O']='2'
        self.assertEqual(june_denominator(rows),dict(june_totals=['8','9'],december_midpoint='8.5'))
        rows[162]['A']='18'
        with self.assertRaisesRegex(ValueError,'ages'):
            june_denominator(rows)


if __name__=='__main__':
    unittest.main()
