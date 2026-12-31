"""Small real host probes; absent values remain null."""
import platform,os,time,subprocess,json,shutil,http.client
from pathlib import Path
def _pct(n):return round(max(0,min(100,float(n))),1)
def _run(args,timeout):
 try:
  r=subprocess.run(args,capture_output=True,timeout=timeout,check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
  return r.stdout.decode('utf-8-sig',errors='replace').strip()
 except (OSError,subprocess.SubprocessError):return None
def _win():
 script="[Console]::OutputEncoding=[Text.Encoding]::UTF8; $c=Get-CimInstance Win32_Processor; $o=Get-CimInstance Win32_OperatingSystem; [PSCustomObject]@{cpu_pct=($c|Measure-Object -Property LoadPercentage -Average).Average;ram_total_gb=$o.TotalVisibleMemorySize/1MB;ram_free_gb=$o.FreePhysicalMemory/1MB;cpu_model=($c|Select-Object -First 1).Name} | ConvertTo-Json -Compress"
 try:
  raw=json.loads(_run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],10) or '{}')
  total=raw.get('ram_total_gb');free=raw.get('ram_free_gb')
  return {'cpu_pct':_pct(raw['cpu_pct']) if raw.get('cpu_pct') is not None else None,'ram_total_gb':round(total,1) if total else None,'ram_free_gb':round(free,1) if free is not None else None,'ram_pct':_pct(100*(total-free)/total) if total and free is not None else None,'cpu_model':raw.get('cpu_model') or 'AMD/Intel'}
 except (ValueError,TypeError,KeyError):return {}
def _linux():
 def cpu():
  values=[int(x) for x in Path('/proc/stat').read_text().splitlines()[0].split()[1:9]]
  return (sum(values),values[3]+values[4])
 out={}
 try:
  a,i=cpu();time.sleep(.12);b,j=cpu();out['cpu_pct']=_pct(100*(1-(j-i)/(b-a))) if b>a else None
 except (OSError,ValueError,IndexError):pass
 try:
  mem={x.split(':',1)[0]:int(x.split()[1]) for x in Path('/proc/meminfo').read_text().splitlines() if ':' in x}
  total=mem['MemTotal'];free=mem['MemAvailable'];out.update(ram_total_gb=round(total/1048576,1),ram_free_gb=round(free/1048576,1),ram_pct=_pct(100*(total-free)/total))
 except (OSError,ValueError,IndexError,KeyError):pass
 try:out['cpu_model']=next(x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name'))
 except (OSError,StopIteration):pass
 return out
def get_metrics(root):
 out={k:None for k in ('cpu_pct','ram_total_gb','ram_free_gb','ram_pct','disk_total_gb','disk_free_gb','system_disk_free_gb')}
 out.update(os=platform.system(),cpu_model=platform.processor() or 'Не определён',logical_cores=os.cpu_count(),timestamp=time.time())
 out.update(_win() if platform.system()=='Windows' else _linux() if platform.system()=='Linux' else {})
 try:
  d=shutil.disk_usage(root);out.update(disk_total_gb=round(d.total/1024**3,1),disk_free_gb=round(d.free/1024**3,1))
  if platform.system()=='Windows':out['system_disk_free_gb']=round(shutil.disk_usage(os.environ.get('SystemDrive','C:')+'\\').free/1024**3,1)
 except OSError:pass
 return out
def services():
 docker=_run(['docker','version','--format','{{.Server.Version}}'],3)
 wsl=platform.system()=='Windows' and bool(shutil.which('wsl.exe'))
 state={'docker':{'state':'running' if docker else 'unavailable','detail':('Engine '+docker[:60]) if docker else 'Docker Engine недоступен'},'wsl':{'state':'present' if wsl else 'unknown','detail':'Команда WSL обнаружена' if wsl else 'Не проверено'},'media':{'state':'unavailable','detail':'Jellyfin не подтверждён'}}
 c=None
 try:
  c=http.client.HTTPConnection('127.0.0.1',8097,timeout=1.5);c.request('GET','/System/Info/Public');r=c.getresponse()
  data=json.loads(r.read(65536))
  if r.status==200 and isinstance(data,dict) and 'jellyfin' in str(data.get('ProductName','')).lower():state['media']={'state':'running','detail':'Jellyfin API отвечает'}
 except (OSError,ValueError,http.client.HTTPException):pass
 finally:
  if c:c.close()
 return state
