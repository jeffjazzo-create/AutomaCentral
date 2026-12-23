import tempfile,os,threading,urllib.request,urllib.parse,http.cookiejar,json
with tempfile.TemporaryDirectory() as d:
 os.environ['AC_DATA']=d
 import server as s
 s.init()
 with s.db() as c:
  s.save(c,'clients',{'id':'cl','name':'Cliente teste'})
  s.save(c,'employees',{'id':'emp','name':'Técnico teste'})
  s.save(c,'company',{**s.get(c,'company','company'),'pixKey':'12.345.678/0001-90','pixCity':'','city':'São Paulo','pixName':'','name':'Empresa Teste'})
 srv=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler);threading.Thread(target=srv.serve_forever,daemon=True).start()
 op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
 def req(path,data=None):
  r=urllib.request.Request(f'http://127.0.0.1:{srv.server_port}/api/'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
  with op.open(r) as x:return x.read()
 def api(path,data=None):return json.loads(req(path,data))
 def tlv(v):
  out={}
  while v:
   k=v[:2];n=int(v[2:4]);out[k]=v[4:4+n];v=v[4+n:]
  return out
 try:
  api('login',{'login':'central','password':'12345678'})
  def template(name):return api('check-template',{'name':name,'sections':[{'name':'Teste','items':[{'id':'item-1','name':'Verificar','type':'Conformidade','required':True}]}]})
  a,b=template('Instalação'),template('Manutenção')
  row={'client':'cl','technician':'emp','attendance':'Interno','status':'Aguardando','date':s.commerce.today(),'equipmentRows':[],'itemRows':[{'type':'Serviço','name':'Teste','qty':1,'unit':187.65}],'checklistTemplateIds':[a['id'],b['id'],a['id']]}
  o=api('record',{'kind':'os','row':row})
  api('record',{'kind':'os','row':{**row,'id':o['id']}})
  with s.db() as c:
   runs=s.records(c,'fieldruns');assert len(runs)==2 and {x['template'] for x in runs}=={a['id'],b['id']}
   assert all(x['os']==o['id'] and x['technician']=='emp' for x in runs)
  api('check-run',{'action':'complete','id':runs[0]['id'],'answers':{'item-1':{'value':'Conforme'}}})
  # Invalid new assignment rolls OS creation back.
  try:api('record',{'kind':'os','row':{**row,'checklistTemplateIds':['inexistente']}})
  except urllib.error.HTTPError:pass
  else:raise AssertionError('Modelo inválido aceito')
  with s.db() as c:assert len(s.records(c,'os'))==1
  api('post-document',{'kind':'os','id':o['id'],'paymentMode':'A receber','paymentMethod':'Pix'})
  # Imported payload is overridden by the configured company key.
  with s.db() as c:
   o=s.get(c,'os',o['id']);o['pixPayload']='invalid imported payload for test';s.save(c,'os',o)
  q='pix-qr?kind=os&id='+o['id']
  result=api(q+'&text=1');p=result['payload'];fields=tlv(p)
  assert result['type']=='Estático com valor' and result['amount']=='187.65'
  assert tlv(fields['26'])['01']=='12345678000190' and fields['54']=='187.65' and fields['60']=='SAO PAULO' and fields['59']=='EMPRESA TESTE'
  assert p[-4:]==s.os_tools.crc16(p[:-4].encode())
  assert b'<svg' in req(q)
  print('OK: múltiplos checklists vinculados de forma atômica sem duplicação, conclusão de execução e QR Pix da empresa com valor e CRC corretos.')
 finally:srv.shutdown();srv.server_close()
