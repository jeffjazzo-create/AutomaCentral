"""Operational transactions; caller holds BEGIN IMMEDIATE."""
import re
from commercial_tools import today
from access_local import now
from os_tools import cash,dec

LOSS_REASONS=('Deterioração','Quebra','Reposição em garantia','Validade','Furto','Roubo','Doação','Obsolescência')
def next_number(c,records,kind,prefix):
    key='sequence-'+kind
    result=c.execute('SELECT value FROM config WHERE key=?',(key,)).fetchone()
    historic=max([int(m.group(1)) for x in records(c,kind) if (m:=re.fullmatch(prefix+r'-(\d+)',str(x.get('number') or x.get('name') or '')))] or [0])
    n=max(int(result[0]) if result else 0,historic)+1
    c.execute('INSERT OR REPLACE INTO config VALUES(?,?)',(key,str(n)))
    return f'{prefix}-{n:06d}'

def loss(c,records,get,save,move,a,d):
    p=get(c,'products',d.get('product'))
    if not p or p.get('type')=='Serviço':raise ValueError('Selecione produto de estoque')
    reason=d.get('reason');ref=str(d.get('reference') or '').strip()[:300];osid=d.get('os') or ''
    if reason not in LOSS_REASONS:raise ValueError('Motivo de baixa inválido')
    if osid and not get(c,'os',osid):raise ValueError('OS inválida')
    if reason=='Reposição em garantia' and not (osid or ref):raise ValueError('Informe a OS ou a referência da garantia')
    n=dec(d.get('quantity'),'Quantidade')
    if n<=0:raise ValueError('Quantidade positiva obrigatória')
    if p.get('serialControl')=='Sim' and (not d.get('lot') or n!=1):raise ValueError('Identifique a série individual')
    r=save(c,'stocklosses',{'product':p['id'],'name':p['name'],'reason':reason,'quantity':str(n),'os':osid,'reference':ref,'notes':str(d.get('notes') or '')[:2000],'date':today(),'operator':a['login'],'costTotal':str(cash(n*cash(p.get('cost'))))})
    m=move(c,p['id'],-float(n),'Baixa: '+reason,r['id'],a,d.get('lot'))
    r.update(movement=m['id'],lots=m['lots']);return save(c,'stocklosses',r)

TICKET_TRANSFERRED='Finalizado em OS'
TICKET_CLOSED=('Resolvido','Cancelado',TICKET_TRANSFERRED)

def migrate_ticket_os(c,records,get,save):
    for t in records(c,'tickets'):
        if t.get('status') in TICKET_CLOSED or not t.get('os'):continue
        r=get(c,'os',t['os'])
        if r and r.get('ticket')==t['id'] and r.get('client')==t.get('client'):
            t.update(status=TICKET_TRANSFERRED,handoffLegacy=True);save(c,'tickets',t)

def ticket_os(c,records,get,save,a,d):
    t=get(c,'tickets',d.get('id'))
    if not t:raise ValueError('Atendimento inexistente')
    if t.get('os'):
        old=get(c,'os',t['os'])
        if old and old.get('ticket')==t['id'] and old.get('client')==t.get('client'):
            if t.get('status') not in TICKET_CLOSED:
                t.update(status=TICKET_TRANSFERRED,handoffLegacy=True);save(c,'tickets',t)
            return old
        raise ValueError('Vínculo de OS inconsistente; revise o atendimento')
    if t.get('status') in TICKET_CLOSED:raise ValueError('Somente atendimento em aberto pode gerar OS')
    if not get(c,'clients',t.get('client')):raise ValueError('Cliente inválido')
    num=next_number(c,records,'os','OS')
    r=save(c,'os',{'name':num,'number':num,'title':t.get('name'),'client':t['client'],'technician':t.get('technician'),'date':today(),'status':'Aguardando','description':t.get('description') or t.get('name'),'notes':'Originada do atendimento '+str(t.get('protocol') or ''),'ticket':t['id'],'equipmentRows':[],'itemRows':[],'extraRows':[],'amount':'0.00','operator':a['login']})
    stamp=now();t.update(os=r['id'],status=TICKET_TRANSFERRED,closed=stamp,handoffAt=stamp,handoffBy=a['login']);save(c,'tickets',t);return r


def rma_number(c,records,row,old):
    # Keep historic protocol/reference values. New codes are server-generated and immutable.
    if old:
        row['name']=old.get('name','')
        row['reference']=old.get('reference') or old.get('name','')
    else:
        n=next_number(c,records,'rmas','RMA')
        row['name']=n;row['reference']='REF-'+n
    return row
