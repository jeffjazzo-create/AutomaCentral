import os,tempfile,threading,json,urllib.request,urllib.error,http.cookiejar
os.environ['AC_DATA']=tempfile.mkdtemp()
import server as s
s.init()
with s.db() as c:
 for k,r in [
 ('clients',{'id':'a','name':'Alfa','cnpj':'12.345.678/0001-90'}),('clients',{'id':'b','name':'Filial','cnpj':'12.345.678/0002-71'}),
 ('clients',{'id':'c','name':'Sem CNPJ'}),
 ('houses',{'id':'h','name':'Mobility'}),('versions',{'id':'v','house':'h','name':'ERP','licenseScope':'CNPJ'}),
 ('versions',{'id':'t','house':'h','name':'POS','licenseScope':'Terminal'}),
 ('machines',{'id':'m','client':'b','house':'h','versionId':'v','expiry':'2027-01-02','license':'legacy'}),
 ('machines',{'id':'m2','client':'b','house':'h','versionId':'v','expiry':'2027-01-03','license':'legacy2'}),
 ]:s.save(c,k,r)
srv=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler);threading.Thread(target=srv.serve_forever,daemon=True).start()
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def api(path,d=None,status=200):
 req=urllib.request.Request('http://127.0.0.1:'+str(srv.server_port)+'/api/'+path,data=None if d is None else json.dumps(d).encode(),headers={'Content-Type':'application/json'})
 try:
  with op.open(req) as r:code,out=r.status,json.loads(r.read())
 except urllib.error.HTTPError as e:code,out=e.code,json.loads(e.read())
 assert code==status,(path,code,out)
 return out
api('login',{'login':'central','password':'12345678'})
def lic(cid,vid='v',want=200,**kw):
 return api('cnpj-license',{'client':cid,'system':vid,'key':'key-1','expiry':'2027-09-01',**kw},want)
lic('c',want=400);lic('a','t',want=400)
# Standalone license before terminal exists.
r=lic('a');lid=r['id'];assert r['cnpj']=='12345678000190'
items=api('licensing-monitor');a=next(i for i in items if i['id']==lid)
assert a['kind']=='cnpjlicenses' and a['expiry']=='2027-09-01' and a['centralized']
assert '0 terminal' in a['terminal']
# One license linked directly to contract without terminal.
p=api('record',{'kind':'contracts','row':{'client':'a','links':['l:'+lid],'status':'Ativo','method':'Boleto'}})
assert p['links']==['l:'+lid]
api('record',{'kind':'contracts','row':{'client':'b','links':['l:'+lid],'status':'Ativo'}},400)
# New terminal inherits license without copied fields.
m=api('record',{'kind':'machines','row':{'name':'Novo terminal','client':'a','house':'h','versionId':'v'}})
assert not m.get('license') and not m.get('expiry')
api('record',{'kind':'machines','row':{'id':m['id'],'license':'manual','expiry':'2027-01-01'}},400)
a=next(i for i in api('licensing-monitor') if i['id']==lid)
assert '1 terminal' in a['terminal'] and a['expiry']=='2027-09-01'
api('record',{'kind':'contracts','row':{'client':'a','links':['m:'+m['id']],'status':'Ativo','method':'Boleto'}},400)
# Existing branch divergent data requires confirmation, preserves history without copying.
lic('b',want=400)
b=lic('b',confirmGroup=True,key='central-b')
assert b['id']!=lid
# Renewal reads central key's date and writes only canonical row.
a=next(i for i in api('licensing-monitor') if i['id']==lid)
api('licensing-key',{'id':lid,'expected':r['updated'],'groupToken':a['groupToken'],'key':'renewed','expiry':'2028-01-01'})
with s.db() as c:
 assert len(s.records(c,'cnpjlicenses'))==2
 assert s.get(c,'cnpjlicenses',lid)['license']=='renewed'
 assert s.get(c,'cnpjlicenses',b['id'])['license']=='central-b'
 assert not s.get(c,'machines',m['id']).get('license')
 assert s.get(c,'machines','m')['license']=='legacy'
 assert s.get(c,'machines','m2')['license']=='legacy2'
lic('a',want=400,expected=r['updated'])
srv.shutdown()
print('OK: licença CNPJ sem terminal, vínculo direto, herança em novos terminais, renovação única, isolamento de filiais, proteção de dados anteriores.')
