"""Synthetic acceptance, corruption and publication controls; stdlib only."""
import copy,json,hashlib,tempfile,unittest,sys
from decimal import Decimal as D
from pathlib import Path
from unittest.mock import patch
from pe_lbo.core import calculate_general_lbo
from pe_lbo.verification import verify_general_lbo
from pe_lbo import runner
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text(encoding='utf-8'))
class PublicAcceptance(unittest.TestCase):
 def base(self):return read(ROOT/'examples/three_year.json')
 def test_independent_examples(self):
  ref=read(ROOT/'tests/expected_results.json');freeze=read(ROOT/'tests/expectation_freeze.json')
  self.assertEqual(hashlib.sha256((ROOT/'tests/expected_results.json').read_bytes()).hexdigest(),freeze['sha256'])
  for name,e in ref.items():
   with self.subTest(name=name):
    x=read(ROOT/'examples'/f'{name}.json');m=calculate_general_lbo(x);v=verify_general_lbo(x,m)
    self.assertEqual(v['status'],'PASS');self.assertEqual(D(m['sources_uses']['uses']),D(e['sources_uses']));self.assertEqual(D(m['sources_uses']['sponsor_equity']),D(e['sponsor_equity']))
    self.assertEqual([D(r['ending_debt']) for r in m['annual']],[D(t) for t in e['annual_debt']]);self.assertEqual([D(r['ending_cash']) for r in m['annual']],[D(t) for t in e['ending_cash']])
    for field in ['sponsor_proceeds','moic','irr']:self.assertLessEqual(abs(D(m['returns'][field])-D(e[field])),D('1e-15'))
    self.assertEqual([f['period'] for f in m['cash_flows']],[0,x['holding_periods']]);self.assertTrue(all(f['date'] is None for f in m['cash_flows']))
    self.assertFalse(m['investment_approval']);self.assertFalse(m['fully_supported_underwriting'])
 def test_negative_states(self):
  changes={
   'funding_gap':lambda x:x['annual'][0].update(ebitda='0'),
   'missing_finance':lambda x:x.update(tranches=None),
   'missing_ownership':lambda x:x['transaction'].update(sponsor_exit_ownership=None),
   'missing_exit':lambda x:x['exit'].update(multiple=None),
   'unresolved_timing':lambda x:x['terminal_settlement'].update(timing_status='UNRESOLVED'),
   'before_exit':lambda x:x['terminal_settlement'].update(convention='MATURITY_BEFORE_EXIT'),
   'earlier_maturity':lambda x:x['tranches'][0].update(maturity_period=2),
   'ineligible':lambda x:x['terminal_settlement'].update(eligible_tranche_ids=[]),
   'insufficient_sale':lambda x:x['exit'].update(multiple='0.5'),
   'negative_pool':lambda x:x['exit'].update(costs='200'),
   'covenant_breach':lambda x:x.update(covenant_policy='REQUIRED',covenants=[{'metric':'GROSS_LEVERAGE','operator':'MAX','limits':['0.1']*3,'definition':'Fictional screening condition only'}])}
  for name,change in changes.items():
   with self.subTest(name=name):
    x=self.base();change(x);m=calculate_general_lbo(x);v=verify_general_lbo(x,m)
    self.assertEqual(v['status'],'BLOCKED');self.assertEqual(v['calculation_status'],'PASS');self.assertFalse(m['publication_eligible'])
    self.assertTrue(all(m['returns'][k] is None for k in ['sponsor_proceeds','moic','irr']))
    self.assertEqual(m['operating_status'],'CALCULATED')
 def test_before_exit_can_pass(self):
  x=self.base();x['terminal_settlement']['convention']='MATURITY_BEFORE_EXIT'
  for r in x['annual']:r['ebitda']='30'
  m=calculate_general_lbo(x);self.assertEqual(verify_general_lbo(x,m)['status'],'PASS');self.assertEqual(D(m['terminal_settlement']['debt_paid_at_closing']),0)
 def test_multiple_tranches(self):
  x=self.base();x['tranches'][0].update(initial_balance='32',limit='32');t=copy.deepcopy(x['tranches'][0]);t.update(id='junior',initial_balance='16',limit='16',priority=2);x['tranches'].append(t);x['terminal_settlement']['eligible_tranche_ids'].append('junior')
  m=calculate_general_lbo(x);self.assertEqual(verify_general_lbo(x,m)['status'],'PASS')
  self.assertEqual(sum(D(t['paid_at_closing']) for t in m['terminal_settlement']['tranches']),D(m['annual'][-1]['ending_debt']))
 def test_corruption(self):
  x=self.base();good=calculate_general_lbo(x)
  for section,field,value in [('returns','moic','99'),('terminal_settlement','debt_paid_at_closing','999'),('terminal_settlement','status','BLOCKED'),('sources_uses','uses','1')]:
   m=copy.deepcopy(good);m[section][field]=value;self.assertEqual(verify_general_lbo(x,m)['status'],'FAIL')
 def test_invalid_input(self):
  for bad in ['NaN','Infinity','-1']:
   x=self.base();x['transaction']['entry_ev']=bad
   with self.assertRaises(ValueError):calculate_general_lbo(x)
  x=self.base();x['terminal_settlement']['eligible_tranche_ids']=['not_present']
  with self.assertRaises(ValueError):calculate_general_lbo(x)
 def test_controlled_publication_and_stale_removal(self):
  parent=ROOT/'output/generalized-lbo';parent.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(prefix='public-test-',dir=parent) as raw:
   work=Path(raw).resolve();self.assertTrue(work.is_relative_to(parent.resolve()))
   ip=work/'input.json';dest=work/'run';ip.write_text(json.dumps(self.base()),encoding='utf-8')
   self.assertEqual(runner.main(['--inputs',str(ip),'--output-dir',str(dest)]),0);self.assertTrue((dest/'validated_model.json').exists())
   x=self.base();x['annual'][0]['ebitda']='0';ip.write_text(json.dumps(x),encoding='utf-8')
   self.assertEqual(runner.main(['--inputs',str(ip),'--output-dir',str(dest)]),2);r=read(dest/'validation_report.json')
   self.assertFalse((dest/'validated_model.json').exists());self.assertTrue(r['stale_validated_publication_removed']);self.assertTrue(r['historical_backups'])
   self.assertEqual(read(dest/'calculated_model.json')['status'],'DIAGNOSTIC_UNVALIDATED')
   ip.write_text(json.dumps(self.base()),encoding='utf-8');self.assertEqual(runner.main(['--inputs',str(ip),'--output-dir',str(dest)]),0)
   x=self.base();x['transaction']['entry_ev']='NaN';ip.write_text(json.dumps(x),encoding='utf-8')
   self.assertEqual(runner.main(['--inputs',str(ip),'--output-dir',str(dest)]),1);self.assertFalse((dest/'validated_model.json').exists())
 def test_runner_rejects_inconsistent_components(self):
  parent=ROOT/'output/generalized-lbo';parent.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(prefix='public-gate-',dir=parent) as raw:
   work=Path(raw).resolve();self.assertTrue(work.is_relative_to(parent.resolve()));ip=work/'input.json';x=self.base();ip.write_text(json.dumps(x),encoding='utf-8')
   m=calculate_general_lbo(x);m['terminal_settlement']['status']='BLOCKED'
   forged={'status':'PASS','calculation_status':'PASS','funding_status':'FUNDED','publication_eligible':True,'checks':[{'check':'forged','status':'PASS'}]}
   with patch('pe_lbo.core.calculate_general_lbo',return_value=m),patch('pe_lbo.verification.verify_general_lbo',return_value=forged):r=runner.run_general_lbo(ip,work/'run')
   self.assertEqual(r['status'],'FAIL');self.assertFalse((work/'run/validated_model.json').exists())
 def test_reject_external_paths(self):
  with self.assertRaises(ValueError):runner.run_general_lbo(ROOT/'examples/three_year.json',ROOT/'outside-output')
if __name__=='__main__':unittest.main()
