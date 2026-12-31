import tempfile,unittest,io,zipfile,sqlite3
from pathlib import Path
from datetime import date
from core import Store, valid_name, safe_summary, DataError
class CoreTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.store=Store(Path(self.tmp.name))
 def tearDown(self):self.tmp.cleanup()
 def test_bad_names(self):
  for n in ('../secret','a/b','a\\b','CON.txt','foo:bar','bad.','NUL',''):
   with self.subTest(n=n),self.assertRaises(DataError):valid_name(n)
  self.assertEqual(valid_name('Мой файл.txt'),'Мой файл.txt')
 def test_upload_and_no_overwrite(self):
  self.store.upload('ok.txt',io.BytesIO(b'abc'),3)
  self.assertEqual(self.store.file('ok.txt').read_bytes(),b'abc')
  with self.assertRaises(DataError):self.store.upload('ok.txt',io.BytesIO(b'def'),3)
  self.assertEqual(self.store.file('ok.txt').read_bytes(),b'abc')
 def test_short_upload(self):
  with self.assertRaises(DataError):self.store.upload('bad.txt',io.BytesIO(b'a'),2)
  self.assertEqual(self.store.files(),[])
 def test_savings(self):
  a=self.store.add_subscription({'name':'monthly','amount':'450','cycle':'monthly','renewal':'2027-01-19'})
  self.store.add_subscription({'name':'annual','amount':'1200','cycle':'annual','renewal':'2027-03-01'})
  self.assertEqual(self.store.subscriptions()['monthly_rub'],550)
  self.store.disable_subscription(a)
  self.assertEqual(self.store.subscriptions()['monthly_rub'],100)
  self.assertEqual(Store(Path(self.tmp.name)).subscriptions()['annual_rub'],1200)
 def test_renewal_update(self):
  id=self.store.add_subscription({'name':'monthly','amount':'450','cycle':'monthly','renewal':'2027-01-19'})
  self.store.renew_subscription(id,'2027-02-19')
  self.assertEqual(self.store.subscriptions()['rows'][0]['renewal'],'2027-02-19')
  with self.assertRaises(DataError):self.store.renew_subscription(id,'bad')
 def test_invalid_values(self):
  for amount in ('nan','-1','1e40','0','1.001'):
   with self.assertRaises(DataError):self.store.add_subscription({'name':'x','amount':amount,'cycle':'monthly','renewal':'2027-01-01'})
 def test_backup(self):
  self.store.upload('safe.txt',io.BytesIO(b'ok'),2)
  p=self.store.snapshot()
  with zipfile.ZipFile(p) as z:
   self.assertEqual(z.testzip(),None);self.assertEqual(z.read('files/safe.txt'),b'ok')
   self.assertIn('homecore.sqlite3',z.namelist())
 def test_ai_privacy(self):
  self.store.add_subscription({'name':'secret name','amount':'100','cycle':'monthly','renewal':'2027-01-01'})
  self.store.upload('sensitive.txt',io.BytesIO(b'personal'),8)
  summary=safe_summary(self.store,{'cpu_pct':15,'ram_pct':42,'disk_free_gb':16,'hostname':'secret pc'})
  self.assertEqual(summary['subscriptions']['monthly_rub'],100)
  self.assertNotIn('secret',str(summary));self.assertNotIn('sensitive',str(summary));self.assertNotIn('personal',str(summary))
if __name__=='__main__':unittest.main()
