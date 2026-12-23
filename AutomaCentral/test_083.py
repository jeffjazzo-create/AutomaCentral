import tempfile,os,threading,urllib.request,http.cookiejar,json
with tempfile.TemporaryDirectory() as d:
 os.environ['AC_DATA']=d
 import server as s
 s.init()
 with s.db() as c:
  s.save(c,'clients',{'id':'cl','name':'Cliente teste','cnpj':'12345678000100','address':'Avenida Tucuruvi, 100','city':'São Paulo','state':'SP','cep':'02305002','lat':-23.55,'lon':-46.63})
  s.save(c,'houses',{'id':'h','name':'House'})
  for v,mode,scope,price in [('v1','Fixo','Terminal','80'),('v2','Alterável','CNPJ','120')]:
   s.save(c,'versions',{'id':v,'name':v,'house':'h','priceMode':mode,'licenseScope':scope,'licensePrice':price})
  for mid,v in [('m1','v1'),('m2','v1'),('m3','v2'),('m4','v2')]:
   s.save(c,'machines',{'id':mid,'client':'cl','name':mid,'house':'h','versionId':v})
 srv=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
 threading.Thread(target=srv.serve_forever,daemon=True).start()
 op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
 def api(path,data=None):
  req=urllib.request.Request(f'http://127.0.0.1:{srv.server_port}/api/'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
  with op.open(req) as r:return json.load(r)
 def save(kind,**row):return api('record',{'kind':kind,'row':row})
 def reject(fn):
  try:fn()
  except urllib.error.HTTPError as e:assert e.code==400,(e.code,e.read())
  else:raise AssertionError('Aceitou dados inválidos')
 try:
  api('login',{'login':'central','password':'12345678'})
  a=save('softwares',name='Concentrador',house='h',release='1.0')
  b=save('softwares',name='Painel',release='2')
  m=save('machines',id='m1',softwareIds=[a['id'],b['id']],printers=[{'printer':'Elgin','printerName':'Cupom 01','printerShare':r'\\PDV1\Cupom'}])
  assert len(m['softwareIds'])==2 and m['printers'][0]['printerShare']==r'\\PDV1\Cupom'
  reject(lambda:api('record',{'kind':'softwares','action':'delete','row':{'id':a['id']}}))
  reject(lambda:save('machines',id='m1',softwareIds=['fake']))
  reject(lambda:save('versions',id='v1',priceMode='Fixo',licensePrice=''))
  links=['m:m1','m:m2','m:m3']
  values={'m:m1':'80','m:m2':'80','m:m3':'105'}
  base=dict(client='cl',contractType='Licença',status='Ativo',date='2026-12-23',quantity=1,method='Pix',links=links)
  reject(lambda:save('contracts',**base,licensePrices={**values,'m:m1':'75'}))
  reject(lambda:save('contracts',**{**base,'links':links+['m:m4']},licensePrices={**values,'m:m4':'105'}))
  r=save('contracts',**base,licensePrices=values,amount='1')
  assert r['amount']=='265.00' and len(r['licensePrices'])==3
  # Existing contracts stay unchanged if catalog tariff changes.
  save('versions',id='v1',priceMode='Fixo',licensePrice='90')
  r=save('contracts',id=r['id'],notes='Anotação')
  assert r['amount']=='265.00'
  reject(lambda:save('contracts',id=r['id'],amount='1'))
  state=api('state')['data'];c=next(x for x in state['clients'] if x['id']=='cl');assert not c['geoVerified']
  save('clients',id='cl',lat='-23.48',lon='-46.60',geoSource='manual')
  c=next(x for x in api('state')['data']['clients'] if x['id']=='cl');assert c['geoVerified']
  save('clients',id='cl',address='Avenida Tucuruvi, 120')
  c=next(x for x in api('state')['data']['clients'] if x['id']=='cl');assert not c['geoVerified']
  print('OK: software independente, múltiplos vínculos, impressora compartilhada, valor fixo e negociável por licença, CNPJ único, contrato antigo preservado e localização confirmada invalidada ao mudar endereço.')
 finally:srv.shutdown();srv.server_close()
