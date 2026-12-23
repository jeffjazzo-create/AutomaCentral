import tempfile,os,threading,urllib.request,http.cookiejar,json
with tempfile.TemporaryDirectory() as d:
 os.environ['AC_DATA']=d
 import server as s
 s.init()
 with s.db() as c:
  s.save(c,'clients',{'id':'cl','name':'Cliente teste'})
  s.save(c,'machines',{'id':'m','client':'cl','name':'PDV','printer':'Elgin','printerModel':'i9','scale':'Toledo','scalePort':'COM1','ip':'192.168.0.5'})
 srv=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
 threading.Thread(target=srv.serve_forever,daemon=True).start()
 op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
 def api(path,data=None):
  req=urllib.request.Request(f'http://127.0.0.1:{srv.server_port}/api/'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
  with op.open(req) as r:return json.load(r)
 def update(**row):return api('record',{'kind':'machines','row':{'id':'m',**row}})
 try:
  api('login',{'login':'central','password':'12345678'})
  r=update(printerModel='i9 USB')
  assert r['printers'][0]['printer']=='Elgin' and r['printers'][0]['printerModel']=='i9 USB'
  r=update(printers=[{'printer':'Elgin','printerModel':'i9','ip':'192.168.0.11'},{'printer':'Epson','printerModel':'TM-T20'}],pdvScales=[{'scale':'Toledo','scalePort':'COM1'},{'scale':'Filizola','scalePort':'COM2'}],scalePrograms=[{'program':'MGV7','notes':'Cargas'},{'program':'SMAK'},{'program':'Elgin'},{'program':'Outros','other':'Programa local','notes':'Teste'}],scannerModel='Honeywell',scannerPort='USB',tefOperator='Teste',tefPinpad='PPC',tefPort='COM3',tefTerminal='0001',tefServer='10.0.0.2',tefNotes='VPN',drawerModel='Gaveta A',drawerConnection='Com conexão',touchMonitor='Sim')
  assert len(r['printers'])==2 and len(r['pdvScales'])==2 and len(r['scalePrograms'])==4 and r['tefTerminal']=='0001'
  r=update(printerModel='i9 atualizada')
  assert len(r['printers'])==2 and r['printers'][0]['ip']=='192.168.0.11' and r['printers'][1]['printer']=='Epson' and r['touchMonitor']=='Sim'
  for bad in [dict(scalePrograms=[{'program':'Outros'}]),dict(printers={'x':1}),dict(drawerConnection='inválida'),dict(touchMonitor='inválido')]:
   try:update(**bad)
   except urllib.error.HTTPError as e:assert e.code==400
   else:raise AssertionError('Aceitou dados inválidos')
  r=update(printers=[])
  assert r['printers']==[] and r['printer']=='' and len(r['pdvScales'])==2 and r['scalePrograms'][3]['other']=='Programa local'
  print('OK: múltiplos periféricos, compatibilidade legada, programas SMAK e Elgin, demais configurações, validação e remoção sem perda dos outros dados.')
 finally:srv.shutdown();srv.server_close()
