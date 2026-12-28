import tempfile,os,threading,urllib.request,http.cookiejar,json,base64,io
from pathlib import Path
from openpyxl import load_workbook
import xml_products
with tempfile.TemporaryDirectory() as d:
 os.environ['AC_DATA']=d
 import server as s
 s.init()
 with s.db() as c:
  s.save(c,'clients',{'id':'cl','name':'Cliente teste'})
  s.save(c,'products',{'id':'p','name':'Fonte','type':'Produto','quantity':10,'price':100})
  s.save(c,'products',{'id':'tracked','name':'Balança','type':'Produto','quantity':0,'serialControl':'Sim'})
 srv=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler);threading.Thread(target=srv.serve_forever,daemon=True).start()
 op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
 def req(path,data=None):
  r=urllib.request.Request(f'http://127.0.0.1:{srv.server_port}/api/'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
  with op.open(r) as x:return x.read()
 def api(path,data=None):return json.loads(req(path,data))
 def denied(path,data):
  try:api(path,data)
  except urllib.error.HTTPError:return
  raise AssertionError('Operação inválida aceita')
 def f(name,xml):return {'name':name,'data':base64.b64encode(xml).decode()}
 try:
  api('login',{'login':'central','password':'12345678'})
  assert api('grid-stock',{'id':'p','expected':'10','quantity':'12.5'})['quantity']==12.5
  denied('grid-stock',{'id':'p','expected':10,'quantity':20})
  denied('grid-stock',{'id':'tracked','expected':0,'quantity':1})
  assert api('grid-stock',{'id':'p','expected':12.5,'quantity':'11'})['quantity']==11
  with s.db() as c:
   assert len(s.records(c,'inventories'))==2 and len(s.records(c,'stockmoves'))==2
  task=api('record',{'kind':'clienttasks','row':{'name':'Configurar balança','client':'cl','status':'A fazer','startDate':'2026-12-27','deadline':'2026-12-30','description':'Teste','checklistRows':[{'text':'Rede','done':False}],'newUpdate':'Criada'}})
  task=api('record',{'kind':'clienttasks','row':{'id':task['id'],'status':'Em andamento','updates':[],'newUpdate':'Em atendimento'}})
  assert task['status']=='Em andamento' and len(task['updates'])==2 and task['updates'][0]['text']=='Criada'
  task2=api('record',{'kind':'clienttasks','row':{'name':'Instalação','clientName':'Avulso','status':'A fazer','startDate':'2026-12-27','deadline':'2026-12-30'}})
  assert task2['clientName']=='Avulso' and not task2['client']
  denied('record',{'kind':'clienttasks','row':{'name':'Inválida','clientName':'Avulso','status':'A fazer','startDate':'2026-12-30','deadline':'2026-12-27'}})
  sample=b'<nfeProc xmlns="http://www.portalfiscal.inf.br/nfe"><NFe><infNFe><emit><CNPJ>00000000000001</CNPJ></emit><det><prod><cProd>0001</cProd><xProd>=TESTE()</xProd><uCom>UN</uCom><vUnCom>19.99</vUnCom><NCM>01234567</NCM><CEST>0123456</CEST><cBenef>SP010360</cBenef></prod><imposto><ICMS><ICMS00><CST>00</CST><pICMS>18.00</pICMS></ICMS00></ICMS><PIS><PISAliq><CST>01</CST><pPIS>1.65</pPIS></PISAliq></PIS><COFINS><COFINSAliq><CST>01</CST><pCOFINS>7.6</pCOFINS></COFINSAliq></COFINS><IBSCBS><CST>200</CST><cClassTrib>200014</cClassTrib></IBSCBS></imposto></det></infNFe></NFe></nfeProc>'
  files=[f('a.xml',sample),f('b.xml',sample),f('c.xml',sample.replace(b'19.99',b'29.99'))]
  p=api('xml-products',{'action':'preview','files':files});assert (p['total'],p['unique'],p['conflicts'])==(3,2,1)
  w=load_workbook(io.BytesIO(req('xml-products',{'action':'export','files':files})))
  sh=w['Produtos'];assert sh.max_column==15 and sh.max_row==3
  assert sh['A2'].value=='0001' and sh['B2'].value=='=TESTE()' and sh['B2'].data_type=='s' and sh['F2'].value=='00' and sh['J2'].value=='01234567'
  assert sh['D2'].value==19.99 and sh['E2'].value==18 and sh['H2'].value=='200' and sh['N2'].value==1.65
  denied('xml-products',{'action':'preview','files':[f('bad.xml',b'<!DOCTYPE x><x/>')]})
  paths=list(Path('../../upload').glob('*.xml'))
  if paths:
   result=xml_products.extract([f(p.name,p.read_bytes()) for p in paths]);print('XMLs do usuário:',result['files'],'arquivos,',result['total'],'itens,',len(result['rows']),'registros únicos,',result['conflicts'],'divergências')
   assert len(result['rows'])>0 and any(r[7]=='200' for r in result['rows'])
  print('OK: estoque auditado e protegido, Kanban independente com histórico, extração XML e Excel com campos fiscais e zeros preservados.')
 finally:srv.shutdown();srv.server_close()
