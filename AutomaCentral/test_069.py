import os,tempfile
os.environ['AC_DATA']=tempfile.mkdtemp()
import server as s, stock_tools as st, warehouse_tools as wh, commercial_tools as co, return_tools as ret, finance_tools as fin
from datetime import date,timedelta
a={'login':'teste','role':'Administrador'}
s.init()
with s.db() as c:
 p=s.save(c,'products',{'name':'Ribbon','quantity':10,'type':'Produto','cost':'5','price':'10'})
 w=s.save(c,'warehouses',{'name':'Loja'})
 def lot(n,expiry,mode='Identificar saldo existente'):
  return st.add_lot(c,s.records,s.get,s.save,s.move,a,{'product':p['id'],'lot':'L'+str(n),'quantity':n,'expiry':expiry,'mode':mode})
 t=date.fromisoformat(co.today())
 x=lot(4,(t+timedelta(days=30)).isoformat());y=lot(6,(t+timedelta(days=10)).isoformat())
 assert s.get(c,'products',p['id'])['quantity']==10
 r=wh.transfer(c,s.records,s.get,s.save,a,{'product':p['id'],'source':'principal','destination':w['id'],'quantity':3})
 assert r['allocations'][0]['lot']==y['id']
 assert wh.balance(c,s.records,s.get(c,'products',p['id']),w['id'])==3
 assert wh.balance(c,s.records,s.get(c,'products',p['id']),'principal')==7
 assert s.get(c,'products',p['id'])['quantity']==10
 sale=co.items(c,s.get,{'name':'VD-TESTE','itemRows':[{'product':p['id'],'qty':2,'unit':10}],'saleDiscount':2,'warehouse':w['id'],'paymentMethod':'Pix','paymentMode':'Recebido agora'})
 sale=s.save(c,'sales',sale)
 def mv(c,p,q,r,source,a,chosen=None):return s.move(c,p,q,r,source,a,chosen,w['id'])
 sale=co.post(c,s.records,s.get,s.save,mv,a,'sales',sale)
 assert sale['itemRows'][0]['lotAllocations'][0]['lot']==r['allocations'][0]['destinationLot']
 assert s.get(c,'products',p['id'])['quantity']==8
 d={'sale':sale['id'],'request':'test-return-1','line':0,'allocation':0,'quantity':1,'condition':'Reintegrar','type':'Troca','reason':'teste','method':'Pix'}
 re=ret.process(c,s.records,s.get,s.save,s.move,a,d)
 assert re['refund']=='9.00' and re['replacementSale']
 assert s.get(c,'products',p['id'])['quantity']==9
 assert wh.balance(c,s.records,s.get(c,'products',p['id']),w['id'])==2
 assert ret.process(c,s.records,s.get,s.save,s.move,a,d)['id']==re['id']
 try:ret.process(c,s.records,s.get,s.save,s.move,a,{**d,'request':'test-return-2','quantity':2})
 except ValueError:pass
 else:raise AssertionError('Excesso de devolução')
 try:st.add_lot(c,s.records,s.get,s.save,s.move,a,{'product':p['id'],'lot':'DUP','quantity':1,'warehouse':w['id'],'mode':'Identificar saldo existente'})
 except ValueError:pass
 else:raise AssertionError('Duplicação de saldo')
 print('OK: identificação de saldo, FEFO, transferência, venda, troca, estorno parcial, idempotência e proteção contra excesso')
 print(fin.report(c,s.records,s.get,co.today(),co.today()).keys())
