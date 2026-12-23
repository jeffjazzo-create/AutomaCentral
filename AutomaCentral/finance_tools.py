"""Financial management, explicit accrual and cash bases; cents internally."""
from datetime import date,timedelta,datetime
from decimal import Decimal
import calendar,hashlib,re,base64
from os_tools import cash
from commercial_tools import today

NATURES=['Receita operacional','Deduções e impostos','Custo direto','Despesa operacional','Receita financeira','Despesa financeira','Investimento / estoque','Transferência','Não classificado']
def cents(v):return int(cash(v)*100)
def balance(r):return max(0,cents(r.get('amount'))+cents(r.get('interest'))-cents(r.get('discount'))-cents(r.get('paid')))
def day(s):return date.fromisoformat(str(s))
def monthadd(d,i):
    n=d.month-1+i;y=d.year+n//12;m=n%12+1
    return d.replace(year=y,month=m,day=min(d.day,calendar.monthrange(y,m)[1]))
def seed(c,records,save):
    if not records(c,'financialcategories'):
        for n,nature in [('Vendas','Receita operacional'),('Serviços','Receita operacional'),('Mensalidades','Receita operacional'),('Certificados','Receita operacional'),('Impostos sobre vendas','Deduções e impostos'),('Comissões','Despesa operacional'),('Salários','Despesa operacional'),('Aluguel','Despesa operacional'),('Energia e internet','Despesa operacional'),('Taxas de cartão','Despesa financeira'),('Juros recebidos','Receita financeira'),('Juros pagos','Despesa financeira'),('Aquisição de estoque','Investimento / estoque'),('Custo direto de serviço','Custo direto'),('Gastos de campo','Despesa operacional'),('Transferência entre contas','Transferência'),('Outros','Não classificado')]:
            save(c,'financialcategories',{'name':n,'nature':nature,'status':'Ativo'})
    if not any(x['name']=='Gastos de campo' for x in records(c,'financialcategories')):save(c,'financialcategories',{'name':'Gastos de campo','nature':'Despesa operacional','status':'Ativo'})
def validate(c,get,k,r):
    if not str(r.get('name','')).strip():raise ValueError('Informe descrição')
    for key in ('date','competence'):
        if r.get(key):day(r[key])
    if not r.get('date'):raise ValueError('Informe vencimento')
    if cents(r.get('amount'))<=0:raise ValueError('Valor positivo obrigatório')
    if cents(r.get('discount'))>cents(r.get('amount'))+cents(r.get('interest')):raise ValueError('Desconto excede valor')
    for key,kind in [('client','clients'),('supplier','suppliers'),('category','financialcategories'),('center','costcenters'),('contract','contracts'),('account','bankaccounts')]:
        if r.get(key) and not get(c,kind,r[key]):raise ValueError('Referência inválida: '+key)
    if r.get('contract') and get(c,'contracts',r['contract']).get('client')!=r.get('client'):raise ValueError('Contrato não pertence ao cliente selecionado')
    if k=='receivables' and not r.get('client'):raise ValueError('Selecione cliente')
    return r
def split(c,get,save,k,base,count):
    if k not in ('receivables','payables') or not 1<=count<=120:raise ValueError('Parcelas de 1 a 120')
    validate(c,get,k,base);total=cents(base['amount']);interest=cents(base.get('interest'));discount=cents(base.get('discount'))
    if total<count:raise ValueError('Valor insuficiente para parcelas')
    splitid=base.get('seriesId') or __import__('uuid').uuid4().hex
    result=[]
    for i in range(count):
        r={**base,'id':splitid+'-'+str(i+1),'seriesId':splitid,'installment':i+1,'installments':count,'date':monthadd(day(base['date']),i).isoformat(),'competence':base.get('competence') or base['date'],'amount':str(Decimal(total//count+(i<total%count))/100),'interest':str(Decimal(interest//count+(i<interest%count))/100),'discount':str(Decimal(discount//count+(i<discount%count))/100),'paid':0,'status':'Pendente'}
        result.append(save(c,k,r))
    return result
def recurring(c,records,get,save,horizon=120):
    limit=day(today())+timedelta(days=horizon);count=0
    for plan in records(c,'recurring'):
        if plan.get('status')!='Ativo':continue
        start=day(plan['date']);end=min(limit,day(plan['endDate'])) if plan.get('endDate') else limit
        maxmonths=min(1200,(end.year-start.year)*12+end.month-start.month+1)
        for i in range(max(0,maxmonths)):
            due=monthadd(start,i)
            if due>end:break
            kind=plan['kind'];rid='rec-'+plan['id']+'-'+str(i+1)
            if get(c,kind,rid):continue
            r={k:plan.get(k) for k in ('name','client','supplier','category','center','contract','account','method','group','amount','notes')}
            r.update(id=rid,date=due.isoformat(),competence=due.isoformat(),recurringId=plan['id'],installment=i+1,paid=0,status='Pendente')
            validate(c,get,kind,r);save(c,kind,r);count+=1
    return count
def category(c,get,r,default):
    x=get(c,'financialcategories',r.get('category')) if r.get('category') else None
    return x.get('nature','Não classificado') if x else default
def report(c,records,get,start,end,opening=0):
    a,b=day(start),day(end)
    if b<a or (b-a).days>3660:raise ValueError('Período inválido')
    periods={n:0 for n in NATURES};clients={};contracts={};centers={};sources=set();undated=0
    def inperiod(d):return isinstance(d,str) and start<=d[:10]<=end
    def allocation(target,key,rev=0,cost=0,hours=0):
        if not key:return
        x=target.setdefault(key,{'revenue':0,'cost':0,'minutes':0});x['revenue']+=rev;x['cost']+=cost;x['minutes']+=hours
    def apply(r,amount,nature):
        periods[nature if nature in periods else 'Não classificado']+=amount
        allocation(centers,r.get('center'),amount if nature in ('Receita operacional','Receita financeira') else 0,amount if nature in ('Custo direto','Despesa operacional','Despesa financeira','Deduções e impostos') else 0)
        for target,key in [(clients,r.get('client')),(contracts,r.get('contract') or r.get('plan'))]:
            allocation(target,key,amount if nature=='Receita operacional' else 0,amount if nature in ('Custo direto','Despesa operacional','Despesa financeira','Deduções e impostos') else 0)
    for k in ('sales','os','certissued'):
        for r in records(c,k):
            if not r.get('posted'):continue
            sources.add(r['id'])
            if inperiod(r.get('postedDate')):
                apply(r,0 if k=='os' and r.get('paymentMode')=='Sem pagamento' else cents(r.get('amount')),'Receita operacional');apply(r,cents(r.get('costTotal')),'Custo direto')
    for r in records(c,'salesreturns'):
        if inperiod(r.get('date')):
            apply(r,-cents(r.get('amount')),'Receita operacional');apply(r,-cents(r.get('costReversal')),'Custo direto')
    for r in records(c,'stocklosses'):
        if inperiod(r.get('date')):apply(r,cents(r.get('costTotal')),'Despesa operacional')
    for k in ('receivables','payables'):
        for r in records(c,k):
            if r.get('status')=='Cancelado' or not inperiod(r.get('competence') or r.get('date')):continue
            if r.get('source') in sources:continue
            # positive amounts by nature; unclassified expenditure is shown separately as negative
            nature=category(c,get,r,'Receita operacional' if k=='receivables' else 'Não classificado')
            val=cents(r.get('amount'))+cents(r.get('interest'))-cents(r.get('discount'))
            apply(r,-val if nature=='Não classificado' and k=='payables' else val,nature)
    for r in records(c,'cashmoves'):
        if r.get('sourceKind')!='Avulso' or not inperiod(r.get('date')):continue
        nature=category(c,get,r,'Não classificado');val=cents(r['amount'])
        apply(r,-val if nature=='Não classificado' and r['direction']=='Saída' else val,nature)
    # Estimated technician allocation, displayed separately from accounting DRE to avoid double counting salaries.
    for r in records(c,'tickets'):
        if not inperiod(r.get('closed')):continue
        m=float(r.get('duration') or 0);emp=get(c,'employees',r.get('technician'));rate=cents((emp or {}).get('hourCost'))
        if m>0 and rate>0:
            co=round(m*rate/60);allocation(clients,r.get('client'),cost=co,hours=m);allocation(contracts,r.get('contract'),cost=co,hours=m)
    for r in records(c,'visits'):
        if not inperiod(r.get('date')):continue
        m=float(r.get('duration') or 0);emp=get(c,'employees',r.get('technician'));rate=cents((emp or {}).get('hourCost'))
        if m>0 and rate>0:
            co=round(m*rate/60);allocation(clients,r.get('client'),cost=co,hours=m);allocation(contracts,r.get('contract'),cost=co,hours=m)
    result=periods['Receita operacional']-periods['Deduções e impostos']-periods['Custo direto']-periods['Despesa operacional']+periods['Receita financeira']-periods['Despesa financeira']
    now=day(today());proj=[];overdue={'in':0,'out':0};flow={}
    for k,side in [('receivables','in'),('payables','out')]:
        for r in records(c,k):
            if r.get('status') in ('Cancelado','Pago') or not balance(r):continue
            try:due=day(r['date'])
            except (ValueError,KeyError):continue
            if due<now:overdue[side]+=balance(r)
            else:flow.setdefault(due,{'in':0,'out':0})[side]+=balance(r)
    running=cents(opening)
    for i in range(90):
        dt=now+timedelta(days=i);v=flow.get(dt,{'in':0,'out':0});running+=v['in']-v['out'];proj.append({'date':dt.isoformat(),**v,'balance':running})
    return {'dre':periods,'result':result,'clients':clients,'contracts':contracts,'centers':centers,'projection':proj,'overdue':overdue,'opening':cents(opening)}
def parse_ofx(raw):
    if len(raw)>5_000_000:raise ValueError('OFX limitado a 5 MB')
    try:s=raw.decode('utf-8-sig')
    except UnicodeDecodeError:s=raw.decode('cp1252')
    if '<OFX' not in s.upper():raise ValueError('Arquivo OFX inválido')
    def f(block,tag):
        m=re.search(r'<'+tag+r'\s*>\s*([^<\r\n]+)',block,re.I)
        return m.group(1).strip() if m else ''
    result=[]
    for block in re.findall(r'<STMTTRN\s*>(.*?)(?:</STMTTRN>|(?=<STMTTRN\s*>|</BANKTRANLIST>))',s,re.I|re.S):
        dt=f(block,'DTPOSTED')[:8];d=datetime.strptime(dt,'%Y%m%d').date().isoformat()
        amt=Decimal(f(block,'TRNAMT'))
        if not amt.is_finite() or abs(amt)>100000000 or amt==0:raise ValueError('Valor OFX inválido')
        amount=int((amt*100).quantize(Decimal('1')))
        fit=f(block,'FITID');memo=(f(block,'NAME')+' '+f(block,'MEMO')).strip()[:300]
        if not fit:raise ValueError('OFX sem FITID: não é possível garantir deduplicação')
        result.append({'fitid':fit[:200],'date':d,'signedCents':amount,'name':memo or 'Movimento OFX'})
    if not result or len(result)>10000:raise ValueError('Nenhuma transação ou limite excedido')
    return result
def import_ofx(c,records,get,save,account,raw):
    if not get(c,'bankaccounts',account):raise ValueError('Conta bancária inválida')
    count=0
    for r in parse_ofx(raw):
        ident=hashlib.sha256((account+'|'+r['fitid']).encode()).hexdigest()
        old=get(c,'banktransactions',ident)
        if old:
            if old['signedCents']!=r['signedCents'] or old['date']!=r['date']:raise ValueError('FITID conflitante, revise o extrato')
            continue
        save(c,'banktransactions',{**r,'id':ident,'account':account,'status':'Pendente'});count+=1
    return count
