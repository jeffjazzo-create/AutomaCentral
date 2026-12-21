"""Controle de acesso local, sessões, auditoria e SMTP."""
import os, re, json, hmac, hashlib, secrets, sqlite3, time, base64, ssl, smtplib
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
try: SAO_PAULO=ZoneInfo("America/Sao_Paulo")
except ZoneInfoNotFoundError: SAO_PAULO=timezone(timedelta(hours=-3))
from email.message import EmailMessage
from pathlib import Path
from http.cookies import SimpleCookie
MODULES={k:[] for k in ['clients','support','stock','commercial','finance','staff','catalog','settings','notes','technical']}
PRESETS={"Administrador":dict.fromkeys(MODULES,2),"Atendimento":{"clients":2,"support":2,"catalog":1,"notes":2},"Técnico":{"clients":1,"support":2,"catalog":1,"stock":1,"notes":2},"Financeiro":{"clients":1,"commercial":1,"finance":2,"notes":2},"Consulta":dict.fromkeys(['clients','support','catalog','stock','commercial'],1)}
def permissions(role,p=None):
    src=(p or {}) if role=="Personalizado" else PRESETS.get(role,{})
    out={}
    for k in MODULES:
        try:out[k]=max(0,min(2,int(src.get(k,0))))
        except (ValueError,TypeError):out[k]=0
    return out
def now():return datetime.now(timezone.utc).isoformat()
def admin(a):return bool(a and a.get('role')=='Administrador')
def can(a,k,write=False):return bool(a and (a.get('owner') if k=='technical' else (admin(a) or a.get('perms',{}).get(k,0)>=(2 if write else 1))))
def owner():return {'login':'admin','name':'Proprietário','role':'Administrador','owner':True,'active':True,'perms':permissions('Administrador')}
def init(db):
    with sqlite3.connect(db) as c:
        c.execute("CREATE TABLE IF NOT EXISTS jj_users(login TEXT PRIMARY KEY,name TEXT NOT NULL,role TEXT NOT NULL,perms TEXT NOT NULL,active INTEGER NOT NULL,password TEXT NOT NULL,updated TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS ac_sessions(token TEXT PRIMARY KEY,login TEXT NOT NULL,expires REAL NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS jj_audit(id INTEGER PRIMARY KEY AUTOINCREMENT,at TEXT NOT NULL,actor TEXT NOT NULL,action TEXT NOT NULL,area TEXT NOT NULL,detail TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS jj_email(id INTEGER PRIMARY KEY,settings TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS ac_user_options(login TEXT PRIMARY KEY,employee TEXT,profile TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS ac_profiles(id TEXT PRIMARY KEY,name TEXT NOT NULL,perms TEXT NOT NULL)")
def valid_email(v):return bool(re.fullmatch(r'[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+',v) and len(v)<=254)
def passwd_hash(password,salt=None):
    salt=salt or secrets.token_bytes(16)
    return salt.hex()+':'+hashlib.pbkdf2_hmac('sha256',password.encode(),salt,310000).hex()
def check_hash(password,stored):
    try:return hmac.compare_digest(passwd_hash(password,bytes.fromhex(stored.split(':')[0])),stored)
    except Exception:return False
def user(db,login):
    if login=='admin':return owner()
    with sqlite3.connect(db) as c:r=c.execute("SELECT login,name,role,perms,active FROM jj_users WHERE login=?",(login,)).fetchone()
    if not r or not r[4]:return None
    with sqlite3.connect(db) as c:
        opt=c.execute("SELECT employee,profile FROM ac_user_options WHERE login=?",(login,)).fetchone()
        profile=c.execute("SELECT name,perms FROM ac_profiles WHERE id=?",(opt[1],)).fetchone() if opt and opt[1] else None
    perms=permissions("Personalizado",json.loads(profile[1])) if profile and r[2]=="Personalizado" else permissions(r[2],json.loads(r[3]))
    return {'login':r[0],'name':r[1],'role':r[2],'perms':perms,'active':True,'owner':False,'employee':opt[0] if opt else '', 'profile':opt[1] if opt else '', 'profileName':profile[0] if profile else ''}
def daily_password(instant=None):
    d=(instant or datetime.now(timezone.utc)).astimezone(SAO_PAULO)
    return str((d.day+d.month+d.year)*d.day)
def admin_expiry():
    t=datetime.now(SAO_PAULO)
    return min(time.time()+43200,(t.replace(hour=0,minute=0,second=0,microsecond=0)+timedelta(days=1)).timestamp())
def authenticate(db,login,password,admin_password=None):
    login=login.strip().lower()
    if len(password)>256:return None
    if login=='admin':return owner() if hmac.compare_digest(password.encode(),(admin_password or daily_password()).encode()) else None
    with sqlite3.connect(db) as c:r=c.execute('SELECT password,active FROM jj_users WHERE login=?',(login,)).fetchone()
    return user(db,login) if r and r[1] and check_hash(password,r[0]) else None
def token_digest(t):return hashlib.sha256(t.encode()).hexdigest()
def create_session(db,a,admin_password=None):
    token=secrets.token_urlsafe(32)
    with sqlite3.connect(db) as c:
        c.execute('DELETE FROM ac_sessions WHERE expires<?',(time.time(),))
        c.execute('INSERT INTO ac_sessions VALUES(?,?,?)',(token_digest(token),a['login'],admin_expiry() if a.get('owner') and not admin_password else time.time()+43200))
    return token
def cookie_value(headers):
    try:c=SimpleCookie(headers.get('Cookie',''));return c['ac_session'].value if 'ac_session' in c else ''
    except Exception:return ''
def session_actor(db,headers):
    token=cookie_value(headers)
    if not token:return None
    with sqlite3.connect(db) as c:r=c.execute('SELECT login FROM ac_sessions WHERE token=? AND expires>?',(token_digest(token),time.time())).fetchone()
    return user(db,r[0]) if r else None
def logout(db,headers):
    with sqlite3.connect(db) as c:c.execute('DELETE FROM ac_sessions WHERE token=?',(token_digest(cookie_value(headers)),))
def audit(db,a,action,area,detail=None,conn=None):
    args=(now(),a.get('login','serviço') if a else 'serviço',action,area,json.dumps(detail or {},ensure_ascii=False))
    if conn is not None:conn.execute('INSERT INTO jj_audit(at,actor,action,area,detail) VALUES(?,?,?,?,?)',args)
    else:
        with sqlite3.connect(db) as c:c.execute('INSERT INTO jj_audit(at,actor,action,area,detail) VALUES(?,?,?,?,?)',args)
def users(db):
    with sqlite3.connect(db) as c:r=c.execute('SELECT login,name,role,perms,active,updated FROM jj_users ORDER BY name').fetchall()
    with sqlite3.connect(db) as c:opts={x[0]:x[1:] for x in c.execute("SELECT login,employee,profile FROM ac_user_options")}
    return [owner()]+[{**(user(db,x[0]) or {'login':x[0],'name':x[1],'role':x[2],'perms':permissions(x[2],json.loads(x[3])),'active':False,'owner':False}), 'employee':opts.get(x[0],('',''))[0], 'profile':opts.get(x[0],('',''))[1], 'updated':x[5]} for x in r]
def save_user(db,a,p):
    login=str(p.get('login','')).strip().lower();name=str(p.get('name','')).strip()[:100];role=str(p.get('role',''));active=p.get('active') is not False;password=str(p.get('password',''))
    if not re.fullmatch(r'[a-z0-9_.@+-]{3,100}',login) or login=='admin' or not name or role not in [*PRESETS,'Personalizado']:raise ValueError('Conta inválida ou protegida.')
    if login==a['login'] and (role!='Administrador' or not active or password):raise ValueError('Sua conta: mantenha Administrador ativo e altere a senha em Minha senha.')
    perms=permissions(role,p.get('perms'))
    profile=str(p.get('profile') or '');employee=str(p.get('employee') or '')
    with sqlite3.connect(db) as c:
        if profile:
            if role!='Personalizado' or not c.execute("SELECT 1 FROM ac_profiles WHERE id=?",(profile,)).fetchone():raise ValueError("Perfil inválido")
        if not employee:raise ValueError('Vínculo a funcionário obrigatório')
        if not c.execute("SELECT 1 FROM records WHERE kind='employees' AND id=?",(employee,)).fetchone():raise ValueError("Funcionário inválido")
        if c.execute('SELECT 1 FROM ac_user_options WHERE employee=? AND login<>?',(employee,login)).fetchone():raise ValueError('Funcionário já vinculado a outro usuário')
        old=c.execute('SELECT password FROM jj_users WHERE login=?',(login,)).fetchone()
        if password and not 8<=len(password)<=256:raise ValueError('Senha deve ter de 8 a 256 caracteres.')
        if not old and not password:raise ValueError('Informe uma senha inicial.')
        digest=passwd_hash(password) if password else old[0]
        c.execute('INSERT INTO jj_users VALUES(?,?,?,?,?,?,?) ON CONFLICT(login) DO UPDATE SET name=excluded.name,role=excluded.role,perms=excluded.perms,active=excluded.active,password=excluded.password,updated=excluded.updated',(login,name,role,json.dumps(perms),int(active),digest,now()))
        c.execute("INSERT INTO ac_user_options VALUES(?,?,?) ON CONFLICT(login) DO UPDATE SET employee=excluded.employee,profile=excluded.profile",(login,employee,profile))
        if login!=a['login']:c.execute('DELETE FROM ac_sessions WHERE login=?',(login,))
        audit(db,a,'alterar acesso','usuários',{'login':login,'role':role,'active':active,'perms':perms,'senha_alterada':bool(password)},c)
def state_view(data,a):
    if admin(a):return data
    d=data or {};v={}
    for mod,keys in MODULES.items():
      for k in keys:
        if k=='company':v[k]=d.get(k,{}) if can(a,'settings') else {x:y for x,y in d.get(k,{}).items() if x in ('name','logo','city','address','phone','email','deposit','terms','themeNav','themeAccent','themeBg') or ((can(a,'finance') or can(a,'sales')) and x in ('pixKey','pixName','pixCity'))}
        elif k=='bot':v[k]=d.get(k,{}) if can(a,mod) else {}
        else:v[k]=d.get(k,[]) if can(a,mod) else []
    return v
def merge_state(old,incoming,a):
    if not isinstance(incoming,dict):raise ValueError('Dados inválidos.')
    if admin(a):return incoming
    out=dict(old)
    for mod,keys in MODULES.items():
        if not can(a,mod,True):continue
        for k in keys:
            if k not in incoming:continue
            if not isinstance(incoming[k],dict if k in ('bot','company') else list):raise ValueError('Dados inválidos.')
            out[k]=incoming[k]
    if can(a,'sales',True) and not can(a,'stock',True):
        previous={o.get('id'):o for o in old.get('orders',[])}
        if any(o.get('status')=='Concluído' and previous.get(o.get('id'),{}).get('status')!='Concluído' for o in out.get('orders',[])):raise PermissionError('Para concluir pedidos, também é necessária permissão de escrita no estoque.')
    return out
def diff_audit(old,new):
    changes=[]
    for mod,keys in MODULES.items():
      for k in keys:
        a,b=old.get(k),new.get(k)
        if a==b:continue
        if isinstance(a,list) or isinstance(b,list):
            aa={str(x.get('id')):x for x in (a if isinstance(a,list) else []) if isinstance(x,dict)};bb={str(x.get('id')):x for x in (b if isinstance(b,list) else []) if isinstance(x,dict)}
            for i,x in bb.items():
                if i not in aa:changes.append({'area':k,'action':'criar','id':i})
                elif aa[i]!=x:changes.append({'area':k,'action':'alterar','id':i,'fields':[f for f in set(aa[i])|set(x) if aa[i].get(f)!=x.get(f)][:30]})
            for i in aa.keys()-bb.keys():changes.append({'area':k,'action':'excluir','id':i})
        else:changes.append({'area':k,'action':'alterar','fields':[f for f in set(a or {})|set(b or {}) if (a or {}).get(f)!=(b or {}).get(f)] if isinstance(a or {},dict) and isinstance(b or {},dict) else []})
    return changes[:300]
def get_audit(db,before=0):
    with sqlite3.connect(db) as c:r=c.execute('SELECT id,at,actor,action,area,detail FROM jj_audit WHERE (?=0 OR id<?) ORDER BY id DESC LIMIT 100',(before,before)).fetchall()
    return [{'id':x[0],'at':x[1],'actor':x[2],'action':x[3],'area':x[4],'detail':json.loads(x[5])} for x in r]
def email_config(db):
    with sqlite3.connect(db) as c:r=c.execute('SELECT settings FROM jj_email WHERE id=1').fetchone()
    data=json.loads(r[0]) if r else {};return {**data,'provider':'smtp','configured':bool(data.get('host') and data.get('fromEmail') and (not data.get('username') or os.getenv('JJ_SMTP_PASSWORD')))}
def save_email(db,a,p):
    config={'provider':'smtp','fromName':str(p.get('fromName',''))[:100],'fromEmail':str(p.get('fromEmail','')).strip().lower(),'replyTo':str(p.get('replyTo','')).strip().lower(),'host':str(p.get('host','')).strip(),'port':int(p.get('port',587)),'security':str(p.get('security','STARTTLS')),'username':str(p.get('username',''))[:254]}
    if not valid_email(config['fromEmail']) or (config['replyTo'] and not valid_email(config['replyTo'])) or not re.fullmatch(r'[a-zA-Z0-9.-]{1,253}',config['host']) or config['security'] not in ('STARTTLS','SSL/TLS') or not 1<=config['port']<=65535:raise ValueError('Configuração SMTP inválida. Use TLS e um remetente válido.')
    with sqlite3.connect(db) as c:
        c.execute('INSERT INTO jj_email VALUES(1,?) ON CONFLICT(id) DO UPDATE SET settings=excluded.settings',(json.dumps(config),))
        audit(db,a,'configurar','e-mail',{},c)
def send_email(db,a,p):
    to=str(p.get('to','')).strip().lower();subject=str(p.get('subject','')).strip()[:180];body=str(p.get('body','')).strip()[:20000];cfg=email_config(db)
    if not valid_email(to) or not subject or not body or '\n' in subject or '\r' in subject:return {'error':'Destinatário, assunto ou mensagem inválido.'},400
    if not cfg['configured']:return {'error':'Configure o SMTP e, se exigir autenticação, JJ_SMTP_PASSWORD no servidor.'},503
    try:
        msg=EmailMessage();msg['From']=(cfg.get('fromName','').replace('\r','').replace('\n','')+' <'+cfg['fromEmail']+'>') if cfg.get('fromName') else cfg['fromEmail'];msg['To']=to;msg['Subject']=subject
        if cfg.get('replyTo'):msg['Reply-To']=cfg['replyTo']
        msg.set_content(body);context=ssl.create_default_context()
        smtp=smtplib.SMTP_SSL(cfg['host'],cfg['port'],timeout=20,context=context) if cfg['security']=='SSL/TLS' else smtplib.SMTP(cfg['host'],cfg['port'],timeout=20)
        with smtp:
            if cfg['security']=='STARTTLS':smtp.ehlo();smtp.starttls(context=context);smtp.ehlo()
            if cfg.get('username'):smtp.login(cfg['username'],os.getenv('JJ_SMTP_PASSWORD',''))
            rejected=smtp.send_message(msg)
            if rejected:raise RuntimeError('rejected')
        audit(db,a,'e-mail aceito','e-mail',{'reference':str(p.get('reference',''))[:120]});return {'ok':True},200
    except Exception:
        audit(db,a,'falha no envio','e-mail',{'reference':str(p.get('reference',''))[:120]});return {'error':'O servidor SMTP não aceitou a mensagem. Confira rede, TLS, remetente e credenciais.'},502
LOGIN_HTML='''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Jellyjazzo - Entrar</title><style>body{margin:0;background:#f2f5fa;font:16px system-ui;color:#26384d;display:grid;place-items:center;min-height:100vh}main{background:white;padding:30px;width:min(360px,85vw);border:1px solid #dce5ee;border-radius:12px;box-shadow:0 8px 35px #26374a19}h1{margin:0;font-size:24px}label{display:block;margin:16px 0 5px}input{box-sizing:border-box;width:100%;padding:12px;border:1px solid #cbd7e4;border-radius:6px;font:inherit}button{margin-top:18px;width:100%;padding:12px;border:0;border-radius:6px;background:#327db6;color:white;font:inherit;cursor:pointer}#error{color:#b43d48}</style><main><h1>Jellyjazzo Gestão</h1><p>Entre com sua conta</p><form id="login"><label for="user">Usuário</label><input id="user" autocomplete="username" required><label for="password">Senha</label><input id="password" type="password" autocomplete="current-password" required><button>Entrar</button><p id="error"></p></form></main><script>document.getElementById("login").onsubmit=async(e)=>{e.preventDefault();let r=await fetch("/api/login",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({login:document.getElementById("user").value,password:document.getElementById("password").value})});let x=await r.json();if(r.ok)location.reload();else document.getElementById("error").textContent=x.error||"Acesso negado.";}</script></html>'''.encode('utf-8')

def profiles(db):
    with sqlite3.connect(db) as c:return [{'id':x[0],'name':x[1],'perms':json.loads(x[2])} for x in c.execute("SELECT id,name,perms FROM ac_profiles ORDER BY name")]
def save_profile(db,a,p):
    if not admin(a):raise PermissionError("Administrador necessário")
    id=str(p.get('id') or secrets.token_hex(16));name=str(p.get('name','')).strip()[:100]
    if not name:raise ValueError("Informe o nome do perfil")
    perms=permissions("Personalizado",p.get('perms'));perms['technical']=0
    with sqlite3.connect(db) as c:
        c.execute("INSERT INTO ac_profiles VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,perms=excluded.perms",(id,name,json.dumps(perms)))
        audit(db,a,'salvar perfil','usuários',{'id':id,'name':name},c)
    return {'id':id,'name':name,'perms':perms}
