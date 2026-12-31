import io, json, sqlite3, subprocess, sys, tempfile, unittest, zipfile, hashlib, stat
from pathlib import Path
from unittest.mock import patch
from core import Store
import backup_verify
from backup_verify import verify_backup, BackupVerificationError

class BackupVerifierTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory()
  self.base=Path(self.tmp.name)
  store=Store(self.base/'data')
  store.upload('test.txt',io.BytesIO(b'synthetic'),9)
  store.create_note('Runbook','# Recovery')
  store.add_subscription({'name':'test','amount':'123','cycle':'monthly','renewal':'2027-01-01'})
  self.snapshot=store.snapshot()
 def tearDown(self):
  self.tmp.cleanup()
 def altered(self, name=None, content=None, remove=None):
  result=self.base/'modified.zip'
  with zipfile.ZipFile(self.snapshot) as old, zipfile.ZipFile(result,'w') as new:
   for info in old.infolist():
    if info.filename!=remove:new.writestr(info,old.read(info))
   if name is not None:new.writestr(name,content)
  return result
 def test_valid_generated_snapshot(self):
  before=self.snapshot.read_bytes()
  result=verify_backup(self.snapshot)
  self.assertEqual(result['files'],1)
  self.assertEqual(result['notes'],1)
  self.assertEqual(result['sqlite'],'ok')
  self.assertEqual(result['sha256'],hashlib.sha256(before).hexdigest())
  self.assertEqual(self.snapshot.read_bytes(),before)
  self.assertFalse((self.base/'test.txt').exists())
 def test_expected_digest(self):
  digest=hashlib.sha256(self.snapshot.read_bytes()).hexdigest()
  self.assertEqual(verify_backup(self.snapshot,digest.upper())['sha256'],digest)
  with self.assertRaises(BackupVerificationError):verify_backup(self.snapshot,'0'*64)
 def test_path_escape_case_collision_and_unknown(self):
  for name in ('../outside.txt','files/../outside.txt','files/TEST.TXT','knowledge/subdir/note.md','extra.txt','files/C:secret','files/CON','files/trailing.'):
   with self.subTest(name=name),self.assertRaises(BackupVerificationError):
    verify_backup(self.altered(name,'invalid'))
  self.assertFalse((self.base/'outside.txt').exists())
 def test_symlink(self):
  info=zipfile.ZipInfo('files/link')
  info.create_system=3
  info.external_attr=(stat.S_IFLNK|0o777)<<16
  with self.assertRaises(BackupVerificationError):verify_backup(self.altered(info,'../outside'))
 def test_missing_and_invalid_db(self):
  with self.assertRaises(BackupVerificationError):verify_backup(self.altered(remove='homecore.sqlite3'))
  with self.assertRaises(BackupVerificationError):verify_backup(self.altered('homecore.sqlite3',b'not sqlite',remove='homecore.sqlite3'))
 def test_valid_sqlite_wrong_schema(self):
  db=self.base/'unrelated.db'
  c=sqlite3.connect(db)
  try:
   c.execute('CREATE TABLE unrelated(id INTEGER)')
   c.commit()
  finally:c.close()
  with self.assertRaises(BackupVerificationError):verify_backup(self.altered('homecore.sqlite3',db.read_bytes(),remove='homecore.sqlite3'))
 def test_corrupt_archive(self):
  path=self.base/'truncated.zip'
  path.write_bytes(self.snapshot.read_bytes()[:128])
  with self.assertRaises(BackupVerificationError):verify_backup(path)
 def test_duplicate_entries(self):
  with self.assertWarns(UserWarning):bad=self.altered('files/test.txt',b'duplicate')
  with self.assertRaises(BackupVerificationError):verify_backup(bad)
 def test_size_cap(self):
  with patch.object(backup_verify,'MAX_TOTAL_BYTES',1024):
   with self.assertRaises(BackupVerificationError):verify_backup(self.snapshot)
 def test_cli_json_success_and_failure(self):
  cli=Path(__file__).resolve().parents[1]/'backup_verify.py'
  good=subprocess.run([sys.executable,str(cli),str(self.snapshot),'--json'],capture_output=True,text=True,encoding='utf-8')
  self.assertEqual(good.returncode,0,good.stderr)
  self.assertEqual(json.loads(good.stdout)['sqlite'],'ok')
  bad=subprocess.run([sys.executable,str(cli),str(self.base/'missing.zip'),'--json'],capture_output=True,text=True,encoding='utf-8')
  self.assertEqual(bad.returncode,1)
  self.assertFalse(json.loads(bad.stdout)['valid'])
