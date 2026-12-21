import tempfile,os,threading,json,urllib.request,urllib.error,http.cookiejar
os.environ['AC_DATA']=tempfile.mkdtemp()
import server as s
s.init()
fixtures=[
 ('clients',{'id':'a','name':'Alfa','cnpj':'12.345.678/0001-90'}),
 ('clients',{'id':'a2','name':'Alfa duplicado','cnpj':'12345678000190'}),
 ('clients',{'id':'b','name':'Beta','cnpj':'12345678000271'}),
 ('clients',{'id':'c','name':'Sem CNPJ'}),
 ('houses',{'id':'h','name':'Mobility'}),('houses',{'id':'h2','name':'Outra'}),
 ('versions',{'id':'v','name':'ERP','house':'h'}),('versions',{'id':'vt','name':'PDV','house':'h'}),('versions',{'id':'other','name':'Outro','house':'h2'}),
 ('machines',{'id':'m1','client':'a','terminal':'1','house':'h','versionId':'v','expiry':'2027-01-20','license':'old'}),
 ('machines',{'id':'m2','client':'a','terminal':'2','house':'h','versionId':'v','expiry':'2027-02-20','license':'different'}),
 ('systems',{'id':'s1','client':'a','machine':'m1','house':'h','version':'v','expiry':'2027-01-20','license':'old'}),
 ('systems',{'id':'s2','client':'a2','house':'h','version':'v','expiry':'2027-01-20','license':'old'}),
 ('systems',{'id':'s3','client':'b','house':'h','version':'v','expiry':'2027-04-20','license':'beta'}),
 ('systems',{'id':'s4','client':'a','house':'h','version':'vt','expiry':'2027-03-20'}),
 ('systems',{'id':'s5','client':'c','house':'h','version':'v','expiry':'2027-03-20'}),
 ('contracts',{'id':'legacy','client':'a','name':'CTR-000040','status':'Ativo','method':'Pix'}),
]
with s.db() as c:
 for k,r in fixtures:s.save(c,k,r)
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
def save(k,r,want=200):return api('record',{'kind':k,'row':r},want)
assert len(api('licensing-monitor'))==6
save('houses',{'id':'h','licenseScopes':json.dumps({'v':'CNPJ','vt':'Terminal'})})
save('houses',{'id':'h','licenseScopes':{'other':'CNPJ'}},400)
save('versions',{'id':'v','licenseScope':'invalid'},400)
items=api('licensing-monitor')
assert len(items)==4,items
group=next(x for x in items if x['id'].endswith('12345678000190'))
assert group['licenseScope']=='CNPJ' and group['groupConflict'] and len(group['licenseRecords'])==4
assert group['licenseExpiry']=='2027-01-20'
assert next(x for x in items if x['record']=='s4')['licenseScope']=='Terminal'
assert next(x for x in items if x['record']=='s5')['cnpjMissing']
d={'id':group['id'],'expected':next(x['updated'] for x in group['licenseRecords'] if x['id']==group['record']),'groupToken':group['groupToken'],'key':'unified','expiry':'2027-09-20'}
api('licensing-key',d,400)
api('licensing-key',{**d,'confirmGroup':True})
with s.db() as c:
 assert s.get(c,'cnpjlicenses',group['id'])['license']=='unified'
 for kind,i in [('machines','m1'),('machines','m2'),('systems','s1'),('systems','s2')]:assert s.get(c,kind,i)['license']!='unified'
 assert s.get(c,'systems','s3')['license']=='beta'
 assert s.get(c,'systems','s4')['expiry']=='2027-03-20'
def contract(cid,links,want=200,**extra):
 return save('contracts',{'client':cid,'links':links,'status':'Ativo','method':'Boleto',**extra},want)
contract('a',['s:s1','m:m2'],400)
r=contract('a',['s:s1','s:s4'],name='forjado',amount=160,quantity=2,date='2027-01-25',generateFinance=True)
assert r['name']=='CTR-000041' and r['number']==r['name'] and r['generatedCount']==2
contract('a2',['s:s2'],400)
r2=contract('b',['s:s3']);assert r2['name']=='CTR-000042'
r3=save('contracts',{'id':'legacy','name':'change'});assert r3['name']=='CTR-000040'
assert save('contracts',{'id':r['id'],'name':'change'})['name']==r['name']
with s.db() as c:assert len([b for b in s.records(c,'receivables') if b.get('plan')==r['id']])==2
srv.shutdown()
print('OK: escopo por CNPJ e terminal, renovação de grupo, CNPJ ausente, configuração por software house, sequência automática e bloqueio de boleto duplicado.')
