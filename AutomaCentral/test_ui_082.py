import os,tempfile,threading,shutil
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as d:
 os.environ['AC_DATA']=d
 import server as s
 s.init()
 with s.db() as db:
  s.save(db,'clients',{'id':'a','name':'Cliente teste'})
  s.save(db,'machines',{'id':'m','client':'a','name':'PDV 1','printer':'Elgin','printerModel':'i9','scale':'Toledo','scalePort':'COM1','ip':'192.168.0.55'})
  s.save(db,'networkmaps',{'id':'a','client':'a','nodes':[{'id':'n','name':'PDV 1','type':'Computador','machine':'m','ip':'192.168.0.10','x':30,'y':30},{'id':'p','name':'Impressora','type':'Impressora de cupom','ip':'192.168.0.20','x':220,'y':30}],'links':[]})
 srv=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
 threading.Thread(target=srv.serve_forever,daemon=True).start()
 try:
  with sync_playwright() as p:
   browser=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
   page=browser.new_page(viewport={'width':1100,'height':850})
   errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.goto(f'http://127.0.0.1:{srv.server_port}/')
   page.locator('input[name=login]').fill('central')
   page.locator('input[name=password]').fill('12345678')
   page.locator('#login button').first.click()
   page.wait_for_selector('#main')
   page.evaluate("current='a'; edit('machines','m')")
   def field(k,f,i=0):return page.locator(f'[data-peripheral-list="{k}"] .peripheral-row82').nth(i).locator(f'[data-peripheral-field="{f}"]')
   assert field('printers','printer').input_value()=='Elgin'
   assert field('pdvScales','scalePort').input_value()=='COM1'
   page.locator('[data-peripheral-add="printers"]').click();field('printers','printer',1).fill('Epson')
   page.locator('[data-peripheral-add="pdvScales"]').click();field('pdvScales','scale',1).fill('Filizola')
   for i,program in enumerate(['SMAK','Elgin','Outros']):
    page.locator('[data-peripheral-add="scalePrograms"]').click()
    field('scalePrograms','program',i).select_option(program)
    assert field('scalePrograms','other',i).is_visible()==(program=='Outros')
   field('scalePrograms','other',2).fill('Personalizado')
   field('scalePrograms','notes',2).fill('Carga de produtos')
   page.locator('[name=touchMonitor]').select_option('Sim')
   page.locator('[name=scannerPort]').fill('USB')
   page.locator('[name=tefTerminal]').fill('0002')
   page.locator('[name=drawerConnection]').select_option('Sem conexão')
   page.locator('#modalform button[type=submit]').click()
   page.wait_for_selector('#modalform',state='detached')
   page.evaluate("edit('machines','m')")
   assert field('printers','printer',1).input_value()=='Epson'
   assert field('scalePrograms','other',2).input_value()=='Personalizado'
   assert page.locator('[name=tefTerminal]').input_value()=='0002'
   page.locator('[data-peripheral-list="printers"] .peripheral-row82').nth(0).locator('button').click()
   page.locator('#modalform button[type=submit]').click()
   page.wait_for_selector('#modalform',state='detached')
   page.evaluate("network60('a')")
   assert 'IP: 192.168.0.55' in page.locator('[data-node=n]').inner_text()
   assert 'IP: 192.168.0.20' in page.locator('[data-node=p]').inner_text()
   assert not errors,errors
   browser.close()
  print('OK: interface, inclusão, edição, exclusão, reabertura e IP atualizado no mapa.')
 finally:srv.shutdown();srv.server_close()
