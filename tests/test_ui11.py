from html.parser import HTMLParser
from pathlib import Path
import re,unittest
ROOT=Path(__file__).resolve().parents[1]
class Parser(HTMLParser):
 def __init__(self):super().__init__();self.ids=[];self.views=[]
 def handle_starttag(self,t,attrs):
  d=dict(attrs)
  if 'id' in d:self.ids.append(d['id'])
  if 'data-view' in d:self.views.append(d['data-view'])
class UI11(unittest.TestCase):
 def test_different_composition(self):
  p=Parser();p.feed((ROOT/'web/index.html').read_text(encoding="utf-8"))
  self.assertIn('commandDock',p.ids)
  self.assertIn('ambientCanvas',p.ids)
  self.assertIn('nodeClock',p.ids)
  self.assertTrue({'cpuRing','ramRing','diskRing'}<=set(p.ids))
  self.assertEqual(len(p.ids),len(set(p.ids)))
  self.assertEqual(set(p.views),{'overview','infra','storage','budget','agents','media','iot','knowledge'})
  self.assertIn('data-color="graphite"',(ROOT/'web/index.html').read_text(encoding="utf-8"))
  self.assertIn('data-color="cobalt"',(ROOT/'web/index.html').read_text(encoding="utf-8"))
  self.assertNotIn('data-color="berry"',(ROOT/'web/index.html').read_text(encoding="utf-8"))
  self.assertNotIn('data-color="amber"',(ROOT/'web/index.html').read_text(encoding="utf-8"))
 def test_ids_referenced(self):
  p=Parser();p.feed((ROOT/'web/index.html').read_text(encoding="utf-8"));js=(ROOT/'web/app.js').read_text(encoding="utf-8")
  calls=set(re.findall(r"(?<![.\w])(?:\$|set)\('([A-Za-z0-9_-]+)'",js))
  self.assertTrue(calls<=set(p.ids),calls-set(p.ids))
if __name__=='__main__':unittest.main()
