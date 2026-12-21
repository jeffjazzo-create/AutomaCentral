"""FIFO lot and unique serial stock positions, warehouse and assigned kits."""
import uuid
import warehouse_tools as wh
from decimal import Decimal
from commercial_tools import today
from os_tools import dec

def qty(v):
    n=dec(v,'Quantidade','10000000')
    if n<=0:raise ValueError('Quantidade positiva obrigatória')
    return n
def lots(c,records,product,warehouse=None):
    return sorted((r for r in records(c,'stocklots') if r.get('product')==product and (warehouse is None or wh.location(r)==warehouse) and Decimal(str(r.get('quantity',0)))>0),key=lambda r:(r.get('expiry') or '9999-12-31',r.get('entryDate',''),r['id']))
def consume(c,records,get,save,product,amount,source,a,chosen=None,warehouse=wh.MAIN,exclude_expired=False):
    p=get(c,'products',product)
    tracks=lots(c,records,product,warehouse)
    available=wh.balance(c,records,p,warehouse)
    if available<amount:raise ValueError('Estoque insuficiente')
    untracked=available-sum((Decimal(str(l['quantity'])) for l in tracks),Decimal(0))
    if untracked<0:raise ValueError('Saldo de lotes inconsistente')
    if exclude_expired:tracks=[x for x in tracks if not x.get('expiry') or x['expiry']>=today()]
    if p.get('serialControl')=='Sim':tracks=[x for x in tracks if x.get('serial')]
    if chosen:tracks=[x for x in tracks if x['id']==chosen];untracked=Decimal(0)
    out=[];left=amount
    for l in tracks:
        if not left:break
        n=min(left,Decimal(str(l['quantity'])))
        if l.get('serial') and n!=1:raise ValueError('Série individual exige quantidade inteira')
        l['quantity']=str(Decimal(str(l['quantity']))-n);save(c,'stocklots',l)
        save(c,'lotmoves',{'product':product,'lot':l['id'],'quantity':str(-n),'source':source,'date':today(),'operator':a['login'],'location':warehouse})
        out.append({'lot':l['id'],'quantity':str(n),'serial':l.get('serial','')});left-=n
    if left:
        if untracked<left or p.get('serialControl')=='Sim':raise ValueError('Saldo rastreável insuficiente: cadastre/identifique série ou lote')
        out.append({'lot':'','quantity':str(left),'serial':''})
    return out
def add_lot(c,records,get,save,move,a,d):
    p=get(c,'products',d['product'])
    if not p or p.get('type')=='Serviço':raise ValueError('Selecione um produto de estoque')
    n=qty(d['quantity']);serial=str(d.get('serial','')).strip()[:150];code=str(d.get('lot','')).strip()[:100]
    if not code and not serial:raise ValueError('Informe lote ou série')
    if p.get('serialControl')=='Sim' and not serial:raise ValueError('Informe número de série')
    if serial and (n!=1 or any(x.get('serial','').casefold()==serial.casefold() and x.get('product')==p['id'] for x in records(c,'stocklots'))):raise ValueError('Série repetida ou quantidade diferente de 1')
    from datetime import date
    entry=d.get('entryDate') or today();date.fromisoformat(entry);warehouse=wh.valid(c,get,d.get('warehouse'))
    if d.get('expiry'):date.fromisoformat(d['expiry'])
    classify=d.get('mode')=='Identificar saldo existente'
    if classify and n>wh.balance(c,records,p,warehouse)-sum((wh.D(l['quantity']) for l in lots(c,records,p['id'],warehouse)),Decimal(0)):raise ValueError('Quantidade superior ao saldo ainda sem lote neste depósito')
    r=save(c,'stocklots',{'product':p['id'],'name':p['name']+' · '+(serial or code),'labelCode':'LT-'+uuid.uuid4().hex[:16].upper(),'lot':code,'serial':serial,'entryDate':entry,'quantity':str(n),'initial':str(n),'supplier':d.get('supplier'),'expiry':d.get('expiry'),'operator':a['login'],'warehouse':warehouse,'classified':classify})
    if not classify:move(c,p['id'],float(n),'Entrada lote/série',r['id'],a,None,warehouse)
    save(c,'lotmoves',{'product':p['id'],'lot':r['id'],'quantity':str(n),'source':r['id'],'date':today(),'operator':a['login'],'location':'Estoque'})
    return r
def kit(c,records,get,save,move,a,d):
    emp=d['technician'];p=d['product'];action=d['action'];n=qty(d['quantity'])
    if not get(c,'employees',emp) or not get(c,'products',p):raise ValueError('Técnico/produto inválido')
    if action=='deliver':
        m=move(c,p,-float(n),'Consignado técnico',emp,a,d.get('lot'))
        for x in m['lots']:
            key=emp+'-'+p+'-'+(x['lot'] or 'none');r=get(c,'kitbalances',key) or {'id':key,'technician':emp,'product':p,'lot':x['lot'],'serial':x['serial'],'quantity':'0'}
            r['quantity']=str(Decimal(str(r['quantity']))+Decimal(x['quantity']));save(c,'kitbalances',r)
            save(c,'lotmoves',{'product':p,'lot':x['lot'],'quantity':x['quantity'],'source':m['id'],'date':today(),'operator':a['login'],'location':'Kit '+emp})
        return m
    if action=='return':
        allocations=kit_consume(c,records,get,save,emp,p,n,'Devolução',a,d.get('lot'))
        for x in allocations:
            if x['lot']:
                l=get(c,'stocklots',x['lot']);l['quantity']=str(Decimal(str(l['quantity']))+Decimal(x['quantity']));save(c,'stocklots',l)
                save(c,'lotmoves',{'product':p,'lot':l['id'],'quantity':x['quantity'],'source':'Devolução '+emp,'date':today(),'operator':a['login'],'location':'Estoque'})
            m=move(c,p,float(x['quantity']),'Devolução kit',emp,a,None,wh.location(l) if x['lot'] else wh.MAIN)
        return m
    raise ValueError('Operação inválida')
def kit_consume(c,records,get,save,emp,product,n,source,a,chosen=None):
    rows=sorted((x for x in records(c,'kitbalances') if x['technician']==emp and x['product']==product and (not chosen or x['lot']==('' if chosen=='__untracked__' else chosen))),key=lambda x:((get(c,'stocklots',x.get('lot')) or {}).get('entryDate','9999'),x['id']))
    left=n;out=[]
    for r in rows:
        if left<=0:break
        amount=min(left,Decimal(r['quantity']))
        if amount<=0:continue
        if r.get('serial') and amount!=1:raise ValueError('Série individual exige quantidade inteira')
        r['quantity']=str(Decimal(r['quantity'])-amount);save(c,'kitbalances',r)
        save(c,'lotmoves',{'product':product,'lot':r['lot'],'quantity':str(-amount),'source':source,'date':today(),'operator':a['login'],'location':'Kit '+emp})
        out.append({'lot':r['lot'],'quantity':str(amount),'serial':r.get('serial','')});left-=amount
    if left:raise ValueError('Saldo insuficiente no kit do técnico')
    return out
def count_lot(c,records,get,save,move,a,d):
    l=get(c,'stocklots',d['lot'])
    if not l or l.get('status')=='Estornado':raise ValueError('Lote inexistente ou estornado')
    previous=Decimal(l['quantity']);actual=dec(d['actual'],'Contagem','10000000')
    if str(previous)!=str(Decimal(str(d['expected']))):raise ValueError('Saldo alterado, refaça a contagem')
    if l.get('serial') and actual not in (0,1):raise ValueError('Série exige zero ou um')
    if l.get('serial') and actual>previous and any(x.get('lot')==l['id'] and Decimal(x['quantity'])>0 for x in records(c,'kitbalances')):raise ValueError('Série está consignada ao técnico')
    diff=actual-previous
    if diff<0:return move(c,l['product'],float(diff),'Inventário lote/série',l['id'],a,l['id'])
    if diff>0:
        l['quantity']=str(actual);save(c,'stocklots',l);save(c,'lotmoves',{'product':l['product'],'lot':l['id'],'quantity':str(diff),'source':'Inventário','location':'Estoque','operator':a['login'],'date':today()});return move(c,l['product'],float(diff),'Inventário lote/série',l['id'],a,None,wh.location(l))
    return l
def product_codes(c,records,row,old=None):
    import secrets,re
    allp=records(c,'products');id=row.get('id') or (old or {}).get('id')
    usedsku={str(x.get('sku','')).casefold() for x in allp if x['id']!=id}
    usedbar={str(x.get('barcode','')) for x in allp if x['id']!=id}
    sku=str((old or {}).get('sku') or row.get('sku') or '').strip()
    if not sku:
        seq=max([int(m.group(1)) for x in allp if (m:=re.fullmatch(r'AC(\d+)',str(x.get('sku',''))))] or [0])+1
        sku=f'AC{seq:06d}'
        while sku.casefold() in usedsku:seq+=1;sku=f'AC{seq:06d}'
    if sku.casefold() in usedsku:raise ValueError('Código interno já cadastrado')
    bar=str(row.get('barcode') or (old or {}).get('barcode') or '').strip()
    if not bar:
        # Restricted-circulation prefix 20; this is NOT a globally assigned GS1 GTIN.
        while True:
            digits='20'+f'{secrets.randbelow(10**10):010d}'
            check=(-sum(int(n)*(1 if i%2==0 else 3) for i,n in enumerate(digits)))%10
            bar=digits+str(check)
            if bar not in usedbar:break
        row['internalEAN']=True
    if bar in usedbar:raise ValueError('Código de barras já cadastrado')
    row.update(sku=sku,barcode=bar)
    return row

def kit_use(c,records,get,save,a,d,config):
    """Consume kit now, link exact allocations to draft OS; post uses these once."""
    from os_tools import normalize
    emp=d['technician'];p=get(c,'products',d['product']);o=get(c,'os',d['os'])
    if not p or p.get('type')=='Serviço' or not o or o.get('technician')!=emp or o.get('posted') or o.get('signature') or o.get('status') in ('Cancelado','Pronto'):raise ValueError('Selecione produto e OS aberta atribuída ao técnico')
    n=qty(d['quantity']);alloc=kit_consume(c,records,get,save,emp,p['id'],n,o['id'],a,d.get('lot'))
    lines=list(o.get('itemRows') or [])
    for x in alloc:lines.append({'product':p['id'],'name':p['name'],'type':'Peça','qty':x['quantity'],'unit':str(p.get('price') or 0),'lot':x['lot']})
    o=normalize({**o,'itemRows':lines},o,config,lambda k,id:get(c,k,id));save(c,'os',o)
    return save(c,'kituses',{'os':o['id'],'technician':emp,'product':p['id'],'quantity':str(n),'allocations':alloc,'date':today(),'status':'Consumido','operator':a['login']})
def kit_reverse(c,records,get,save,a,d):
    r=get(c,'kituses',d['id']);o=get(c,'os',r['os']) if r else None
    if not r or r.get('status')!='Consumido' or not o or o.get('posted') or o.get('signature'):raise ValueError('Consumo já finalizado ou indisponível')
    for x in r['allocations']:
        kid=r['technician']+'-'+r['product']+'-'+(x['lot'] or 'none');b=get(c,'kitbalances',kid)
        if not b:raise ValueError('Saldo consignado não encontrado')
        b['quantity']=str(Decimal(b['quantity'])+Decimal(x['quantity']));save(c,'kitbalances',b)
        save(c,'lotmoves',{'product':r['product'],'lot':x['lot'],'quantity':x['quantity'],'source':'Estorno consumo OS '+r['os'],'date':today(),'operator':a['login'],'location':'Kit '+r['technician']})
    r['status']='Estornado';return save(c,'kituses',r)
