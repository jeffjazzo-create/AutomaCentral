"""Transactional sales, receivables and physical cash. No implicit historical migration."""
from datetime import datetime
from decimal import Decimal
from os_tools import cash,dec
from access_local import SAO_PAULO

def today():return datetime.now(SAO_PAULO).date().isoformat()
def seed(c,records,save):
    if not records(c,'paymentmethods'):
        for n in ('Dinheiro','Pix','Boleto','Cartão de crédito','Cartão de débito','Transferência'):
            save(c,'paymentmethods',{'name':n,'physical':'Sim' if n=='Dinheiro' else 'Não','status':'Ativo'})
def method(c,records,name):
    m=next((x for x in records(c,'paymentmethods') if x['name']==name and x.get('status')=='Ativo'),None)
    if not m:raise ValueError('Selecione uma espécie de pagamento ativa')
    return m
def dayopen(c,get,date):
    if get(c,'dayclosings',date):raise ValueError('Fluxo de caixa deste dia já foi fechado')
def ledger(c,records,get,save,a,amount,direction,name,payment,source,kind):
    amount=cash(amount)
    if amount<=0:raise ValueError('Valor positivo obrigatório')
    m=method(c,records,payment);date=today();dayopen(c,get,date)
    session=next((x for x in records(c,'cashsessions') if x['status']=='Aberto'),None)
    if m.get('physical')=='Sim' and (not session or session['date']!=date):raise ValueError('Abra o caixa físico de hoje antes de movimentar dinheiro')
    return save(c,'cashmoves',{'name':name,'amount':str(amount),'direction':direction,'method':payment,'physical':m.get('physical')=='Sim','source':source,'sourceKind':kind,'date':date,'session':session['id'] if session and session['date']==date else '', 'operator':a['login']})
def items(c,get,row):
    lines=row.get('itemRows',[])
    if not isinstance(lines,list) or len(lines)>100:raise ValueError('Lista de itens inválida')
    out=[];total=Decimal(0);cost=Decimal(0)
    for x in lines:
        p=get(c,'products',x.get('product'))
        if not p:raise ValueError('Selecione um produto ou serviço cadastrado')
        q=dec(x.get('qty'),'Quantidade','100000');u=cash(x.get('unit'))
        if q<=0:raise ValueError('Quantidade deve ser positiva')
        sub=cash(q*u);co=cash(q*cash(p.get('cost')))
        total+=sub;cost+=co
        out.append({'product':p['id'],'name':p['name'],'type':p.get('type','Produto'),'qty':str(q),'unit':str(u),'subtotal':str(sub),'cost':str(co),'lot':x.get('lot','')})
    if total>10000000:raise ValueError('Total excede limite')
    discount=cash(row.get('saleDiscount'))
    if discount>total:raise ValueError('Desconto acima do subtotal')
    row.update(itemRows=out,subtotal=str(total),saleDiscount=str(discount),amount=str(total-discount),costTotal=str(cost));return row
def post(c,records,get,save,move,a,k,r):
    if r.get('posted'):return r
    if r.get('status') in ('Cancelado','Revogado'):raise ValueError('Documento cancelado')
    if (k!='sales' or r.get('client')) and not get(c,'clients',r.get('client')):raise ValueError('Selecione cliente válido')
    if k=='sales' and r.get('paymentMode')=='A receber' and not r.get('client'):raise ValueError('Venda a prazo exige cliente identificado')
    if k in ('sales','os'):
        if k=='os' and not isinstance(r.get('itemRows'),list):raise ValueError('Revise os itens da OS antiga antes de finalizar')
        lines=r.get('itemRows') or []
        if not isinstance(lines,list):raise ValueError('Itens inválidos')
        cost=Decimal(0)
        for x in lines:
            if x.get('product'):
                p=get(c,'products',x['product'])
                if not p:raise ValueError('Produto não encontrado')
                q=dec(x['qty'],'Quantidade','100000')
                if q<=0:raise ValueError('Quantidade inválida')
                if p.get('type')!='Serviço':
                    if k=='sales' and p.get('serialControl')=='Sim' and (not x.get('lot') or q!=1):raise ValueError('Identifique cada série individual da venda')
                    m=move(c,p['id'],-float(q),k,r['id'],a,x.get('lot'));x['lotAllocations']=m.get('lots',[]);x['stockMove']=m['id'];x['cost']=str(cash(q*cash(p.get('cost'))))
                cost+=cash(q*cash(p.get('cost')))
            elif x.get('type')!='Serviço':raise ValueError('Peças precisam estar vinculadas ao estoque')
        if k=='sales' and not lines:raise ValueError('Adicione itens à venda')
        r['costTotal']=str(cost)
    if k=='certissued':r['costTotal']=str(cash(r.get('certificateCost')))
    amount=cash(r.get('amount'));payment=r.get('paymentMethod');mode=r.get('paymentMode')
    if mode=='Sem pagamento' and k=='os':
        r.update(paymentMethod='Sem pagamento',payment='Sem pagamento',dueDate='',account=None,pixPayload='',pixAmount='',posted=True,postedDate=today(),status='Pronto')
        return save(c,k,r)
    if mode not in ('Recebido agora','A receber'):raise ValueError('Selecione a condição de pagamento')
    splitpay=r.get('paymentLines') if k=='sales' else None
    breakdown=[]
    if splitpay:
        if mode!='Recebido agora' or not isinstance(splitpay,list) or len(splitpay)>20:raise ValueError('Pagamento misto somente para venda recebida agora')
        for line in splitpay:
            methodname=str(line.get('method') or '')
            pm=method(c,records,methodname);val=cash(line.get('amount'))
            if val<=0 or pm.get('condition')=='A prazo' or 'boleto' in methodname.casefold():raise ValueError('Finalizadora ou valor inválido no pagamento misto')
            breakdown.append({'method':methodname,'amount':val,'physical':pm.get('physical')=='Sim'})
        tender=sum((x['amount'] for x in breakdown),Decimal(0))
        change=tender-amount
        if change<0 or change>sum((x['amount'] for x in breakdown if x['physical']),Decimal(0)):raise ValueError('Pagamento insuficiente ou troco superior ao dinheiro recebido')
        left=change
        for x in reversed(breakdown):
            deduction=min(left,x['amount']) if x['physical'] else Decimal(0)
            x['net']=x['amount']-deduction;left-=deduction
        payment=breakdown[0]['method'];r['paymentMethod']='Misto' if len(breakdown)>1 else payment
        r.update(paymentBreakdown=[{**x,'amount':str(x['amount']),'net':str(x['net'])} for x in breakdown],tendered=str(tender),change=str(change))
    m=method(c,records,payment)
    if (m.get('condition')=='A prazo' or (k=='sales' and 'boleto' in str(payment).casefold())) and mode!='A receber':raise ValueError('Finalizadora a prazo exige condição A receber')
    installments=int(r.get('installments') or 1) if k=='sales' else 1
    if not 1<=installments<=120 or (mode=='Recebido agora' and installments!=1):raise ValueError('Quantidade de parcelas inválida')
    if k=='sales' and not breakdown and r.get('tendered') not in ('',None):
        tendered=cash(r['tendered'])
        if mode!='Recebido agora' or m.get('physical')!='Sim' or tendered<amount:raise ValueError('Valor entregue inválido')
        r.update(tendered=str(tendered),change=str(tendered-amount))
    if amount>0:
        due=r.get('dueDate') or today()
        datetime.fromisoformat(due)
        base={'client':r.get('client') or '','name':r.get('name') or k,'group':{'sales':'Venda','os':'Ordem de serviço','certissued':'Certificado'}[k],'date':due,'amount':str(amount),'paid':str(amount if mode=='Recebido agora' else 0),'status':'Pago' if mode=='Recebido agora' else 'Pendente','method':r.get('paymentMethod') if breakdown else payment,'account':r.get('account'),'contract':r.get('contract'),'competence':today(),'source':r['id'],'sourceKind':k}
        if installments>1:
            from finance_tools import split
            bills=split(c,get,save,'receivables',base,installments)
            r['receivables']=[x['id'] for x in bills];recv=bills[0]
        else:recv=save(c,'receivables',base)
        r['receivable']=recv['id']
        if mode=='Recebido agora' and breakdown:
            if r.get('account'):raise ValueError('Pagamento misto não pode usar uma conta bancária única')
            for line in breakdown:
                if line['net']<=0:continue
                ledger(c,records,get,save,a,line['net'],'Entrada',recv['name'],line['method'],recv['id'],k)
                save(c,'payments',{'source':recv['id'],'client':r.get('client') or '','kind':'receivables','amount':str(line['net']),'date':today(),'method':line['method'],'operator':a['login']})
        elif mode=='Recebido agora':
            movement=ledger(c,records,get,save,a,amount,'Entrada',recv['name'],payment,recv['id'],k)
            if r.get('account') and movement.get('physical'):raise ValueError('Dinheiro não movimenta conta bancária')
            movement['account']=r.get('account');save(c,'cashmoves',movement)
            save(c,'payments',{'source':recv['id'],'client':r.get('client') or '','kind':'receivables','amount':str(amount),'date':today(),'method':payment,'operator':a['login']})
    r.update(posted=True,postedDate=today(),status={'sales':'Concluído','os':'Pronto','certissued':'Emitido'}[k]);return save(c,k,r)
def cash_conference(c,records,current):
    # Opening float is cash, not a sale. Unreceived installments do not enter the cash ledger.
    totals={'Dinheiro':cash(current['opening'])}
    for x in records(c,'cashmoves'):
        linked=x.get('session')==current['id']
        legacy=(not current.get('allMethods') and not x.get('session') and
                x.get('date')==current['date'] and x.get('updated','')>=current.get('updated',''))
        if not linked and not legacy:continue
        m=x.get('method') or 'Sem espécie'
        totals[m]=totals.get(m,Decimal(0))+cash(x['amount'])*(1 if x['direction']=='Entrada' else -1)
    return [{'method':m,'expected':str(v)} for m,v in sorted(totals.items(),key=lambda p:(p[0]!='Dinheiro',p[0].casefold()))]

def cash_action(c,records,get,save,a,d):
    action=d['action'];date=today()
    current=next((r for r in records(c,'cashsessions') if r['status']=='Aberto'),None)
    if action=='open':
        dayopen(c,get,date)
        if current:raise ValueError('Já existe caixa aberto')
        return save(c,'cashsessions',{'name':'Caixa '+date,'date':date,'opening':str(cash(d.get('opening'))),'status':'Aberto','operator':a['login'],'allMethods':True})
    if action in ('preview','close'):
        if not current:raise ValueError('Nenhum caixa aberto')
        lines=cash_conference(c,records,current)
        import json,hashlib
        snapshot=hashlib.sha256(json.dumps(lines,sort_keys=True).encode()).hexdigest()
        blind=(get(c,'company','company') or {}).get('cashBlind')=='Sim' and a.get('role')!='Administrador'
        if action=='preview':return {'id':current['id'],'date':current['date'],'blind':blind,'snapshot':snapshot,'lines':[{'method':x['method']} for x in lines] if blind else lines}
        entered=d.get('counts')
        if not isinstance(entered,dict):
            # Accept historic clients only for a cash-only shift.
            if len(lines)==1 and 'actual' in d:entered={'Dinheiro':d['actual']}
            else:raise ValueError('Informe o valor conferido de todas as espécies utilizadas')
        if d.get('session') and d['session']!=current['id']:raise ValueError('Caixa alterado; abra novamente a conferência')
        if set(entered)!=set(x['method'] for x in lines):raise ValueError('Espécies alteradas; reabra a conferência')
        if d.get('snapshot') and d['snapshot']!=snapshot:raise ValueError('Movimentos alterados; reabra a conferência')
        if blind and d.get('snapshot')!=snapshot:raise ValueError('Reabra a conferência cega')
        if d.get('expectedLines') is not None and d['expectedLines']!=lines:raise ValueError('Movimentos alterados; reabra a conferência')
        for x in lines:
            v=entered[x['method']]
            if v is None or str(v).strip()=='':raise ValueError('Informe o valor de '+x['method'])
            counted=cash(v);x.update(actual=str(counted),difference=str(counted-Decimal(x['expected'])))
        expected=sum((Decimal(x['expected']) for x in lines),Decimal(0))
        actual=sum((Decimal(x['actual']) for x in lines),Decimal(0))
        current.update(status='Fechado',expected=str(expected),actual=str(actual),difference=str(actual-expected),conference=lines,closedBy=a['login'],closedDate=date)
        return save(c,'cashsessions',current)
    if action=='daily':
        date=d.get('date') or date
        if date>today():raise ValueError('Data futura')
        datetime.fromisoformat(date);dayopen(c,get,date)
        if current and current['date']<=date:raise ValueError('Feche primeiro o caixa físico aberto')
        summary={}
        for x in records(c,'cashmoves'):
            if x['date']==date:
                y=summary.setdefault(x['method'],{'Entrada':0,'Saída':0});y[x['direction']]+=int(cash(x['amount'])*100)
        return save(c,'dayclosings',{'id':date,'name':'Fechamento '+date,'date':date,'summary':summary,'operator':a['login']})
    if action=='entry':
        if d.get('direction') not in ('Entrada','Saída') or not str(d.get('name','')).strip():raise ValueError('Informe tipo e descrição')
        return ledger(c,records,get,save,a,d['amount'],d['direction'],str(d['name'])[:200],d['method'],'','Avulso')
    raise ValueError('Ação inválida')
