import tempfile,os,threading,urllib.request,urllib.error,http.cookiejar,json
os.environ['AC_DATA']=tempfile.mkdtemp()
import server as s
s.init()
with s.db() as c:
 for k,r in [('clients',{'id':'c1','name':'Alfa'}),('tickets',{'id':'t1','name':'Teste','client':'c1','status':'Pendente'}),('products',{'id':'p1','name':'Ribbon','type':'Produto','quantity':0}),('suppliers',{'id':'f1','name':'Fornecedor'})]:s.save(c,k,r)
srv=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler);threading.Thread(target=srv.serve_forever,daemon=True).start()
base='http://127.0.0.1:'+str(srv.server_port)
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def api(path,d=None):
 req=urllib.request.Request(base+path,data=None if d is None else json.dumps(d).encode(),headers={'Content-Type':'application/json'})
 try:
  with op.open(req,timeout=10) as r:return r.status,json.loads(r.read())
 except urllib.error.HTTPError as e:return e.code,json.loads(e.read())
assert api('/api/login',{'login':'central','password':'12345678'})[0]==200
status,osr=api('/api/ticket-os',{'id':'t1'});assert status==200,(status,osr)
status,state=api('/api/state');assert status==200 and state['data']['tickets'][0]['status']=='Finalizado em OS'
assert api('/api/record',{'kind':'tickets','row':{'id':'t1','status':'Pendente'}})[0]==400
assert api('/api/record',{'kind':'tickets','row':{'name':'Novo','status':'Finalizado em OS','client':'c1'}})[0]==400
status,r=api('/api/record',{'kind':'rmas','row':{'product':'p1','supplier':'f1','status':'Solicitado','name':'manual','reference':'manual'}});assert status==200,(status,r)
assert r['name']=='RMA-000001' and r['reference']=='REF-RMA-000001'
status,r2=api('/api/record',{'kind':'rmas','row':{'id':r['id'],'name':'forjar','reference':'forjar','supplierReference':'FORN-123'}})
assert status==200 and r2['name']==r['name'] and r2['reference']==r['reference'] and r2['supplierReference']=='FORN-123'
for script in ('/carteira70.js','/operations70.js'):
 assert op.open(base+script).status==200
srv.shutdown()
print('OK: autenticação, API, proteção de status e protocolo, entrega dos scripts')
