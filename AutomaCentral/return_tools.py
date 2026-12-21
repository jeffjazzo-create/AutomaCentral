"""One allocation per operation, immutable stock and financial reversals."""
from decimal import Decimal
from os_tools import cash
from commercial_tools import today,ledger,method
import warehouse_tools as wh
import stock_tools as stock

def process(c,records,get,save,move,a,d):
    sale=get(c,'sales',d.get('sale'))
    if not sale or not sale.get('posted'):raise ValueError('Selecione uma venda finalizada')
    key=str(d.get('request') or '')
    if not key or len(key)>100:raise ValueError('Identificador da operação obrigatório')
    old=get(c,'salesreturns',key)
    if old:
        if old['sale']!=sale['id']:raise ValueError('Operação já utilizada')
        return old
    idx=int(d.get('line',-1));lines=sale.get('itemRows') or []
    if idx<0 or idx>=len(lines):raise ValueError('Item inválido')
    line=lines[idx];p=get(c,'products',line.get('product'))
    if not p or line.get('type')=='Serviço':raise ValueError('Somente mercadorias são devolvidas neste módulo')
    alloc=line.get('lotAllocations')
    if not alloc:raise ValueError('Venda antiga sem movimentação rastreável; faça conferência administrativa')
    ai=int(d.get('allocation',-1))
    if ai<0 or ai>=len(alloc):raise ValueError('Selecione lote/série vendido')
    x=alloc[ai];n=stock.qty(d.get('quantity'));history=[r for r in records(c,'salesreturns') if r['sale']==sale['id']]
    prior=[r for r in history if r['line']==idx];used=sum((wh.D(r['quantity']) for r in prior if r['allocation']==ai),Decimal(0))
    if n+used>wh.D(x['quantity']) or (x.get('serial') and n!=1):raise ValueError('Quantidade superior ao saldo devolvível')
    mode=d.get('condition');typ=d.get('type');reason=str(d.get('reason') or '').strip()[:500]
    if mode not in ('Reintegrar','Não reintegrar') or typ not in ('Devolução','Troca') or not reason:raise ValueError('Informe tipo, destino e motivo')
    # Allocate sale-wide discount by cumulative line subtotal to avoid rounding drift.
    subtotal=sum((cash(y.get('subtotal') or wh.D(y['qty'])*wh.D(y['unit'])) for y in lines),Decimal(0))
    before=sum((cash(y.get('subtotal') or wh.D(y['qty'])*wh.D(y['unit'])) for y in lines[:idx]),Decimal(0))
    gross=cash(line.get('subtotal') or wh.D(line['qty'])*wh.D(line['unit']))
    discount=cash(sale.get('saleDiscount'));net=gross-(cash(discount*(before+gross)/subtotal)-cash(discount*before/subtotal)) if subtotal else Decimal(0)
    prev=sum((wh.D(r['quantity']) for r in prior),Decimal(0));q=wh.D(line['qty'])
    amount=cash(net*(prev+n)/q)-cash(net*prev/q)
    cost=cash(line.get('cost') or wh.D(sale.get('costTotal'))*gross/subtotal) if subtotal else Decimal(0)
    restored=cash(cost*(prev+n)/q)-cash(cost*prev/q) if mode=='Reintegrar' else Decimal(0)
    # Reduce still-open receivables first; refund only the actually received remainder.
    bills=[b for b in records(c,'receivables') if b.get('source')==sale['id'] and b.get('status')!='Cancelado']
    openbal=sum((max(Decimal(0),cash(b['amount'])-cash(b.get('paid'))) for b in bills),Decimal(0))
    paid=sum((cash(b.get('paid')) for b in bills),Decimal(0))
    left=min(amount,openbal);reduction=left;refund=amount-left
    refunded=sum((cash(r.get('refund')) for r in history),Decimal(0))
    if refund+refunded>paid:raise ValueError('Valor recebido insuficiente para estorno')
    if any(cash(b.get('interest')) or cash(b.get('discount')) for b in bills):raise ValueError('Título com juros/desconto; exige conciliação administrativa')
    for b in sorted(bills,key=lambda b:b.get('date',''),reverse=True):
        take=min(left,max(Decimal(0),cash(b['amount'])-cash(b.get('paid'))))
        if take:
            b['amount']=str(cash(b['amount'])-take);b['status']='Pago' if cash(b['amount'])==cash(b.get('paid')) else 'Pendente';save(c,'receivables',b);left-=take
    if refund:
        pm=method(c,records,d.get('method'))
        if pm.get('condition')=='A prazo' or 'boleto' in pm['name'].casefold():raise ValueError('Escolha forma de reembolso à vista')
        ledger(c,records,get,save,a,refund,'Saída','Estorno '+sale['name'],pm['name'],key,'salesreturns')
    w=wh.valid(c,get,sale.get('warehouse'))
    if mode=='Reintegrar':
        if x.get('lot'):
            l=get(c,'stocklots',x['lot'])
            if not l:raise ValueError('Lote original não encontrado')
            if l.get('serial') and (wh.D(l['quantity'])!=0 or any(b.get('lot')==l['id'] and wh.D(b['quantity'])>0 for b in records(c,'kitbalances'))):raise ValueError('Série já em estoque ou em kit')
            if wh.location(l)!=w:
                if l.get('serial'):l['warehouse']=w
                else:raise ValueError('Local do lote original divergente')
            l['quantity']=str(wh.D(l['quantity'])+n);save(c,'stocklots',l)
            save(c,'lotmoves',{'product':p['id'],'lot':l['id'],'quantity':str(n),'source':key,'date':today(),'operator':a['login'],'location':w})
        elif p.get('serialControl')=='Sim':raise ValueError('Série original não registrada')
        move(c,p['id'],float(n),'Devolução de venda',key,a,None,w)
    r=save(c,'salesreturns',{'id':key,'name':sale['name']+' · '+typ,'sale':sale['id'],'client':sale.get('client'),'contract':sale.get('contract'),'product':p['id'],'line':idx,'allocation':ai,'lot':x.get('lot'),'serial':x.get('serial'),'quantity':str(n),'type':typ,'condition':mode,'reason':reason,'warehouse':w,'amount':str(amount),'refund':str(refund),'receivableReduction':str(reduction),'costReversal':str(restored),'method':d.get('method') if refund else '', 'date':today(),'operator':a['login']})
    if typ=='Troca':
        from operations64 import next_number
        num=next_number(c,records,'sales','VD')
        draft=save(c,'sales',{'name':num,'number':num,'client':sale.get('client') or '', 'warehouse':w,'date':today(),'status':'Pendente','itemRows':[],'amount':'0','saleDiscount':'0','notes':'Troca referente a '+sale['name'],'returnRef':key})
        r['replacementSale']=draft['id'];r=save(c,'salesreturns',r)
    return r
