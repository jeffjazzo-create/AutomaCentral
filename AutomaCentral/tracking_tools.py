"""Consent-based visit tracking. Mobile token is scoped to a single visit."""
import hashlib, secrets, time, math, json, re
import checklist_tools as checklist
from datetime import datetime, timezone
import access_local as access

PAIR_TTL=600
SESSION_TTL=12*3600
MAX_POINTS=1500

def init(c):
    c.execute("""CREATE TABLE IF NOT EXISTS mobile_tracking(
        digest TEXT PRIMARY KEY, visit TEXT NOT NULL, login TEXT NOT NULL,
        employee TEXT NOT NULL, state TEXT NOT NULL, expires REAL NOT NULL)""")

def workspace(c,v,get):
    client=get(c,'clients',v.get('client')) or {}
    os=get(c,'os',v.get('os')) or {}
    runs=[]
    for rec in c.execute("SELECT data FROM records WHERE kind='fieldruns'"):
        r=json.loads(rec[0])
        if r.get('technician')==v.get('technician') and r.get('client')==v.get('client') and (r.get('os')==v.get('os') if v.get('os') else not r.get('os')):
            runs.append({k:r.get(k) for k in ('id','name','status','sections','answers','updated')})
    kit=[]
    for rec in c.execute("SELECT data FROM records WHERE kind='kitbalances'"):
        b=json.loads(rec[0])
        if b.get('technician')!=v.get('technician') or float(b.get('quantity') or 0)<=0:continue
        p=get(c,'products',b['product']) or {};lot=get(c,'stocklots',b.get('lot')) or {}
        kit.append({'id':b['id'],'product':b['product'],'name':p.get('name','Produto'),'sku':p.get('sku'),'lot':lot.get('lot'),'serial':b.get('serial'),'quantity':b['quantity']})
    uses=[]
    for rec in c.execute("SELECT data FROM records WHERE kind='kituses'"):
        b=json.loads(rec[0])
        if b.get('technician')==v.get('technician') and b.get('os')==v.get('os'):
            uses.append({'name':(get(c,'products',b['product']) or {}).get('name'),'quantity':b['quantity'],'status':b.get('status'),'date':b.get('date')})
    expenses=[]
    for rec in c.execute("SELECT data FROM records WHERE kind='fieldexpenses'"):
        b=json.loads(rec[0])
        if b.get('technician')==v.get('technician') and b.get('visits')==v['id']:expenses.append({k:b.get(k) for k in ('name','amount','status','type')})
    return {'expenses':expenses[:100],'kit':kit[:500],'kituses':uses[:100],'visit':v['id'],'name':v.get('name'),'client':client.get('trade') or client.get('name'),'address':', '.join(str(client.get(k) or '') for k in ('address','city','state','cep')),'os':{k:os.get(k) for k in ('id','number','name','title','description','solution','status','posted')},'checklists':runs[:30]}
def batch_points(t,d):
    from datetime import datetime, timezone
    points=d.get('points')
    if not isinstance(points,list) or len(points)>120:raise ValueError('Lote de localização inválido')
    old=t.get('points',[]);seen={x.get('eventId') for x in old};start=datetime.fromisoformat(t['started']).timestamp()
    for p in points:
        event=str(p.get('eventId',''))
        if not re.fullmatch('[a-f0-9-]{36}',event):raise ValueError('Identificador de localização inválido')
        if event in seen:continue
        lat,lon,acc=(float(p[k]) for k in ('lat','lon','accuracy'));captured=float(p['capturedAt'])/1000
        if not all(math.isfinite(x) for x in (lat,lon,acc,captured)) or not -90<=lat<=90 or not -180<=lon<=180 or not 0<=acc<=100000 or captured<start-120 or captured>time.time()+120 or captured>t.get('expiresAt',time.time()):raise ValueError('Localização ou horário inválido')
        old.append({'lat':lat,'lon':lon,'accuracy':acc,'at':datetime.fromtimestamp(captured,timezone.utc).isoformat(),'receivedAt':access.now(),'eventId':event});seen.add(event)
    t['points']=sorted(old,key=lambda x:x.get('at',''))[-MAX_POINTS:]
def field_sync(c,v,d,get,save,a,audit,store_photo=None,kit_apply=None):
    event=str(d.get('eventId',''))
    if not re.fullmatch('[a-f0-9-]{36}',event):raise ValueError('Identificador inválido')
    prior=get(c,'mobileevents',event)
    if prior:
        if prior.get('visit')!=v['id'] or prior.get('kind')!=d.get('kind'):raise PermissionError('Evento de outra visita')
        return
    kind=d.get('kind')
    if kind=='note':
        note=str(d.get('note') or '').strip()[:4000]
        if not note:raise ValueError('Informe observação')
        notes=v.get('mobileNotes',[]);notes.append({'note':note,'at':access.now(),'operator':a['login']});v['mobileNotes']=notes[-100:]
        save(c,'visits',v);audit(c,a,'observação móvel','visits',v)
    elif kind=='checklist':
        r=get(c,'fieldruns',d.get('id'))
        if not r or r.get('client')!=v.get('client') or r.get('technician')!=v.get('technician') or (r.get('os') or '')!=(v.get('os') or '') or r.get('status')=='Concluído':raise PermissionError('Checklist fora da visita ou concluído')
        if d.get('baseUpdated')!=r.get('updated'):raise ValueError('Checklist alterado no servidor. Revise antes de sincronizar.')
        complete=d.get('complete') is True
        photos=d.get('photos') or {}
        if not isinstance(photos,dict) or len(photos)>100:raise ValueError('Fotos inválidas')
        qids={q['id'] for sec in r['sections'] for q in sec['items']}
        staged=[];total=0
        for qid,images in photos.items():
            if qid not in qids or not isinstance(images,list):raise ValueError('Item de foto inválido')
            ans=r.setdefault('answers',{}).setdefault(qid,{'value':'','note':'','photos':[]})
            if len(images)+len(ans['photos'])>5:raise ValueError('Limite de cinco fotos por item')
            for raw in images:
                total+=len(raw)
                if total>12_000_000 or len(staged)>=20 or store_photo is None:raise ValueError('Limite de fotos por sincronização')
                image=checklist.photo(raw);pid=secrets.token_hex(16);staged.append((pid,image));ans['photos'].append(pid)
        r['answers']=checklist.answers(r,d.get('answers',{}),complete)
        for pid,image in staged:store_photo(c,pid,r['id'],image)
        r['status']='Concluído' if complete else 'Em andamento'
        if complete:r['completedAt']=access.now()
        save(c,'fieldruns',r);audit(c,a,'checklist móvel','fieldruns',r)
    elif kind=='expense':
        from os_tools import cash
        typ=d.get('type');name=str(d.get('name','')).strip()[:200];amount=cash(d.get('amount'))
        if typ not in ('Estacionamento','Almoço','Pedágio','Combustível','Transporte','Outros') or not name or amount<=0:raise ValueError('Informe tipo, descrição e valor positivo')
        r=save(c,'fieldexpenses',{'name':name,'amount':str(amount),'type':typ,'notes':str(d.get('notes',''))[:1000],'client':v['client'],'technician':v['technician'],'os':v.get('os'),'visits':v['id'],'date':access.now()[:10],'status':'Pendente'})
        audit(c,a,'gasto móvel em campo','fieldexpenses',r)
    elif kind=='kit-use':
        if not kit_apply or not v.get('os'):raise ValueError('Visita sem OS vinculada')
        kit_apply(c,v,d,a)
    else:raise ValueError('Operação móvel inválida')
    save(c,'mobileevents',{'id':event,'visit':v['id'],'kind':kind})
def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()

def stop(c, v, save):
    t=v.get('tracking')
    if t and t.get('active'):
        t={**t,'active':False,'ended':access.now()}
        v['tracking']=t
        save(c,'visits',v)
    c.execute('DELETE FROM mobile_tracking WHERE visit=?',(v['id'],))

def check_visit(v,a,enabled=True):
    if not v or not a.get('employee') or v.get('technician')!=a['employee']:
        raise PermissionError('Somente o técnico atribuído pode iniciar o compartilhamento')
    if not enabled or v.get('status')!='Em visita':
        raise PermissionError('A visita precisa estar em andamento e a localização habilitada')

def issue(c,v,a,enabled):
    check_visit(v,a,enabled)
    if (v.get('tracking') or {}).get('active'):
        raise ValueError('Encerre o rastreamento atual antes de parear outro aparelho')
    c.execute('DELETE FROM mobile_tracking WHERE expires<=?',(time.time(),))
    c.execute("DELETE FROM mobile_tracking WHERE employee=? AND state='pending'",(a['employee'],))
    if c.execute("SELECT 1 FROM mobile_tracking WHERE employee=? AND state='active' AND expires>?",(a['employee'],time.time())).fetchone():
        raise ValueError('Encerre primeiro o rastreamento da outra visita')
    token=secrets.token_urlsafe(32)
    c.execute('INSERT INTO mobile_tracking VALUES(?,?,?,?,?,?)',(digest(token),v['id'],a['login'],a['employee'],'pending',time.time()+PAIR_TTL))
    return {'token':token,'expiresIn':PAIR_TTL,'visit':v['id']}

def append_point(track,d):
    try:lat,lon,acc=(float(d[k]) for k in ('lat','lon','accuracy'))
    except (ValueError,TypeError,KeyError):raise ValueError('Localização inválida')
    if not all(math.isfinite(x) for x in (lat,lon,acc)) or not -90<=lat<=90 or not -180<=lon<=180 or not 0<=acc<=100000:
        raise ValueError('Localização inválida')
    points=track.get('points',[])
    if points and (datetime.now(timezone.utc)-datetime.fromisoformat(points[-1]['at'])).total_seconds()<20:return
    track['points']=(points+[{'lat':lat,'lon':lon,'accuracy':acc,'at':access.now()}])[-MAX_POINTS:]

def mobile(c,token,d,user_for,get,save,enabled,audit,store_photo=None,kit_apply=None):
    if not 35<=len(token)<=100:raise PermissionError('Código inválido ou encerrado')
    key=digest(token)
    rec=c.execute('SELECT * FROM mobile_tracking WHERE digest=? AND expires>?',(key,time.time())).fetchone()
    if not rec:raise PermissionError('Código expirado ou compartilhamento encerrado')
    v=get(c,'visits',rec['visit'])
    a=user_for(rec['login'])
    if not a or not access.can(a,'support',True) or a.get('employee')!=rec['employee']:
        raise PermissionError('Conta desativada ou sem autorização')
    action=d.get('action')
    t=(v or {}).get('tracking') or {}
    if action=='stop':
        if rec['state']=='active' and v and t.get('mobileSession')==key[:16]:
            stop(c,v,save);audit(c,a,'encerrar rastreio Android','visits',v)
        else:c.execute('DELETE FROM mobile_tracking WHERE digest=?',(key,))
        return {'ok':True,'active':False}
    check_visit(v,a,enabled)
    if action=='start':
        if rec['state']!='pending' or t.get('active'):
            raise PermissionError('Código já utilizado ou visita com rastreamento ativo')
        if c.execute("SELECT 1 FROM mobile_tracking WHERE employee=? AND state='active' AND expires>?",(a['employee'],time.time())).fetchone():
            raise PermissionError('Já existe outro rastreamento ativo')
        expiry=time.time()+SESSION_TTL
        c.execute("UPDATE mobile_tracking SET state='active',expires=? WHERE digest=?",(expiry,key))
        v['tracking']={'active':True,'started':access.now(),'lastSeen':access.now(),'mode':'android','mobileSession':key[:16],'expiresAt':expiry,'points':t.get('points',[])[-MAX_POINTS:]}
        save(c,'visits',v);audit(c,a,'iniciar rastreio Android','visits',v)
        return {'ok':True,'active':True,'expiresIn':SESSION_TTL,'visit':v['id'],'workspace':workspace(c,v,get)}
    if rec['state']!='active' or not t.get('active') or t.get('mode')!='android' or t.get('mobileSession')!=key[:16]:
        raise PermissionError('Rastreamento não ativo')
    if action=='point':append_point(t,d)
    elif action=='batch':batch_points(t,d)
    elif action=='field-sync':field_sync(c,v,d,get,save,a,audit,store_photo,kit_apply)
    elif action not in ('heartbeat','workspace'):raise ValueError('Ação inválida')
    t['lastSeen']=access.now();v['tracking']=t;save(c,'visits',v)
    return {'ok':True,'active':True,'expiresIn':max(0,int(rec['expires']-time.time())),**({'workspace':workspace(c,v,get)} if action in ('workspace','field-sync') else {})}
