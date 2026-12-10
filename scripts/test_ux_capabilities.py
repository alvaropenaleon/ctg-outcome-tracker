import json
import unittest
from build_ux_capabilities import profile, numeric

HEADERS = ['Table_Number','Measure','Unit','Year','Data_Source','Sex','Description7','Uncertainty','Aust','Vic','NSW','Total']


def row(year='2021', kind='Actual', sex='All', uncertainty='', aust='0', vic='12', nsw='np', total='8'):
    return dict(zip(HEADERS, ['CtG8A.1','Synthetic measure','%',year,'Synthetic',sex,kind,uncertainty,aust,vic,nsw,total]))


class CapabilityTests(unittest.TestCase):
    def test_numeric(self):
        for v in ('0','-1.2','4.5'):
            self.assertTrue(numeric(v))
        for v in ('','np','..','na','NaN','Infinity','Low'):
            self.assertFalse(numeric(v))

    def test_markers_and_types(self):
        p = profile([row(), row(kind='Trajectory', vic='..', nsw='na'), row(kind='Confidence in assessment of progress', aust='Low', vic='', nsw='High')], HEADERS)
        self.assertEqual(p['actual_national_rows'], 1)
        self.assertEqual(json.loads(p['actual_numeric_regions']), ['Vic'])
        self.assertEqual(p['actual_same_row_region_comparison_rows'], 0)
        self.assertEqual(json.loads(p['source_marker_counts']), {'np':1,'..':1,'na':1,'':1})
        self.assertEqual(p['numeric_zero_count'], 2)

    def test_same_slice_only(self):
        p = profile([row(year='2016', nsw='10'), row(year='2021', nsw='11'), row(year='2022', sex='Female'), row(year='2031', kind='Trajectory')], HEADERS)
        self.assertEqual(p['actual_same_row_region_comparison_rows'], 2)
        self.assertEqual(p['actual_repeated_period_slice_count'], 3)

    def test_total_not_national(self):
        p = profile([row(aust='..', vic='np', nsw='na', total='99')], HEADERS)
        self.assertEqual(p['actual_national_rows'], 0)
        self.assertEqual(p['actual_national_only_rows'], 0)

    def test_uncertainty_and_unknown(self):
        p = profile([row(uncertainty='95%CI'), row(kind='Unknown'), row(vic='..', nsw='np')], HEADERS)
        self.assertEqual(p['actual_national_rows'], 1)
        self.assertEqual(p['actual_national_only_rows'], 1)
        self.assertEqual(p['unlabelled_or_ambiguous_rows'], 1)
        self.assertEqual(json.loads(p['uncertainty_labels']), ['95%CI'])

    def test_unlabelled_candidates_not_actuals(self):
        p = profile([row(year='2016', kind='', nsw='10'),
                     row(year='2021', kind='', nsw='11'),
                     row(kind='Trajectory', nsw='10'),
                     row(kind='', uncertainty='95%CI', nsw='10')], HEADERS)
        self.assertEqual(p['actual_national_rows'], 0)
        self.assertEqual(p['unlabelled_rows'], 3)
        self.assertEqual(p['unlabelled_same_row_region_comparison_rows'], 2)
        self.assertEqual(p['unlabelled_repeated_period_slice_count'], 3)

    def test_extra_geographies_not_dimensions_or_regions(self):
        headers = HEADERS + ['Total_5juris', 'Total_6juris', 'Aus Gov']
        records = [dict(row(year=y, aust='..', vic='np', nsw='na'),
                        **{'Total_5juris': '12', 'Total_6juris': '13', 'Aus Gov': '14'})
                   for y in ('2016', '2021')]
        p = profile(records, headers)
        self.assertEqual(p['actual_repeated_period_slice_count'], 0)
        self.assertEqual(p['actual_same_row_region_comparison_rows'], 0)
        self.assertEqual(json.loads(p['unclassified_headers']), ['Sex'])
        self.assertEqual(json.loads(p['geography_cell_counts'])['Aus Gov']['numeric'], 2)

    def test_conflicting_labels(self):
        headers = HEADERS + ['Description8']
        p = profile([dict(row(nsw='10'), Description8='Trajectory')], headers)
        self.assertEqual(p['conflicting_kind_rows'], 1)
        self.assertEqual(p['actual_national_rows'], 0)
        self.assertEqual(p['unlabelled_same_row_region_comparison_rows'], 0)

if __name__ == '__main__':
    unittest.main()
