"""Run: python -m unittest discover -s tests -v"""
import os,sys,unittest
sys.path.insert(0,os.path.dirname(os.path.dirname(__file__)))
from model import build_model,validate_model,negative_probes,competency_tests,representation_study,SCENARIOS
from simulator import run_case,finite_state_transition_oracle

class TestRQ1(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.model=build_model()
    def test_model_valid(self):self.assertEqual(validate_model(self.model),[])
    def test_passport_count(self):self.assertEqual(len(self.model['passports']),6)
    def test_five_layers(self):self.assertEqual(len(self.model['layers']),5)
    def test_traceability(self):
        for r in self.model['requirements']:
            for layer in self.model['layers']:
                self.assertTrue(r['trace_'+layer])
    def test_bad_configuration_probes(self):
        probes=negative_probes(self.model)
        self.assertGreaterEqual(len(probes),10)
        self.assertTrue(all(p['detected'] for p in probes),probes)
    def test_competency_no_fake_nutrition(self):
        c=competency_tests(self.model)
        self.assertEqual(len(c),12)
        self.assertFalse(next(x for x in c if x['id']=='CQ12')['synthetic_model_answerable'])
    def test_b0_b3_monotonic_feature_scope(self):
        rows=representation_study()
        scores=[]
        for name in ('B0','B1','B2','B3'):
            scores.append(sum(r['status']=='SUPPORTED_BY_SPECIFICATION'
                              for r in rows if r['model']==name))
        self.assertEqual(scores,sorted(scores))
    def test_finite_state_oracle(self):
        cases=finite_state_transition_oracle()
        self.assertEqual(len(cases),320)
        self.assertTrue(all(r['passed'] for r in cases))
    def test_mass_and_cash_all_scenarios(self):
        for s in SCENARIOS:
            z=run_case(s,seed=77,store_events=True)
            self.assertLessEqual(z['summary']['max_abs_mass_error_kg'],1e-7,s.name)
            self.assertAlmostEqual(z['summary']['cash_balance_error_idr'],0,places=6)
            self.assertTrue(all(v>=-1e-7 for states in z['stock_final'].values() for v in states.values()))
    def test_license_prevents_consumption_of_fp02(self):
        s=next(s for s in SCENARIOS if s.name=='no_license')
        z=run_case(s)
        fp=next(r for r in z['products'] if r['passport']=='FP02')
        self.assertEqual(fp['served_kg'],0)
    def test_knowledge_prevents_fp05(self):
        s=next(s for s in SCENARIOS if s.name=='missing_knowledge')
        z=run_case(s)
        self.assertEqual(next(r for r in z['products'] if r['passport']=='FP05')['served_kg'],0)
    def test_delayed_supply_does_not_serve_earlier(self):
        normal=run_case(next(s for s in SCENARIOS if s.name=='normal'),seed=42)
        delayed=run_case(next(s for s in SCENARIOS if s.name=='supplier_delay'),seed=42)
        self.assertGreaterEqual(delayed['summary']['first_service_hour'],normal['summary']['first_service_hour'])
    def test_repeatability(self):
        s=SCENARIOS[0]
        a=run_case(s,seed=123,store_events=False)
        b=run_case(s,seed=123,store_events=False)
        self.assertEqual(a['summary'],b['summary'])
        self.assertEqual(a['trajectory'],b['trajectory'])

if __name__=='__main__':unittest.main()
