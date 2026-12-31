import inspect, json, unittest, tempfile
from pathlib import Path
from unittest.mock import patch
import test_http
import server, agents
ROOT = Path(__file__).resolve().parents[1]
class CommunityTests(unittest.TestCase):
 def test_identity_no_provider(self):
  with tempfile.TemporaryDirectory() as d:
   s=server.create_server(Path(d),0,False)
   try:
    info=s.state.status()
    self.assertEqual(info['version'],'1.0.0-community')
    self.assertNotIn('ai_remaining',info)
   finally:s.server_close()
  self.assertFalse(hasattr(agents,'ask_ai'))
 def test_separate_defaults(self):
  self.assertEqual(inspect.signature(server.create_server).parameters['port'].default,8790)
  self.assertIn("parent/'data-community'",(ROOT/'server.py').read_text(encoding="utf-8"))
  compose=(ROOT/'compose.media.yml').read_text(encoding="utf-8")
  self.assertIn('name: homecore-community-media',compose)
  self.assertIn('127.0.0.1:8097:8096',compose)
  self.assertIn('8097',(ROOT/'host.py').read_text(encoding="utf-8"))
 def test_no_paid_ui(self):
  html=(ROOT/'web/index.html').read_text(encoding="utf-8")
  js=(ROOT/'web/app.js').read_text(encoding="utf-8")
  for token in ('apiKey','aiRun','ApiMira','gpt-6.3','ai_remaining'):
   self.assertNotIn(token.lower(),(html+js).lower())
  self.assertIn('localRun',html)
class CommunityHTTPTests(unittest.TestCase):
 setUp=test_http.HTTPTests.setUp
 tearDown=test_http.HTTPTests.tearDown
 request=test_http.HTTPTests.request
 def test_explicit_external_request_denied(self):
  # Mock external transport, never perform an external network request.
  with patch('urllib.request.build_opener') as opener:
   code,_=self.request('POST','/api/agent',{'role':'infra','mode':'api','confirm':True,'key':'test-only'})
   self.assertEqual(code,400)
   opener.assert_not_called()
  self.assertEqual(self.request('POST','/api/agent',{'role':'infra','mode':'local'})[0],200)
