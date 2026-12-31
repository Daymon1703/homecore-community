import unittest,tempfile,threading,http.client,json
from pathlib import Path
from server import create_server
class HTTPTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory()
  self.s=create_server(Path(self.tmp.name),0,background=False)
  self.port=self.s.server_port;self.origin=f'http://127.0.0.1:{self.port}'
  self.t=threading.Thread(target=self.s.serve_forever,daemon=True);self.t.start()
 def tearDown(self):
  self.s.shutdown();self.s.server_close();self.t.join(2);self.tmp.cleanup()
 def request(self,method,path,body=None,headers=None,auth=True):
  c=http.client.HTTPConnection('127.0.0.1',self.port,timeout=8)
  h={'X-HomeCore-Token':self.s.token} if auth else {}
  if headers:h.update(headers)
  if isinstance(body,dict):body=json.dumps(body).encode();h['Content-Type']='application/json'
  c.request(method,path,body=body,headers=h)
  r=c.getresponse();data=r.read();status=r.status;c.close();return status,data
 def test_root_security(self):
  s,b=self.request('GET','/',auth=False);self.assertEqual(s,200);self.assertIn(self.s.token.encode(),b)
  self.assertEqual(self.request('GET','/api/state',auth=False)[0],403)
  self.assertEqual(self.request('GET','/api/state',headers={'Host':'evil.test'})[0],403)
  self.assertEqual(self.request('GET','/api/state',headers={'Origin':'https://evil.test'})[0],403)
 def test_state_and_subscriptions(self):
  code,b=self.request('GET','/api/state');self.assertEqual(code,200)
  self.assertGreater(json.loads(b)['metrics']['disk_total_gb'],0)
  code,b=self.request('POST','/api/subscriptions',{'name':'synthetic','amount':'450','cycle':'monthly','renewal':'2027-01-19'})
  self.assertEqual(code,201)
  self.assertEqual(json.loads(self.request('GET','/api/state')[1])['subscriptions']['monthly_rub'],450)
  self.assertEqual(self.request('POST','/api/subscriptions',{'name':'a','amount':'-1','cycle':'monthly','renewal':'2027-01-19'})[0],400)
 def test_upload_download_and_snapshot(self):
  self.assertEqual(self.request('POST','/api/upload?name=test.txt',b'abc')[0],201)
  self.assertEqual(self.request('GET','/api/download?name=test.txt'),(200,b'abc'))
  self.assertEqual(self.request('POST','/api/upload?name=..%2Fsecret',b'abc')[0],400)
  s,b=self.request('POST','/api/backup',{});self.assertEqual(s,201)
  name=json.loads(b)['name'];self.assertTrue(self.request('GET','/api/backup-download?name='+name)[1].startswith(b'PK'))
 def test_local_only(self):
  self.assertEqual(self.request('POST','/api/agent',{'role':'infra','mode':'api','key':'no'} )[0],400)
  self.assertEqual(self.request('POST','/api/agent',{'role':'infra','mode':'local'})[0],200)
if __name__=='__main__':unittest.main()
