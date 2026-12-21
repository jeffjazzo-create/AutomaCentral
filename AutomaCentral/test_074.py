import tempfile,os,threading,json,urllib.request,urllib.error,http.cookiejar
os.environ['AC_DATA']=tempfile.mkdtemp()
import server as s
s.init()
fixtures=[
 ('clients',{'id':'a','name':'Alfa'}),('clients',{'id':'b','name':'Beta'}),
 ('houses',{'id':'h','name':'Mobility'}),('houses',{'id':'h2','name':'Gateway'}),
 ('versions',{'id':'v','name':'POS','house':'h'}),('versions',{'id':'v2','name':'ERP','house':'h2'}),
 ('machines',{'id':'m1','client':'a','terminal':'PDV 1','house':'h','versionId':'v','expiry':'2027-01-20','license':'old'}),
 ('machines',{'id':'m2','client':'a','terminal':'PDV 2','house':'h2','versionId':'v2','expiry':'2027-02-20'}),
 ('systems',{'id':'s1','client':'a','machine':'m1','house':'h','version':'v','expiry':'2027-01-20','license':'old'}),
 ('systems',{'id':'s2','client':'a','house':'h2','version':'v2','expiry':'2027-03-20'}),
 ('systems',{'id':'foreign','client':'b','house':'h2','version':'v2'}),
 ('contracts',{'id':'old','client':'a','name':'Legado','system':'s2','status':'Ativo','method':'Pix'}),
]
with s.db() as c:
 for k,r in fixtures:s.save(c,k,r)
server=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def api(path,d=None,status=200):
 req=urllib.request.Request('http://127.0.0.1:'+str(server.server_port)+'/api/'+path,data=None if d is None else json.dumps(d).encode(),headers={'Content-Type':'application/json'})
 try:
  with op.open(req) as r:code,out=r.status,json.loads(r.read())
 except urllib.error.HTTPError as e:code,out=e.code,json.loads(e.read())
 assert code==status,(path,code,out)
 return out
api('login',{'login':'central','password':'12345678'})
def create(name,links,want=200,**extra):
 return api('record',{'kind':'contracts','row':{'client':'a','name':name,'status':'Ativo','method':'Boleto','links':links,**extra}},want)
create('Foreign',['s:foreign'],400)
create('Duplicado',['s:s1','m:m1'],400)
create('Repetido',['s:s1','s:s1'],400)
r=create('Pacote',json.dumps(['s:s1','s:s2','m:m2']),amount=240,quantity=2,date='2027-01-25',generateFinance=True)
assert r['links']==['s:s1','s:s2','m:m2'] and r['generatedCount']==2
create('Sobreposição',['m:m1'],400)
create('Sobreposição2',['s:s2'],400)
with s.db() as c:
 bills=[b for b in s.records(c,'receivables') if b.get('plan')==r['id']]
 assert len(bills)==2 and sum(x['amount'] for x in bills)==480
 before={b['id']:b['date'] for b in bills}
 assert s.get(c,'contracts','old')['system']=='s2'
 sy=s.get(c,'systems','s1')
items=api('licensing-monitor');by={x['id']:x for x in items}
assert len(by)==3 and all(x['sharedContract'] and x['plan']==r['id'] and x['monthly']=='' for x in items)
assert by['systems:s1']['expiry']=='2027-01-20' and by['systems:s2']['expiry']=='2027-03-20' and by['machines:m2']['expiry']=='2027-02-20'
api('licensing-rule',{'house':'h','system':'v','mode':'Data','term':'Manual','base':'Vencimento anterior','syncBoleto':True})
api('licensing-key',{'id':'systems:s1','expected':sy['updated'],'key':'new','expiry':'2027-09-01'})
with s.db() as c:
 assert s.get(c,'systems','s1')['expiry']=='2027-09-01' and s.get(c,'machines','m1')['expiry']=='2027-09-01'
 assert s.get(c,'systems','s2')['expiry']=='2027-03-20' and s.get(c,'machines','m2')['expiry']=='2027-02-20'
 assert {b['id']:b['date'] for b in s.records(c,'receivables') if b.get('plan')==r['id']}==before
# Edit links without changing past invoices.
r2=api('record',{'kind':'contracts','row':{'id':r['id'],'links':['s:s1','m:m2']}})
assert r2['links']==['s:s1','m:m2']
with s.db() as c:assert len([b for b in s.records(c,'receivables') if b.get('plan')==r['id']])==2
server.shutdown()
print('OK: multi-vínculo, mensalidade única, escopo por terminal, renovação individual, proteção do boleto compartilhado e dados legados.')
