import tempfile,os,threading,urllib.request,urllib.error,http.cookiejar,json
os.environ['AC_DATA']=tempfile.mkdtemp()
import server as s
s.init()
with s.db() as c:
 for k,r in [
 ('clients',{'id':'c1','name':'Cliente Teste','certificate':{'expires':'2027-01-22'}}),
 ('houses',{'id':'h1','name':'Mobility'}),('houses',{'id':'h2','name':'Gateway'}),
 ('versions',{'id':'v1','name':'POS','house':'h1'}),('versions',{'id':'v2','name':'ERP','house':'h2'}),
 ('machines',{'id':'m1','client':'c1','house':'h1','versionId':'v1','terminal':'001','expiry':'2026-12-31','license':'old'}),
 ('systems',{'id':'s1','client':'c1','machine':'m1','house':'h1','version':'v1','expiry':'2026-12-31','license':'old'}),
 ('systems',{'id':'s2','client':'c1','house':'h2','version':'v2','expiry':'2026-12-31'}),
 ('certissued',{'id':'ce','client':'c1','expiry':'2027-01-22','status':'Emitido'}),
 ('contracts',{'id':'p1','client':'c1','name':'2561','system':'s2','status':'Ativo','method':'Boleto','amount':140,'quantity':2,'date':'2026-12-25'}),
 ('receivables',{'id':'r1','client':'c1','plan':'p1','planIndex':1,'name':'2561.1','date':'2026-12-25','amount':140,'status':'Pago','paid':140}),
 ('receivables',{'id':'r2','client':'c1','plan':'p1','planIndex':2,'name':'2561.2','date':'2027-01-25','amount':140,'status':'Pendente','paid':0,'method':'Boleto'}),
 ('receivables',{'id':'r3','client':'c1','name':'Avulso','date':'2027-01-25','amount':20,'status':'Pendente','paid':0}),
 ('receivables',{'id':'r4','client':'c1','name':'Avulso 2','date':'2027-01-25','amount':30,'status':'Pendente','paid':0})]:s.save(c,k,r)
srv=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler);threading.Thread(target=srv.serve_forever,daemon=True).start()
base='http://127.0.0.1:'+str(srv.server_port)
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def api(path,d=None,status=200):
 req=urllib.request.Request(base+'/api/'+path,data=None if d is None else json.dumps(d).encode(),headers={'Content-Type':'application/json'})
 try:
  with op.open(req,timeout=10) as r:code,out=r.status,json.loads(r.read())
 except urllib.error.HTTPError as e:code,out=e.code,json.loads(e.read())
 assert code==status,(path,code,out);return out
api('login',{'login':'central','password':'12345678'})
res=api('licensing-monitor');assert len(res)==3,res
assert next(i for i in res if i['house']=='h2')['expiry']=='2027-01-25'
api('licensing-rule',{'house':'h1','system':'v1','mode':'Data','term':'Fixo','months':6,'base':'Vencimento anterior','endMonth':True})
with s.db() as c: row=s.get(c,'systems','s1'); p=s.get(c,'contracts','p1')
api('licensing-key',{'id':'systems:s1','key':'new','expiry':'2027-06-30','expected':row['updated']})
with s.db() as c:
 assert s.get(c,'machines','m1')['license']=='new'
 assert s.get(c,'systems','s1')['expiry']=='2027-06-30'
d={'kind':'contracts','id':'p1','expected':p['updated'],'action':'manage','document':'2561','amount':'150','quantity':2,'date':'2026-12-25','interval':'monthly','selected':['r1'],'applyValue':True}
api('billing-cycle',d,400);d['selected']=['r2'];assert api('billing-cycle',d)['count']==1
with s.db() as c:
 assert s.get(c,'receivables','r1')['amount']==140
 assert s.get(c,'receivables','r2')['amount']=='150.00'
 p=s.get(c,'contracts','p1')
d={'kind':'contracts','id':'p1','expected':p['updated'],'action':'renew','document':'2561','amount':'170','quantity':2,'date':'2027-02-25','interval':'monthly'}
assert api('billing-cycle',d)['count']==2
api('billing-cycle',d,400)
with s.db() as c:
 rr=[r for r in s.records(c,'receivables') if r.get('plan')=='p1'];assert len(rr)==4
 assert {r['date'] for r in rr}=={'2026-12-25','2027-01-25','2027-02-25','2027-03-25'}
 assert s.get(c,'receivables','r1')['status']=='Pago'
api('billing-action',{'client':'c1','ids':['r1'],'action':'cancel'},400)
api('billing-action',{'client':'c1','ids':['r3','r4'],'action':'receive','method':'Pix'})
with s.db() as c:
 assert all(s.get(c,'receivables',i)['status']=='Pago' for i in ('r3','r4'))
 assert len([r for r in s.records(c,'cashmoves') if r.get('source') in ('r3','r4')])==2
assert next(i for i in api('licensing-monitor') if i['house']=='h2')['expiry']=='2027-03-25'
assert op.open(base+'/operations71.js').status==200
srv.shutdown()
print('OK: monitor sem duplicidade, certificado, regra, chave, proteção de títulos, edição seletiva, renovação sem duplicar, recebimento em lote.')
