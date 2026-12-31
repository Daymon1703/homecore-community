"""HomeCore local persistence and safe file operations."""
from pathlib import Path
import sqlite3, threading, shutil, zipfile, re, os, secrets, time
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from contextlib import contextmanager
MAX_FILE=64*1024**2
MAX_SNAPSHOT=512*1024**2
class DataError(ValueError): pass
def valid_name(value):
 if not isinstance(value,str) or not value or len(value)>180 or value.strip()!=value or value.endswith(('.', ' ')) or value in ('.','..') or re.search(r'[<>:"/\\|?*\x00-\x1f]',value) or re.match(r'^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)',value,re.I):
  raise DataError('Недопустимое имя файла.')
 return value
class Store:
 def __init__(self,root):
  self.root=Path(root).resolve(); self.root.mkdir(parents=True,exist_ok=True)
  self.library=self.root/'files';self.backups=self.root/'backups';self.knowledge=self.root/'knowledge'
  for d in (self.library,self.backups,self.knowledge):
   d.mkdir(exist_ok=True)
   if d.is_symlink() or d.resolve().parent!=self.root:raise DataError('Недопустимая папка хранилища.')
  self.db=self.root/'homecore.sqlite3';self.lock=threading.RLock()
  if self.db.is_symlink():raise DataError('Недопустимый файл базы.')
  with self.connection() as c:
   c.executescript('''CREATE TABLE IF NOT EXISTS subscriptions(id INTEGER PRIMARY KEY,name TEXT NOT NULL,kopecks INTEGER NOT NULL,cycle TEXT NOT NULL,renewal TEXT NOT NULL,active INTEGER NOT NULL DEFAULT 1); CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);''')
 @contextmanager
 def connection(self):
  with self.lock:
   c=sqlite3.connect(self.db);c.row_factory=sqlite3.Row
   try:
    with c:yield c
   finally:c.close()
 def _file(self,name,folder):
  name=valid_name(name);p=folder/name
  if folder.is_symlink() or folder.resolve().parent!=self.root or p.is_symlink() or p.resolve().parent!=folder:raise DataError('Недопустимый путь.')
  return p
 def file(self,name):
  p=self._file(name,self.library)
  if not p.is_file():raise DataError('Файл не найден.')
  return p
 def backup_file(self,name):
  p=self._file(name,self.backups)
  if p.suffix!='.zip' or not p.is_file():raise DataError('Снимок не найден.')
  return p
 def _listing(self,folder):
  items=[]
  for p in sorted(folder.iterdir(),key=lambda x:x.name.casefold()):
   try:
    if p.name.startswith('.upload-') or p.name.startswith('.snapshot-'):continue
    q=self._file(p.name,folder)
    if q.is_file():
     st=q.stat();items.append({'name':q.name,'size':st.st_size,'modified':datetime.fromtimestamp(st.st_mtime).isoformat(timespec='seconds')})
   except (OSError,DataError):continue
  return items
 def files(self):
  with self.lock:return self._listing(self.library)
 def notes(self):
  with self.lock:
   if self.knowledge.is_symlink() or self.knowledge.resolve().parent!=self.root:raise DataError('Недопустимый путь заметок.')
   return [x for x in self._listing(self.knowledge) if x['name'].lower().endswith('.md') and not x['name'].startswith('.')]
 def note_file(self,name):
  p=self._file(name,self.knowledge)
  if p.suffix.lower()!='.md' or p.name.startswith('.') or not p.is_file():raise DataError('Заметка не найдена.')
  return p
 def read_note(self,name):
  with self.lock:
   p=self.note_file(name)
   with p.open('rb') as f:raw=f.read(65537)
   if len(raw)>65536:raise DataError('Заметка больше 64 КиБ. Откройте её в Obsidian.')
   try:return raw.decode('utf-8-sig')
   except UnicodeError:raise DataError('Заметка должна быть в UTF-8.') from None
 def create_note(self,title,content):
  title=valid_name(title)
  if '.' in title or len(title)>120:raise DataError('Укажите название без расширения и точек.')
  if not isinstance(content,str) or not content.strip():raise DataError('Введите текст заметки.')
  try:raw=content.encode('utf-8')
  except UnicodeError:raise DataError('Неверная кодировка текста.') from None
  if len(raw)>24576:raise DataError('Новая заметка должна быть не больше 24 КиБ.')
  name=title+'.md'
  with self.lock:
   p=self._file(name,self.knowledge)
   if any(x.name.casefold()==name.casefold() for x in self.knowledge.iterdir()):raise DataError('Заметка уже существует; редактируйте её в Obsidian.')
   if shutil.disk_usage(self.root).free < len(raw)+256*1024**2:raise DataError('Недостаточно свободного места.')
   created=False
   try:
    with p.open('xb') as f:
     created=True;f.write(raw)
   except FileExistsError:raise DataError('Заметка уже существует.') from None
   except Exception:
    if created:p.unlink(missing_ok=True)
    raise
  return {'name':name,'size':len(raw)}
 def backup_list(self):
  with self.lock:return [x for x in self._listing(self.backups) if x['name'].endswith('.zip')]
 def upload(self,name,stream,size):
  if not isinstance(size,int) or not 0<size<=MAX_FILE:raise DataError('Допустимо от 1 байта до 64 МиБ.')
  with self.lock:
   dst=self._file(name,self.library)
   if dst.exists():raise DataError('Файл с таким именем уже существует.')
   if shutil.disk_usage(self.root).free < size+256*1024**2:raise DataError('Недостаточно свободного места.')
   created=False
   try:
    with dst.open('xb') as f:
     created=True;left=size
     while left:
      block=stream.read(min(left,65536))
      if not block:raise DataError('Загрузка прервана.')
      f.write(block);left-=len(block)
   except FileExistsError:raise DataError('Файл уже существует.') from None
   except Exception:
    if created:dst.unlink(missing_ok=True)
    raise
  return {'name':name,'size':size}
 def add_subscription(self,data):
  try:
   name=data['name'].strip();cycle=data['cycle'];amount=Decimal(str(data['amount']));renewal=date.fromisoformat(data['renewal']).isoformat()
   if not 1<=len(name)<=100 or cycle not in ('monthly','annual') or not amount.is_finite() or not 0<amount<=1000000 or amount!=amount.quantize(Decimal('.01')):raise ValueError()
   k=int(amount*100)
  except (KeyError,AttributeError,TypeError,ValueError,InvalidOperation):raise DataError('Проверьте название, стоимость, период и дату.') from None
  with self.connection() as c:return c.execute('INSERT INTO subscriptions(name,kopecks,cycle,renewal) VALUES(?,?,?,?)',(name,k,cycle,renewal)).lastrowid
 def disable_subscription(self,id):
  with self.connection() as c:
   if c.execute('UPDATE subscriptions SET active=0 WHERE id=? AND active=1',(int(id),)).rowcount!=1:raise DataError('Активная подписка не найдена.')
 def renew_subscription(self,id,renewal):
  try:value=date.fromisoformat(renewal).isoformat();id=int(id)
  except (TypeError,ValueError):raise DataError('Укажите корректную дату продления.') from None
  with self.connection() as c:
   if c.execute('UPDATE subscriptions SET renewal=? WHERE id=? AND active=1',(value,id)).rowcount!=1:raise DataError('Активная подписка не найдена.')
 def subscriptions(self):
  with self.connection() as c:rows=[dict(r) for r in c.execute('SELECT * FROM subscriptions ORDER BY active DESC,renewal,id')]
  active=[r for r in rows if r['active']]
  annual=sum(r['kopecks']*(12 if r['cycle']=='monthly' else 1) for r in active)
  for r in rows:
   r['amount']=r.pop('kopecks')/100;r['days_until']=(date.fromisoformat(r['renewal'])-date.today()).days
  return {'rows':rows,'active_count':len(active),'monthly_rub':round(annual/1200,2),'annual_rub':annual/100}
 def get(self,key,default=''):
  with self.connection() as c:
   row=c.execute('SELECT value FROM settings WHERE key=?',(key,)).fetchone()
   return row[0] if row else default
 def set(self,key,value):
  with self.connection() as c:c.execute('INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(key,str(value)))
 def snapshot(self,auto=False):
  with self.lock:
   listed=self.files();notes=self.notes();total=sum(x['size'] for x in listed+notes)+self.db.stat().st_size
   if total>MAX_SNAPSHOT:raise DataError('Снимок превышает предел 512 МиБ. Скопируйте большие данные отдельно.')
   if shutil.disk_usage(self.root).free<total+256*1024**2:raise DataError('Недостаточно места для снимка.')
   name=('auto-' if auto else 'manual-')+datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(3)+'.zip'
   dst=self._file(name,self.backups);tmp=self.backups/('.snapshot-'+secrets.token_hex(6));dbtmp=self.root/('.snapshot-'+secrets.token_hex(6)+'.db')
   try:
    with self.connection() as src:
     dest=sqlite3.connect(dbtmp)
     try:src.backup(dest)
     finally:dest.close()
    with zipfile.ZipFile(tmp,'x',compression=zipfile.ZIP_DEFLATED) as z:
     z.write(dbtmp,'homecore.sqlite3')
     for item in listed:z.write(self.file(item['name']),'files/'+item['name'])
     for item in notes:z.write(self.note_file(item['name']),'knowledge/'+item['name'])
     z.writestr('README.txt','HomeCore local snapshot. Includes SQLite, managed files and root Markdown notes. No subfolders/attachments/Obsidian settings or media. Restore with application stopped into a new empty folder. Keep a separate copy on another physical disk.')
    with zipfile.ZipFile(tmp) as z:
     if z.testzip() is not None:raise DataError('Контроль ZIP не пройден.')
    os.replace(tmp,dst)
    return dst
   finally:
    tmp.unlink(missing_ok=True);dbtmp.unlink(missing_ok=True)
 def daily(self):
  if self.get('auto_backup')!='1' or self.get('last_auto')==date.today().isoformat():return
  # Cap automatic copies without deleting any existing backups.
  if sum(x['name'].startswith('auto-') for x in self.backup_list())>=3:
   self.set('backup_status','Достигнут лимит 3 автоматических копий; перенесите ZIP вручную.')
   return
  self.set('last_auto',date.today().isoformat())
  try:
   p=self.snapshot(True);self.set('backup_status','Снимок создан: '+p.name)
  except (DataError,OSError) as exc:self.set('backup_status','Автокопия не создана: '+(str(exc) if isinstance(exc,DataError) else 'ошибка диска'))
def safe_summary(store,metrics):
 subs=store.subscriptions();files=store.files()
 return {'metrics':{k:metrics.get(k) for k in ('cpu_pct','ram_pct','disk_free_gb','disk_total_gb')},'storage':{'file_count':len(files),'total_bytes':sum(x['size'] for x in files),'backup_count':len(store.backup_list())},'subscriptions':{k:subs[k] for k in ('active_count','monthly_rub','annual_rub')}}
