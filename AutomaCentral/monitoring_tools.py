"""Read-only preventive telemetry and deterministic alerts."""
from datetime import datetime,timezone,date
import hashlib
from agent_tools import maintenance
def agent_status(r,enrolled,config,now=None):
    now=now or datetime.now(timezone.utc)
    if not enrolled:return 'Sem Agent'
    try:limit=max(1,float(config.get('agentOffline') or 15))
    except (ValueError,TypeError):limit=15
    def age(value):
        try:
            t=datetime.fromisoformat(value);t=t if t.tzinfo else t.replace(tzinfo=timezone.utc)
            return (now-t).total_seconds()/60
        except (TypeError,ValueError):return float('inf')
    if r.get('lastSeen') and age(r['lastSeen'])<=limit:return 'Online'
    if not r.get('lastSeen') and age(r.get('agentEnrolledAt'))<=limit:return 'Aguardando conexão'
    return 'Offline'
def terminal_statuses(c,records,config):
    keys={x[0] for x in c.execute('SELECT machine FROM agent_keys')}
    now=datetime.now(timezone.utc)
    return [{'id':r['id'],'agentStatus':agent_status(r,r['id'] in keys,config,now),'lastSeen':r.get('lastSeen'),'agentEnrolledAt':r.get('agentEnrolledAt')} for r in records(c,'machines')]
def alerts(c,records,access,a,config):
    now=datetime.now(timezone.utc);out=[]
    def add(key,title,detail,kind,r,severity='Atenção'):
        out.append({'id':hashlib.sha256(key.encode()).hexdigest()[:24],'name':title,'detail':detail,'kind':kind,'record':r['id'],'severity':severity})
    def num(v,default):
        try:return float(v)
        except (ValueError,TypeError):return default
    def expiry(k,field,days=30):
        for r in records(c,k):
            if r.get('status') in ('Cancelado','Encerrado','Revogado','Renovado','Resolvido','Finalizado em OS','Concluído','Devolvido','Recebido','Finalizado'):continue
            try:n=(date.fromisoformat(r[field][:10])-now.astimezone(access.SAO_PAULO).date()).days
            except (ValueError,KeyError,TypeError):continue
            if n<=days:add(k+r['id']+r[field],r.get('name') or k,('Vencido há '+str(-n)+' dias') if n<0 else ('Vence em '+str(n)+' dias'),k,r,'Crítico' if n<0 else 'Atenção')
    if access.can(a,'clients'):
        import licensing_tools as lc
        for r in lc.monitor(c,records,False):
            if r.get('type')!='Licença':continue
            try:n=(date.fromisoformat(r['expiry'])-now.astimezone(access.SAO_PAULO).date()).days
            except (ValueError,TypeError):continue
            if n<=30:
                scope=r.get('licenseScope') or 'Terminal'
                add('lic'+r['id']+r['expiry'],r.get('systemName') or r.get('houseName') or 'Licença',('Vencido há '+str(-n)+' dias' if n<0 else 'Vence em '+str(n)+' dias')+' · por '+scope,'clients' if scope=='CNPJ' else r['kind'],{'id':r['client'] if scope=='CNPJ' else r['record']},'Crítico' if n<0 else 'Atenção')
        expiry('contracts','expiry');expiry('certissued','expiry')
        for r in records(c,'clients'):
            cert=r.get('certificate') or {}
            if isinstance(cert,dict) and cert.get('expires'):
                try:n=(date.fromisoformat(cert['expires'])-now.astimezone(access.SAO_PAULO).date()).days
                except (ValueError,TypeError):continue
                if n<=30:add('cert'+r['id']+cert['expires'],r.get('name','Cliente'),f'Certificado A1: {n} dias restantes','clients',r,'Crítico' if n<0 else 'Atenção')
        enrolled={x[0] for x in c.execute('SELECT machine FROM agent_keys')}
        for r in records(c,'machines'):
            if r['id'] not in enrolled or maintenance(r,now):continue
            t=r.get('telemetry') or {};name=r.get('name','Terminal')
            def alert(code,detail,critical=False):add('agent'+r['id']+code,name,detail,'machines',r,'Crítico' if critical else 'Atenção')
            try:
                stamp=datetime.fromisoformat(r['lastSeen']);stamp=stamp if stamp.tzinfo else stamp.replace(tzinfo=timezone.utc)
                age=(now-stamp).total_seconds()/60
            except (KeyError,ValueError,TypeError):age=999999
            if agent_status(r,True,config,now)=='Offline':alert('offline','Terminal offline · '+str(r.get('terminal') or name)+' · última comunicação: '+str(r.get('lastSeen') or 'Nunca conectou'),True)
            for x in t.get('volumes',[]) or []:
                if isinstance(x,dict) and x.get('freePercent') is not None and num(x['freePercent'],100)<=num(config.get('agentDisk'),15):alert('volume'+str(x.get('name')),f"Pouco espaço: {x.get('name')} · {x.get('freePercent')}%",True)
            for x in t.get('disks',[]) or []:
                if not isinstance(x,dict):continue
                health=str(x.get('health','')).lower()
                if health in ('warning','unhealthy','failed'):alert('disk'+str(x.get('model')),f"Disco {x.get('model')}: {x.get('health')}",True)
                if num(x.get('temperatureC'),0)>=60:alert('temperature'+str(x.get('model')),f"Temperatura elevada: {x.get('temperatureC')} °C")
                if num(x.get('wearPercent'),0)>=90:alert('wear'+str(x.get('model')),f"Desgaste reportado: {x.get('wearPercent')}%")
            for x in t.get('services',[]) or []:
                if isinstance(x,dict) and x.get('status')!='Running':alert('service'+str(x.get('name')),f"Serviço {x.get('name')}: {x.get('status')}",True)
            if num(t.get('ramFreePercent'),100)<10:alert('ram','Memória livre abaixo de 10%')
            for x in t.get('network',[]) or []:
                if isinstance(x,dict) and x.get('status')=='Offline':alert('network'+str(x.get('ip'))+':'+str(x.get('port')),f"Rede: {x.get('name')} ({x.get('ip')}) sem resposta",True)
            for x in t.get('backups',[]) or []:
                if isinstance(x,dict) and (x.get('ageHours') is None or num(x.get('ageHours'),999999)>num(config.get('agentBackup'),24)):alert('backup'+str(x.get('label')),f"Backup {x.get('label')}: ausente, inacessível ou desatualizado",True)
    if access.can(a,'support'):
        expiry('tickets','deadline',0)
        for r in records(c,'tickets'):
            if r.get('status') in ('Resolvido','Cancelado','Finalizado em OS') or not r.get('slaUntil'):continue
            try:due=datetime.fromisoformat(r['slaUntil'])
            except ValueError:continue
            if due<=now:add('sla-time'+r['id'],r.get('name','Atendimento'),'SLA em horas vencido','tickets',r,'Crítico')
    if access.can(a,'stock'):
        expiry('equipment','returnDate',7);expiry('rmas','deadline',7)
        for r in records(c,'stocklots'):
            if num(r.get('quantity'),0)<=0 or not r.get('expiry'):continue
            try:n=(date.fromisoformat(r['expiry'])-now.astimezone(access.SAO_PAULO).date()).days
            except (ValueError,TypeError):continue
            if n<=30:add('lotexpiry'+r['id']+r['expiry'],r.get('name','Lote'),('Lote vencido há '+str(-n)+' dias' if n<0 else 'Validade do lote em '+str(n)+' dias')+' · saldo '+str(r['quantity']),'stocklots',r,'Crítico' if n<0 else 'Atenção')
        for r in records(c,'products'):
            if r.get('type')!='Serviço' and num(r.get('minimum'),0)>0 and num(r.get('quantity'),0)<=num(r.get('minimum'),0):add('stock'+r['id'],r.get('name','Produto'),'Estoque no mínimo ou abaixo','products',r)
    seen={x[0] for x in c.execute('SELECT note FROM note_seen WHERE login=? AND version=?',(a['login'],'alert'))}
    for x in out:x['ack']=x['id'] in seen
    # remove acknowledgement when condition resolves, so recurrence not suppressed
    active={x['id'] for x in out}
    for id in seen-active:c.execute('DELETE FROM note_seen WHERE login=? AND note=? AND version=?',(a['login'],id,'alert'))
    return out
