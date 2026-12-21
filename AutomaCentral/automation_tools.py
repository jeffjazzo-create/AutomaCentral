"""Bounded, deterministic local rules. No execution of commands or external messages."""
from datetime import datetime,timedelta,timezone
import hashlib
import access_local as access
from commercial_tools import today

TRIGGERS=('Terminal offline','Falha preventiva','Estoque mínimo','Certificado a vencer','Contrato a vencer','SLA vencido','Conta a receber vencida')
ACTIONS=('Notificar funcionário','Criar OS','Criar pendência','Sugerir compra')
def validate(c,get,d):
    trigger=d.get('trigger');action=d.get('action')
    if trigger not in TRIGGERS or action not in ACTIONS:raise ValueError('Regra inválida')
    if action=='Criar OS' and trigger not in ('Terminal offline','Falha preventiva'):raise ValueError('OS automática disponível para o Agent')
    if action=='Sugerir compra' and trigger!='Estoque mínimo':raise ValueError('Sugestão disponível para estoque mínimo')
    employee=d.get('employee')
    if action in ('Notificar funcionário','Criar OS','Criar pendência') and not get(c,'employees',employee):raise ValueError('Selecione responsável')
    delay=int(d.get('delay') or 0)
    if not 0<=delay<=1440:raise ValueError('Espera de 0 a 1440 minutos')
    name=str(d.get('name','')).strip()[:120]
    if not name:raise ValueError('Informe nome')
    return {'name':name,'trigger':trigger,'action':action,'employee':employee,'delay':delay,'status':'Ativo' if d.get('status')=='Ativo' else 'Inativo'}

def classify(x):
    k=x['kind'];detail=x['detail']
    if k=='machines':return 'Terminal offline' if detail.startswith('Terminal offline') else 'Falha preventiva'
    if k=='products':return 'Estoque mínimo'
    if k in ('certissued','clients'):return 'Certificado a vencer'
    if k=='contracts':return 'Contrato a vencer'
    if k=='tickets':return 'SLA vencido'
    if k=='receivables':return 'Conta a receber vencida'
def run(c,records,get,save,alerts,audit):
    from operations64 import next_number
    now=datetime.now(timezone.utc)
    items=list(alerts)
    for r in records(c,'receivables'):
        if r.get('date','9999')<today() and r.get('status') not in ('Pago','Cancelado'):
            from finance_tools import balance
            if balance(r)>0:items.append({'id':'due:'+r['id'],'kind':'receivables','record':r['id'],'name':r.get('name','Conta'),'detail':'Conta a receber em atraso','severity':'Atenção'})
    active={x['id'] for x in items}
    for r in records(c,'automationevents'):
        if r.get('active') and r['alert'] not in active:r['active']=False;save(c,'automationevents',r)
    for rule in records(c,'automationrules'):
        if rule.get('status')!='Ativo':continue
        for x in items:
            if classify(x)!=rule['trigger']:continue
            key=hashlib.sha256((rule['id']+':'+x['id']).encode()).hexdigest()
            old=get(c,'automationevents',key)
            if old and old.get('active') and old.get('executed'):continue
            e=old if old and old.get('active') else {'id':key,'rule':rule['id'],'alert':x['id'],'active':True,'firstSeen':now.isoformat(),'name':rule['name'],'detail':x['detail']}
            if (now-datetime.fromisoformat(e['firstSeen'])).total_seconds()<rule['delay']*60:save(c,'automationevents',e);continue
            actor={'login':'__automacao__','role':'Administrador'}
            source=get(c,x['kind'],x['record']) or {}
            action=rule['action']
            row=None;kind=None
            if action=='Notificar funcionário':
                kind='notes';row={'name':x['name'],'content':x['detail'],'recipients':[rule['employee']],'operator':'__automacao__','date':today(),'status':'Pendente'}
            elif action=='Criar pendência':
                kind='tasks';row={'name':x['name'],'notes':x['detail'],'technician':rule['employee'],'client':source.get('client') or (source.get('id') if x['kind']=='clients' else ''),'date':today(),'status':'A fazer','priority':'Alta'}
            elif action=='Criar OS':
                if not get(c,'clients',source.get('client')):continue
                kind='os';num=next_number(c,records,'os','OS');row={'name':num,'number':num,'title':'Preventiva: '+x['name'],'client':source['client'],'technician':rule['employee'],'description':x['detail'],'status':'Aguardando','attendance':'Interno','date':today(),'itemRows':[],'equipmentRows':[],'extraRows':[],'amount':0,'labor':0,'travel':0}
            elif action=='Sugerir compra':
                kind='purchasesuggestions';row={'name':source.get('name'),'product':source['id'],'quantity':max(1,2*float(source.get('minimum') or 0)-float(source.get('quantity') or 0)),'status':'Pendente','date':today()}
            if not row:continue
            result=save(c,kind,row);e.update(executed=now.isoformat(),resultKind=kind,result=result['id']);save(c,'automationevents',e);audit(c,actor,'executar automação',kind,result)
