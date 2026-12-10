import unittest
from audit_semantic_feasibility import profile, cell_kind
class AuditTests(unittest.TestCase):
    def test_cells(self):
        self.assertEqual(cell_kind('0'),'numeric'); self.assertEqual(cell_kind('np'),'marker:np'); self.assertEqual(cell_kind(''),'blank'); self.assertEqual(cell_kind('High'),'other_text')
    def test_profiles(self):
        h=['Table_Number','Measure','Unit','Year','Data_Source','Description7','Aust','Vic','NSW','Total_5juris','Uncertainty']
        base=dict(zip(h,['CtG8A.1','Employment','%','2021','fixture','','50','51','52','53','']))
        rows=[base,dict(base,Year='2016'),dict(base,Description7='Actual'),dict(base,Description7='Trajectory'),dict(base,Uncertainty='95%CI')]
        p=profile(rows,h)
        self.assertEqual(p['roles'],{'unlabelled':3,'actual':1,'trajectory':1}); self.assertEqual(p['regional_candidates']['unlabelled'],2); self.assertEqual(p['repeated_period_candidates']['unlabelled'],3); self.assertEqual(p['wide_cells'],20); self.assertEqual(p['aggregate_numeric_cells'],{'Total_5juris':5})
    def test_duplicate(self):
        h=['Table_Number','Measure','Unit','Year','Data_Source','Aust']; r=dict(zip(h,['T','M','%','2020','fixture','0'])); self.assertEqual(profile([r,r],h)['duplicate_source_metadata_cell_keys'],1)
if __name__=='__main__': unittest.main()
