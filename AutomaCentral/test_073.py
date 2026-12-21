import tempfile,os,threading,urllib.request,urllib.error,http.cookiejar,json
os.environ['AC_DATA']=tempfile.mkdtemp()
import server as s
s.init()
with s.db() as db:
 for k,r in [('clients',{'id':'a','name':'Alfa'}),('clients',{'id':'b','name':'Beta'}),('machines',{'id':'m','client':'a','name':'PDV','house':'h','versionId':'v'}),('machines',{'id':'other','client':'b','name':'PDV B'}),('systems',{'id':'sy','client':'a','house':'h','version':'v'}),('contracts',{'id':'legacy','client':'a','name':'Contrato legado','machine':'m','status':'Ativo','method':'Pix'})]:s.save(db,k,r)
srv=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
threading.Thread(target=srv.serve_forever,daemon=True).start()
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def api(path,d=None,want=200):
 req=urllib.request.Request('http://127.0.0.1:'+str(srv.server_port)+'/api/'+path,data=None if d is None else json.dumps(d).encode(),headers={'Content-Type':'application/json'})
 try:
  with op.open(req) as r:code,out=r.status,json.loads(r.read())
 except urllib.error.HTTPError as e:code,out=e.code,json.loads(e.read())
 assert code==want,(code,out)
 return out
api('login',{'login':'central','password':'12345678'})
def save(name,system='',machine='',want=200):
 return api('record',{'kind':'contracts','row':{'client':'a','name':name,'status':'Ativo','method':'Pix','system':system,'machine':machine}},want)
r=save('Terminal',machine='m');assert r['machine']=='m' and not r.get('system')
r=save('Sistema',system='sy');assert r['system']=='sy' and not r.get('machine')
save('Outro cliente',machine='other',want=400)
save('Ambos',system='sy',machine='m',want=400)
with s.db() as db:assert s.get(db,'contracts','legacy')['machine']=='m'
srv.shutdown()
print('OK: gravação dos dois vínculos, proteção entre clientes e preservação do contrato anterior.')
