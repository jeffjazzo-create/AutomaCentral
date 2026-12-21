import tempfile,os
os.environ['AC_DATA']=tempfile.mkdtemp()
import server as s, operations64 as o
s.init()
a={'login':'tester'}
with s.db() as c:
 c.execute('BEGIN IMMEDIATE')
 cl=s.save(c,'clients',{'name':'Teste'})
 t=s.save(c,'tickets',{'name':'Chamado','client':cl['id'],'status':'Pendente'})
 r=o.ticket_os(c,s.records,s.get,s.save,a,{'id':t['id']})
 tt=s.get(c,'tickets',t['id'])
 assert tt['status']=='Finalizado em OS' and tt['closed'] and tt['os']==r['id']
 assert r['status']=='Aguardando'
 assert o.ticket_os(c,s.records,s.get,s.save,a,{'id':t['id']})['id']==r['id']
 assert len(s.records(c,'os'))==1
 t2=s.save(c,'tickets',{'name':'Histórico','client':cl['id'],'status':'Pendente'})
 r2=s.save(c,'os',{'name':'OS-antiga','ticket':t2['id'],'client':cl['id']})
 s.save(c,'tickets',{**t2,'os':r2['id']});o.migrate_ticket_os(c,s.records,s.get,s.save)
 assert s.get(c,'tickets',t2['id'])['status']=='Finalizado em OS'
 old=s.save(c,'rmas',{'name':'RMA-000009'})
 x=s.save(c,'rmas',o.rma_number(c,s.records,{'name':'forjado','reference':'forjada'},None))
 y=s.save(c,'rmas',o.rma_number(c,s.records,{},None))
 assert (x['name'],y['name'])==('RMA-000010','RMA-000011')
 assert x['reference']=='REF-RMA-000010'
 assert o.rma_number(c,s.records,{'name':'alterado'},x)['name']==x['name']
 assert o.rma_number(c,s.records,{},old)['reference']==old['name']
print('OK: conversão atômica, idempotência, migração e numeração automática de RMA')
