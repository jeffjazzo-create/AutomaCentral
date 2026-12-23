import tempfile,os,threading,urllib.request,urllib.parse,http.cookiejar,json,io
from pypdf import PdfReader
with tempfile.TemporaryDirectory() as d:
 os.environ['AC_DATA']=d
 import server as s,stock_tools as stock
 s.init()
 actor={'login':'central','role':'Administrador'}
 with s.db() as c:
  client=s.save(c,'clients',{'id':'cl','name':'Cliente teste'})
  product=s.save(c,'products',{'id':'p','name':'Impressora','type':'Produto','quantity':10,'price':100,'cost':30})
  tracked=s.save(c,'products',{'id':'sp','name':'Balança','type':'Produto','quantity':0,'serialControl':'Sim','price':200,'cost':50})
  lot=stock.add_lot(c,s.records,s.get,s.save,s.move,actor,{'product':'sp','serial':'SERIE-123','quantity':1,'mode':'Nova entrada'})
 srv=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
 threading.Thread(target=srv.serve_forever,daemon=True).start()
 base=f'http://127.0.0.1:{srv.server_port}'
 op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
 def req(path,data=None):
  r=urllib.request.Request(base+'/api/'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
  with op.open(r) as response:return response.read()
 def api(path,data=None):return json.loads(req(path,data))
 try:
  api('login',{'login':'central','password':'12345678'})
  order=api('record',{'kind':'orders','row':{'name':'PV-TESTE','client':'cl','date':'2026-12-22','status':'Pendente','notes':'entrega','saleDiscount':10,'itemRows':[{'product':'p','qty':2,'unit':100}]}})
  sale=api('convert-order',{'id':order['id']})
  assert api('convert-order',{'id':order['id']})['id']==sale['id']
  assert sale['amount']=='190.00' and sale['notes']=='entrega' and sale['order']==order['id']
  with s.db() as c:assert s.get(c,'products','p')['quantity']==10
  payload={'kind':'sales','id':sale['id'],'paymentMode':'A receber','paymentMethod':'Pix','dueDate':'2026-12-30'}
  result=api('post-document',payload)
  assert result['posted'] and api('post-document',payload)['id']==sale['id']
  with s.db() as c:
   assert s.get(c,'products','p')['quantity']==8
   assert len([r for r in s.records(c,'receivables') if r.get('source')==sale['id']])==1
  osrow=api('record',{'kind':'os','row':{'client':'cl','date':'2026-12-22','status':'Aguardando','attendance':'Interno','equipmentRows':[{'name':'Impressora de cupom','serial':'A-001','defect':'Não imprime'},{'name':'Balança','serial':'B-002','defect':'Sem energia'}],'itemRows':[{'product':'sp','name':'Balança','type':'Peça','qty':1,'unit':200,'serial':'SERIE-123'}]}})
  assert osrow['itemRows'][0]['serial']=='SERIE-123' and osrow['itemRows'][0]['lot']==lot['id']
  q=urllib.parse.urlencode({'id':osrow['id'],'size':'60x40','base':'https://central.exemplo:8093','copies':json.dumps([2,1])})
  pdf=PdfReader(io.BytesIO(req('os-equipment-labels?'+q)))
  assert len(pdf.pages)==3
  assert abs(float(pdf.pages[0].mediabox.width)-60*72/25.4)<0.01
  for i in range(3):
   page=pdf.pages[i].extract_text();assert 'Cliente teste' in page and '22/12/2026' in page and osrow['number'] in page
   assert ('A-001' in page and 'imprime' in page) if i<2 else ('B-002' in page and 'energia' in page)
  try:urllib.request.urlopen(base+'/api/os-equipment-labels?'+q)
  except urllib.error.HTTPError as e:assert e.code==403 or e.code==401
  else:raise AssertionError('Etiqueta sem login')
  print('OK: importação idempotente, desconto, baixa única, financeiro, série do produto e PDF com três etiquetas autenticadas.')
 finally:srv.shutdown();srv.server_close()
