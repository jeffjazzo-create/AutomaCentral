import tempfile,os,threading,urllib.request,urllib.error,http.cookiejar,json
os.environ['AC_DATA']=tempfile.mkdtemp()
import server as s
import licensing_tools as lc
s.init()
with s.db() as c:
 for k,r in [('clients',{'id':'c','name':'Teste'}),('houses',{'id':'h','name':'Gateway'}),('versions',{'id':'v','name':'ERP','house':'h'}),('machines',{'id':'m','client':'c','house':'h','versionId':'v','expiry':'2026-12-31'}),('systems',{'id':'sy','client':'c','machine':'m','house':'h','version':'v','expiry':'2026-12-31'}),('monthly',{'id':'legacy','client':'c','name':'Plano anterior','status':'Ativo','method':'Boleto','machine':'m','amount':100,'date':'2026-12-25','quantity':2}),('receivables',{'id':'r','client':'c','plan':'legacy','date':'2027-01-25','amount':100,'status':'Pendente','paid':0})]: s.save(c,k,r)
srv=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler);threading.Thread(target=srv.serve_forever,daemon=True).start()
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def api(path,d=None,status=200):
 req=urllib.request.Request('http://127.0.0.1:'+str(srv.server_port)+'/api/'+path,data=None if d is None else json.dumps(d).encode(),headers={'Content-Type':'application/json'})
 try:
  with op.open(req) as r:code,out=r.status,json.loads(r.read())
 except urllib.error.HTTPError as e:code,out=e.code,json.loads(e.read())
 assert code==status,(code,out);return out
api('login',{'login':'central','password':'12345678'})
rule={'house':'h','system':'v','term':'Fixo','months':6,'base':'Data da Renovação','endMonth':True}
api('licensing-rule',rule)
with s.db() as c:
 saved=s.records(c,'licensingrules')[0]
 assert saved['base']=='Data da Renovação' and saved['mode']=='Boleto'
 assert lc.due_date(saved,'2026-12-31','2026-12-20')=='2027-06-30'
 assert lc.due_date({**saved,'base':'Vencimento anterior'},'2027-01-25','2026-12-20')=='2027-07-31'
 assert lc.due_date({**saved,'base':'Data atual','endMonth':False},'2026-12-31','2026-12-20')=='2027-06-20'
 api('licensing-rule',rule,400)
 # Same terminal via direct machine or explicit system must not generate another active boleto.
api('record',{'kind':'contracts','row':{'client':'c','name':'Outro','status':'Ativo','system':'sy','method':'Boleto'}},400)
api('record',{'kind':'monthly','row':{'client':'c','name':'Outro','status':'Ativo'}},400)
api('record',{'kind':'contracts','row':{'client':'c','name':'Suporte separado','status':'Ativo','system':'sy','method':'Pix','contractType':'Contrato de suporte'}})
with s.db() as c:
 assert s.get(c,'monthly','legacy') and s.get(c,'receivables','r')
 assert len(s.records(c,'contracts'))==1
 assert len(s.records(c,'receivables'))==1
 assert len(lc.monitor(c,s.records))==1
 assert lc.monitor(c,s.records)[0]['system']=='v'
srv.shutdown()
print('OK: base de cálculo antiga/nova, regras sem duplicação, contrato único, plano legado preservado, vínculo sistema/terminal.')
