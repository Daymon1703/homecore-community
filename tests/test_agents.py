import os,unittest,tempfile,json,io
from pathlib import Path
from host import get_metrics
from agents import local_advice, DataError
from core import Store
class AgentsTests(unittest.TestCase):
 def test_metrics_actual(self):
  with tempfile.TemporaryDirectory() as d:
   r=get_metrics(Path(d))
   self.assertGreater(r['disk_total_gb'],0)
   self.assertIn('cpu_pct',r)
   for k in ('cpu_pct','ram_pct'):
    self.assertTrue(r[k] is None or 0<=r[k]<=100)
 def test_local_does_not_invent(self):
  advice=local_advice('infra',{'metrics':{'cpu_pct':None,'ram_pct':95,'disk_free_gb':5},'storage':{},'subscriptions':{}})
  self.assertIn('недоступ',advice.lower())
  self.assertIn('95',advice)
 def test_unknown_role(self):
  with self.assertRaises(DataError):local_advice('unknown',{})
if __name__=='__main__':unittest.main()
