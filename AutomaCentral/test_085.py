import tempfile,os,threading,urllib.request,http.cookiejar,json
with tempfile.TemporaryDirectory() as d:
 os.environ['AC_DATA']=d
 import server as s
 s.init()
 with s.db() as c:
  s.save(c,'clients',{'id':'cl','name':'Cliente teste'})
  s.save(c,'products',{'id':'p','name':'Peça','type':'Produto','quantity':10,'price':100,'cost':30})
 srv=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler);threading.Thread(target=srv.serve_forever,daemon=True).start()
 op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
 def api(path,data=None):
  req=urllib.request.Request(f'http://127.0.0.1:{srv.server_port}/api/'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
  with op.open(req) as r:return json.load(r)
 def denied(path,data=None):
  try:api(path,data)
  except urllib.error.HTTPError as e:assert e.code in (400,403,500),e;return
  raise AssertionError('Operação indevidamente autorizada: '+path)
 def make():
  return api('record',{'kind':'os','row':{'client':'cl','date':s.commerce.today(),'status':'Aguardando','attendance':'Interno','equipmentRows':[],'itemRows':[{'product':'p','name':'Peça','type':'Peça','qty':2,'unit':100}]}})
 def act(k,r,a):return api('service-action',{'kind':k,'id':r['id'],'action':a})
 try:
  api('login',{'login':'central','password':'12345678'})
  o=make();v=api('record',{'kind':'visits','row':{'client':'cl','name':'Visita','status':'Agendada','os':o['id']}})
  denied('service-action',{'kind':'os','id':o['id'],'action':'cancel'})
  assert act('visits',v,'cancel')['status']=='Cancelada';assert act('visits',v,'delete')['ok']
  assert act('os',o,'cancel')['status']=='Cancelado'
  denied('post-document',{'kind':'os','id':o['id'],'paymentMode':'Sem pagamento'})
  denied('record',{'kind':'os','row':{'id':o['id'],'status':'Aguardando'}})
  assert act('os',o,'delete')['ok']
  o=make();final=api('post-document',{'kind':'os','id':o['id'],'paymentMode':'Sem pagamento'})
  assert final['posted'] and final['paymentMethod']=='Sem pagamento' and final['amount']=='200.00'
  api('post-document',{'kind':'os','id':o['id'],'paymentMode':'Sem pagamento'})
  denied('service-action',{'kind':'os','id':o['id'],'action':'delete'})
  denied('service-action',{'kind':'os','id':o['id'],'action':'cancel'})
  denied('pix-qr?kind=os&id='+o['id'])
  with s.db() as c:
   assert s.get(c,'products','p')['quantity']==8
   assert not s.records(c,'receivables') and not s.records(c,'cashmoves') and not s.records(c,'payments')
   report=s.fin.report(c,s.records,s.get,s.commerce.today(),s.commerce.today())
   assert report['dre']['Receita operacional']==0 and report['dre']['Custo direto']==6000
  o=make();api('post-document',{'kind':'os','id':o['id'],'paymentMode':'A receber','paymentMethod':'Pix'})
  with s.db() as c:assert len(s.records(c,'receivables'))==1 and s.get(c,'products','p')['quantity']==6
  print('OK cancelamento/exclusão de OS e visita, proteção contra reabertura e duplicação, sem pagamento baixa estoque sem receita, faturamento convencional preservado.')
 finally:srv.shutdown();srv.server_close()
