"""Warehouse sub-balances. Principal is the residual of the existing global balance."""
from decimal import Decimal
import uuid
from commercial_tools import today
MAIN='principal'
def D(x):return Decimal(str(x or 0))
def location(l):return l.get('warehouse') or MAIN
def valid(c,get,w):
    w=w or MAIN
    if w!=MAIN and not get(c,'warehouses',w):raise ValueError('Depósito inexistente')
    return w
def balance(c,records,p,w):
    rows=[x for x in records(c,'warehousebalances') if x['product']==p['id']]
    if w==MAIN:return D(p.get('quantity'))-sum((D(x['quantity']) for x in rows),D(0))
    return sum((D(x['quantity']) for x in rows if x['warehouse']==w),D(0))
def adjust(c,get,save,p,w,n):
    if w==MAIN:return
    key=w+':'+p
    x=get(c,'warehousebalances',key) or {'id':key,'product':p,'warehouse':w,'quantity':'0'}
    x['quantity']=str(D(x['quantity'])+D(n))
    if D(x['quantity'])<0:raise ValueError('Saldo insuficiente no depósito')
    save(c,'warehousebalances',x)
def transfer(c,records,get,save,a,d):
    import stock_tools as stock
    p=get(c,'products',d.get('product'));src=valid(c,get,d.get('source'));dst=valid(c,get,d.get('destination'))
    if not p or p.get('type')=='Serviço' or src==dst:raise ValueError('Produto e depósitos distintos obrigatórios')
    n=stock.qty(d.get('quantity'));chosen=d.get('lot') or None
    if p.get('serialControl')=='Sim' and (not chosen or n!=1):raise ValueError('Identifique a série individual')
    r=save(c,'stocktransfers',{'name':str(uuid.uuid4())[:8].upper(),'product':p['id'],'source':src,'destination':dst,'quantity':str(n),'date':today(),'operator':a['login']})
    alloc=stock.consume(c,records,get,save,p['id'],n,r['id'],a,chosen,src)
    for x in alloc:
        if not x['lot']:continue
        old=get(c,'stocklots',x['lot'])
        if old.get('serial'):
            target={**old,'warehouse':dst,'quantity':x['quantity']}
        else:
            target={**old,'id':None,'warehouse':dst,'quantity':x['quantity'],'initial':x['quantity'],'originLot':old.get('originLot') or old['id'],'labelCode':'LT-'+uuid.uuid4().hex[:16].upper()}
        target=save(c,'stocklots',target);x['destinationLot']=target['id']
        save(c,'lotmoves',{'product':p['id'],'lot':target['id'],'quantity':x['quantity'],'source':r['id'],'date':today(),'operator':a['login'],'location':dst})
    adjust(c,get,save,p['id'],src,-n);adjust(c,get,save,p['id'],dst,n)
    r['allocations']=alloc;return save(c,'stocktransfers',r)
