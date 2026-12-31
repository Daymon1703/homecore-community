import io, json, sqlite3, tempfile, unittest, zipfile
from pathlib import Path
from contextlib import closing
from core import Store, DataError, safe_summary
from agents import local_advice
import test_http
class Knowledge(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.store=Store(Path(self.tmp.name))
 def tearDown(self): self.tmp.cleanup()
 def test_create_and_read(self):
  self.store.create_note('Инженерный журнал','## Тест\n[[HomeCore]]')
  self.assertEqual(self.store.read_note('Инженерный журнал.md'),'## Тест\n[[HomeCore]]')
  self.assertEqual([x['name'] for x in self.store.notes()],['Инженерный журнал.md'])
  with self.assertRaises(DataError):self.store.create_note('инженерный журнал','другое')
  self.assertEqual(self.store.read_note('Инженерный журнал.md'),'## Тест\n[[HomeCore]]')
 def test_external_change(self):
  self.store.create_note('Note','old')
  (self.store.knowledge/'Note.md').write_text('external',encoding='utf-8')
  self.assertEqual(self.store.read_note('Note.md'),'external')
 def test_validation(self):
  for name in ('../escape','CON','name.exe','/outside',''):
   with self.subTest(name=name),self.assertRaises(DataError):self.store.create_note(name,'text')
  with self.assertRaises(DataError):self.store.create_note('ok','x'*30000)
  with self.assertRaises(DataError):self.store.read_note('../homecore.sqlite3')
 def test_backup_restore_and_privacy(self):
  self.store.create_note('private-name','private-content')
  self.store.upload('test.txt',io.BytesIO(b'abc'),3)
  self.store.add_subscription({'name':'test','amount':'450','cycle':'monthly','renewal':'2027-01-22'})
  path=self.store.snapshot()
  with tempfile.TemporaryDirectory() as restored,zipfile.ZipFile(path) as z:
   self.assertIsNone(z.testzip())
   self.assertEqual(z.read('knowledge/private-name.md'),b'private-content')
   z.extractall(restored)
   copy=Store(restored)
   self.assertEqual(copy.read_note('private-name.md'),'private-content')
   self.assertEqual(copy.subscriptions()['monthly_rub'],450)
   self.assertEqual(copy.file('test.txt').read_bytes(),b'abc')
   with closing(sqlite3.connect(copy.db)) as c:self.assertEqual(c.execute('pragma quick_check').fetchone()[0],'ok')
  self.assertNotIn('private-',json.dumps(safe_summary(self.store,{}))+local_advice('infra',safe_summary(self.store,{})))
class KnowledgeHTTP(test_http.HTTPTests):
 def test_knowledge_api(self):
  self.assertEqual(self.request('POST','/api/notes',{'title':'QA','content':'hello'},auth=False)[0],403)
  self.assertEqual(self.request('POST','/api/notes',{'title':'QA','content':'hello'})[0],201)
  self.assertEqual(json.loads(self.request('GET','/api/note?name=QA.md')[1])['content'],'hello')
  self.assertEqual(json.loads(self.request('GET','/api/state')[1])['notes'][0]['name'],'QA.md')
  self.assertEqual(self.request('GET','/api/note?name=..%2Fhomecore.sqlite3')[0],400)
