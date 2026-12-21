import os,tempfile,threading
from playwright.sync_api import sync_playwright
os.environ['AC_DATA']=tempfile.mkdtemp()
import server as s
s.init()
with s.db() as db:
 for k,r in [
  ('clients',{'id':'a','name':'Cliente A'}),('clients',{'id':'b','name':'Cliente B'}),('clients',{'id':'c','name':'Cliente C'}),
  ('houses',{'id':'h','name':'Gateway'}),('versions',{'id':'v','name':'ERP','house':'h'}),
  ('machines',{'id':'m','client':'a','terminal':'PDV 1','house':'h','versionId':'v'}),
  ('machines',{'id':'m2','client':'a','terminal':'PDV 2','house':'h','versionId':'v'}),
  ('systems',{'id':'sy','client':'a','machine':'m2','house':'h','version':'v'}),
  ('systems',{'id':'other','client':'b','house':'h','version':'v'}),
  ('contracts',{'id':'old','client':'a','name':'Legado','machine':'m2','status':'Ativo','method':'Pix'}),
 ]:s.save(db,k,r)
srv=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 page=browser.new_page()
 page.goto(f'http://127.0.0.1:{srv.server_port}/')
 page.wait_for_selector('input[name=login]')
 page.locator('input[name=login]').fill('central')
 page.locator('input[name=password]').fill('12345678')
 page.locator('#login button[type=submit],#login button').first.click()
 page.wait_for_selector('#main')
 page.evaluate("current='a'; edit('contracts')")
 links=page.locator('#contractList74 input')
 assert set(links.evaluate_all('(els)=>els.map(e=>e.dataset.link74)'))=={'s:sy','m:m'}
 page.locator('[data-link74="m:m"]').check()
 page.locator('[data-link74="s:sy"]').check()
 assert set(__import__('json').loads(page.locator('[name=links]').input_value()))=={'s:sy','m:m'}
 page.locator('#contractSearch74').fill('PDV 2')
 assert links.count()==1
 page.locator('[name=client]').select_option('b')
 assert page.locator('[data-link74="s:other"]').is_checked()
 page.locator('[name=client]').select_option('c')
 assert links.count()==0
 page.locator('[name=client]').select_option('a')
 page.locator('[data-link74="m:m"]').check()
 page.locator('[data-link74="s:sy"]').check()
 assert page.locator('[name=name]').get_attribute('readonly') is not None
 page.locator('[name=generateFinance]').uncheck()
 page.locator('#modalform button[type=submit]').click()
 page.wait_for_selector('#modalform',state='detached')
 with s.db() as db:
  saved=next(r for r in s.records(db,'contracts') if r['name'].startswith('CTR-'))
  assert set(saved['links'])=={'m:m','s:sy'}
 page.evaluate("edit('contracts','old')")
 assert page.locator('[data-link74="m:m2"]').is_checked()
 assert page.locator('[data-link74="s:sy"]').is_disabled()
 browser.close()
srv.shutdown()
print('OK: interface real, seleção por cliente, pesquisa filtrada, deduplicação, gravação e edição legada.')
