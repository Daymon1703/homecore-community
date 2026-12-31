"""Optional actual Chromium UI smoke test (not required on buyer Windows)."""
import sys,tempfile,threading,os,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import create_server
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as d:
 s=create_server(Path(d)/'data',0,background=True);t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
 try:
  with sync_playwright() as p:
   opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
   if Path('/usr/lib/chromium/chromium').is_file():opts['executable_path']='/usr/bin/chromium'
   browser=p.chromium.launch(**opts)
   page=browser.new_page(viewport={'width':1440,'height':1000})
   errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
   page.goto(f'http://127.0.0.1:{s.server_port}/')
   page.get_by_text('Локальная связь',exact=True).wait_for(timeout=15000)
   assert page.locator('#cpu').inner_text()!='—' or page.locator('#ram').inner_text()!='—'
   assert page.locator('#disk').inner_text()!='—'
   page.locator('[data-color=ocean]').click()
   assert page.locator('body').get_attribute('data-theme')=='ocean'
   page.locator('[data-color=jade]').click()
   page.screenshot(path=str(Path(tempfile.gettempdir())/'homecore-overview.png'),full_page=True,animations='disabled')
   page.locator('[data-view=budget]').click()
   page.locator('[name=name]').fill('Тест VPS')
   page.locator('[name=amount]').fill('450')
   page.locator('[name=renewal]').fill('2027-01-19')
   page.get_by_role('button',name='Добавить',exact=True).click()
   page.get_by_text('Подписка добавлена.').wait_for()
   page.wait_for_function("document.getElementById('budgetMonthly').textContent.includes('450')")
   page.locator('#watts').fill('60');page.locator('#tariff').fill('7')
   assert '302,4' in page.locator('#powerCost').inner_text()
   page.locator('[data-view=storage]').click()
   page.locator('#fileInput').set_input_files({'name':'test.txt','mimeType':'text/plain','buffer':b'synthetic'})
   page.locator('#upload').click()
   page.get_by_text('Файл сохранён.').wait_for()
   page.get_by_text('test.txt',exact=True).wait_for()
   page.locator('#backupMake').click()
   page.get_by_text('Снимок готов:',exact=False).wait_for()
   page.locator('[data-view=agents]').click()
   page.locator('#localRun').click()
   page.get_by_text('ЛОКАЛЬНЫЕ ПРАВИЛА',exact=True).wait_for()
   assert 'CPU' in page.locator('#agentAnswer').inner_text()
   page.screenshot(path=str(Path(tempfile.gettempdir())/'homecore-agents.png'),full_page=True,animations='disabled')
   page.locator('[data-view=overview]').click()
   page.set_viewport_size({'width':390,'height':844})
   page.screenshot(path=str(Path(tempfile.gettempdir())/'homecore-mobile.png'),full_page=True,animations='disabled')
   assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
   assert not errors,errors
   browser.close()
   print('PASS: actual Chromium, desktop/mobile, real metrics, themes, subscription, calculator, upload, snapshot, local diagnostics; page errors 0')
 finally:
  s.shutdown();s.server_close();t.join(2)
