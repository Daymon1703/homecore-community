"""Deterministic local diagnostic rules; no remote provider."""
from core import DataError
ROLES={'infra':'инженер мониторинга Windows/Linux','storage':'инженер хранилищ и резервного копирования','budget':'аналитик личных подписок и расходов'}
def local_advice(role,s):
 if role not in ROLES:raise DataError('Неизвестный агент.')
 m=s.get('metrics',{});st=s.get('storage',{});sub=s.get('subscriptions',{})
 if role=='infra':
  cpu=m.get('cpu_pct');ram=m.get('ram_pct');disk=m.get('disk_free_gb')
  out=[f'CPU: {cpu} %.' if cpu is not None else 'Метрика CPU недоступна.',f'RAM: {ram} %.' if ram is not None else 'Метрика RAM недоступна.',f'Свободно на диске данных: {disk} ГиБ.' if disk is not None else 'Метрика диска недоступна.']
  if ram is not None and ram>=85:out.append('Высокое потребление памяти: проверьте процессы и ограничьте WSL.')
  if disk is not None and disk<20:out.append('Мало свободного места: не загружайте крупные образы Docker.')
  if cpu is not None and cpu>=85:out.append('CPU высок на текущем замере; проверьте динамику, не делайте вывод по одной точке.')
 elif role=='storage':
  out=[f"Учтённых файлов HomeCore: {st.get('file_count',0)}, объём: {round(st.get('total_bytes',0)/1024**2,1)} МиБ.",f"Снимков: {st.get('backup_count',0)}. Скопируйте ZIP на отдельный физический диск."]
  if not st.get('backup_count'):out.append('Создайте первый снимок.')
 else:
  out=[f"Активных подписок: {sub.get('active_count',0)}.",f"Эквивалент: {sub.get('monthly_rub',0):.2f} ₽/мес, {sub.get('annual_rub',0):.2f} ₽/год.",'Сумма — учётные планы, не факт списания. Сравните с фактическими платежами и расходами на электроэнергию.']
 return '\n'.join(out)
