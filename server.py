"""Loopback-only HomeCore HTTP server. No shell execution via API."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import argparse,threading,time,secrets,json,urllib.parse,webbrowser,sys,shutil
from pathlib import Path
from core import Store,DataError,MAX_FILE,safe_summary
from host import get_metrics,services
from agents import local_advice
STATIC=Path(__file__).parent/'web'
class State:
 def __init__(self,root,background):
  self.store=Store(root);self.lock=threading.Lock();self.metrics=get_metrics(root);self.history=[self.metrics];self.services={'docker':{'state':'unknown','detail':'Проверяем'},'wsl':{'state':'unknown','detail':'Проверяем'},'media':{'state':'unknown','detail':'Проверяем'}}
  self.stop=threading.Event()
  if background:
   threading.Thread(target=self.sample,daemon=True).start()
   threading.Thread(target=self.probe,daemon=True).start()
   threading.Thread(target=self.backup_loop,daemon=True).start()
 def sample(self):
  while not self.stop.wait(15):
   m=get_metrics(self.store.root)
   with self.lock:
    self.metrics=m;self.history=(self.history+[m])[-120:]
 def probe(self):
  while not self.stop.is_set():
   current=services()
   with self.lock:self.services=current
   self.stop.wait(30)
 def backup_loop(self):
  while not self.stop.is_set():
   try:self.store.daily()
   except OSError:pass
   self.stop.wait(60)
 def status(self):
  with self.lock:m=dict(self.metrics);history=list(self.history);s=dict(self.services)
  return {'version':'1.0.0-community','metrics':m,'history':history,'services':s,'files':self.store.files(),'notes':self.store.notes(),'knowledge_path':str(self.store.knowledge),'backups':self.store.backup_list(),'subscriptions':self.store.subscriptions(),'auto_backup':self.store.get('auto_backup')=='1','backup_status':self.store.get('backup_status','Автоматические снимки не настроены.'),'privacy':safe_summary(self.store,m),'root':str(self.store.root)}
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def _headers(self,status,typ,length,extra=None):
  self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(length));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('X-Frame-Options','DENY');self.send_header('Referrer-Policy','no-referrer');self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; font-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
  if extra:
   for k,v in extra.items():self.send_header(k,v)
  self.end_headers()
 def reply(self,status,data):
  body=json.dumps(data,ensure_ascii=False,allow_nan=False).encode();self._headers(status,'application/json; charset=utf-8',len(body));self.wfile.write(body)
 def secure(self,token=True):
  host=f'127.0.0.1:{self.server.server_port}'
  return self.headers.get_all('Host')==[host] and self.headers.get('Origin') in (None,'http://'+host) and self.headers.get('Sec-Fetch-Site') not in ('cross-site','same-site') and (not token or secrets.compare_digest(self.headers.get('X-HomeCore-Token',''),self.server.token))
 def _body(self):
  try:n=int(self.headers.get('Content-Length','0'))
  except ValueError:raise DataError('Некорректный запрос.')
  if not 0<n<=32768:raise DataError('Пустой или слишком большой запрос.')
  try:
   data=json.loads(self.rfile.read(n))
   if not isinstance(data,dict):raise ValueError()
   return data
  except (ValueError,UnicodeError):raise DataError('Некорректные данные JSON.') from None
 def _file_reply(self,p):
  size=p.stat().st_size
  self._headers(200,'application/octet-stream',size,{'Content-Disposition':"attachment; filename*=UTF-8''"+urllib.parse.quote(p.name)})
  with p.open('rb') as f:shutil.copyfileobj(f,self.wfile,65536)
 def do_GET(self):
  path=urllib.parse.urlsplit(self.path);static={'/':('index.html','text/html; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8'),'/app.js':('app.js','application/javascript; charset=utf-8')}
  if not self.secure(path.path not in static):return self.reply(403,{'error':'Доступ запрещён.'})
  try:
   if path.path in static:
    name,typ=static[path.path];b=(STATIC/name).read_bytes()
    if name=='index.html':b=b.replace(b'__HOMECORE_TOKEN__',self.server.token.encode())
    self._headers(200,typ,len(b));self.wfile.write(b);return
   if path.path=='/api/state':return self.reply(200,self.server.state.status())
   if path.path=='/api/note':
    name=urllib.parse.parse_qs(path.query).get('name',[''])[0];return self.reply(200,{'name':name,'content':self.server.state.store.read_note(name)})
   if path.path in ('/api/download','/api/backup-download'):
    name=urllib.parse.parse_qs(path.query).get('name',[''])[0];st=self.server.state.store
    return self._file_reply(st.file(name) if path.path=='/api/download' else st.backup_file(name))
   return self.reply(404,{'error':'Не найдено.'})
  except DataError as e:self.reply(400,{'error':str(e)})
  except (BrokenPipeError,ConnectionResetError):pass
  except OSError:self.reply(500,{'error':'Ошибка чтения локальных данных.'})
 def do_POST(self):
  if not self.secure():return self.reply(403,{'error':'Доступ запрещён.'})
  path=urllib.parse.urlsplit(self.path);st=self.server.state.store
  try:
   if path.path=='/api/upload':
    try:n=int(self.headers.get('Content-Length','0'))
    except ValueError:raise DataError('Неверный размер.')
    name=urllib.parse.parse_qs(path.query).get('name',[''])[0]
    return self.reply(201,st.upload(name,self.rfile,n))
   d=self._body()
   if path.path=='/api/notes':return self.reply(201,st.create_note(d.get('title'),d.get('content')))
   if path.path=='/api/subscriptions':return self.reply(201,{'id':st.add_subscription(d)})
   if path.path=='/api/subscriptions/disable':st.disable_subscription(d.get('id'));return self.reply(200,{'ok':True})
   if path.path=='/api/subscriptions/renew':st.renew_subscription(d.get('id'),d.get('renewal'));return self.reply(200,{'ok':True})
   if path.path=='/api/backup':p=st.snapshot();return self.reply(201,{'name':p.name})
   if path.path=='/api/settings':
    if type(d.get('auto_backup')) is not bool:raise DataError('Неверная настройка.')
    st.set('auto_backup','1' if d['auto_backup'] else '0');return self.reply(200,{'ok':True})
   if path.path=='/api/agent':
    summary=safe_summary(st,self.server.state.metrics);role=d.get('role');mode=d.get('mode')
    if mode=='local':answer=local_advice(role,summary)
    else:raise DataError('Community поддерживает только локальный анализ.')
    return self.reply(200,{'answer':answer,'mode':mode})
   return self.reply(404,{'error':'Не найдено.'})
  except (DataError,TypeError,ValueError) as e:
   self.reply(400,{'error':str(e) if isinstance(e,DataError) else 'Некорректные данные.'})
  except (BrokenPipeError,ConnectionResetError):pass
  except OSError:self.reply(500,{'error':'Ошибка локальной операции.'})
class Server(ThreadingHTTPServer):
 daemon_threads=True
 def server_close(self):
  if hasattr(self,'state'):self.state.stop.set()
  super().server_close()
def create_server(root,port=8790,background=True):
 s=Server(('127.0.0.1',port),Handler);s.token=secrets.token_urlsafe(32)
 try:s.state=State(root,background);return s
 except Exception:s.server_close();raise
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',default=str(Path(__file__).parent/'data-community'));p.add_argument('--port',type=int,default=8790);p.add_argument('--no-browser',action='store_true');a=p.parse_args()
 try:s=create_server(Path(a.data),a.port)
 except (DataError,OSError) as exc:print('HOMECORE: не удалось запустить:',exc);return 1
 url=f'http://127.0.0.1:{s.server_port}/';print('HOMECORE COMMUNITY 1.0:',url);print('Data:',s.state.store.root);print('Ctrl+C to stop. Local access only.')
 if not a.no_browser:threading.Timer(.5,lambda:webbrowser.open(url)).start()
 try:s.serve_forever()
 except KeyboardInterrupt:pass
 finally:s.server_close()
 return 0
if __name__=='__main__':sys.exit(main())
