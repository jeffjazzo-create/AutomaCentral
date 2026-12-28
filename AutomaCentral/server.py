#!/usr/bin/env python3
"""AutomaCentral: servidor local baseado na arquitetura Jellyjazzo 1.9."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse,parse_qs,quote
from datetime import datetime,timezone,timedelta,date
import license_tool, calendar, os_tools, re, urllib.request, urllib.error
import argparse,sqlite3,json,os,uuid,secrets,hashlib,ssl,time,threading,tempfile,base64,hmac,mimetypes,subprocess
import checklist_tools as checklist, stock_tools as stock, xml_products, client_task_tools
import tracking_tools as tracking, label_tools as labels
import commercial_tools as commerce, monitoring_tools as monitor, finance_tools as fin, bulk_tools as bulk
import operations64 as ops64
import restore_tools as restore
import drive_direct, purchase_tools as purchases, automation_tools as automations, knowledge_ai, agent_tools
import warehouse_tools as wh, return_tools, print_tools, licensing_tools as lc, terminal_tools, route_tools
import access_local as access,backup_local,drive_backup,point_tools,point_grid,math
ROOT=Path(__file__).resolve().parent
DATA=Path(os.getenv('AC_DATA',str(ROOT/'dados'))).resolve();DATA.mkdir(parents=True,exist_ok=True)
FILES=DATA/'anexos';FILES.mkdir(exist_ok=True)
DB=DATA/'automacentral.sqlite3'
drive_backup.CONFIG=DATA/'drive-backup.json'
AREAS={k:v for v,keys in {
 'clients':'clients machines systems cnpjlicenses contracts accountants resellers contacts certissued equipmenthistory networkmaps licensingrules',
 'support':'tickets os tasks clienttasks events visits knowledge maintenance fees checklists fieldtemplates fieldruns fieldexpenses',
 'stock':'products suppliers stockmoves inventories equipment stocklots lotmoves kitbalances kituses stocklosses productcategories productdepartments purchases purchasesuggestions rmas warehouses warehousebalances stocktransfers',
 'commercial':'quotes orders sales opportunities salesreturns printjobs',
 'finance':'receivables payables payments monthly paymentmethods cashmoves cashsessions dayclosings financialcategories costcenters bankaccounts banktransactions recurring salesgoals',
 'staff':'employees punches schedules scales justifications bankadjust',
 'catalog':'houses versions softwares terminaltypes remoteproviders categories tags',
 'notes':'notes',
 'settings':'company automationrules automationevents',
 'technical':'license'
}.items() for k in keys.split()}
def db():
 c=sqlite3.connect(DB,timeout=20);c.row_factory=sqlite3.Row;return c
def init():
 access.init(DB)
 with db() as c:
  c.executescript('''CREATE TABLE IF NOT EXISTS records(kind TEXT,id TEXT,data TEXT,PRIMARY KEY(kind,id));
  CREATE TABLE IF NOT EXISTS attachments(id TEXT PRIMARY KEY,client TEXT,name TEXT,created TEXT,kind TEXT);
  CREATE TABLE IF NOT EXISTS agent_keys(machine TEXT PRIMARY KEY,digest TEXT);
  CREATE TABLE IF NOT EXISTS config(key TEXT PRIMARY KEY,value TEXT);
  CREATE TABLE IF NOT EXISTS adjustments(inventory TEXT PRIMARY KEY);
  CREATE TABLE IF NOT EXISTS preventive_history(id TEXT PRIMARY KEY,data TEXT NOT NULL,active INTEGER NOT NULL,first_seen TEXT,last_seen TEXT);
  CREATE TABLE IF NOT EXISTS portal_keys(client TEXT PRIMARY KEY,digest TEXT UNIQUE);
  CREATE TABLE IF NOT EXISTS note_seen(login TEXT,note TEXT,version TEXT,PRIMARY KEY(login,note));''')
  tracking.init(c)
  if not c.execute("SELECT 1 FROM config WHERE key='installation'").fetchone():c.execute('INSERT INTO config VALUES(?,?)',('installation',str(uuid.uuid4())))
  if not c.execute("SELECT 1 FROM jj_users WHERE login='central'").fetchone():
   c.execute("INSERT INTO jj_users VALUES(?,?,?,?,?,?,?)",('central','Central','Administrador','{}',1,access.passwd_hash('12345678'),access.now()))
  for k,rows in {'company':[{'id':'company','name':'AutomaCentral','accent':'#3377e8','nav':'#17243a','footer':'Sim','location':'Não','timeclock':'Não','keep':'10','hours':'24'}],'remoteproviders':[{'name':'AnyDesk','template':'anydesk://{id}'},{'name':'HopToDesk','template':'hoptodesk://{id}'}]}.items():
   if not c.execute('SELECT 1 FROM records WHERE kind=?',(k,)).fetchone():
    for row in rows:save(c,k,row)
  for kind,field in [('productcategories','category'),('productdepartments','department')]:
   present={x['name'].casefold() for x in records(c,kind)}
   for product in records(c,'products'):
    label=str(product.get(field) or '').strip()
    if label and label.casefold() not in present:
     save(c,kind,{'name':label});present.add(label.casefold())
  if not get(c,'warehouses',wh.MAIN):save(c,'warehouses',{'id':wh.MAIN,'name':'Principal'})
  commerce.seed(c,records,save)
  for remote in records(c,'remoteproviders'):
   if remote.get('name','').casefold()=='anydesk' and remote.get('template')=='anydesk:{id}':
    remote['template']='anydesk://{id}';save(c,'remoteproviders',remote)
  if not any(m.get('name')=='A prazo' for m in records(c,'paymentmethods')):
   save(c,'paymentmethods',{'name':'A prazo','physical':'Não','status':'Ativo','condition':'A prazo','installments':1})
  fin.seed(c,records,save)
  ops64.migrate_ticket_os(c,records,get,save)
  for m in records(c,'machines'):
   if m.get('tags'):normalize_tags(c,m)
def records(c,k):
 return [json.loads(r['data']) for r in c.execute('SELECT data FROM records WHERE kind=? ORDER BY rowid DESC',(k,))]
def get(c,k,id):
 r=c.execute('SELECT data FROM records WHERE kind=? AND id=?',(k,id)).fetchone()
 return json.loads(r[0]) if r else None
def save(c,k,row):
 row=dict(row);row['id']=str(row.get('id') or uuid.uuid4());row['updated']=access.now()
 c.execute('INSERT INTO records VALUES(?,?,?) ON CONFLICT(kind,id) DO UPDATE SET data=excluded.data',(k,row['id'],json.dumps(row,ensure_ascii=False)));return row
def number(v):
 return float(v or 0)
def client_ref(k,r):
 return r.get('client') or (r.get('id') if k=='clients' else '')
def public_row(k,r,a):
 r=dict(r)
 if k in ('clients','company'):r['geoVerified']=bool(route_tools.trusted(r))
 if k=='networkmaps':
  r['nodes']=[dict(n) for n in r.get('nodes',[])]
  for n in r['nodes']:
   secret=n.pop('wifiPasswordEnc',None)
   n.pop('wifiPassword',None)
   if secret and access.can(a,'clients'):
    try:n['wifiPassword']=cipher().decrypt(secret.encode()).decode()
    except Exception:n['wifiPasswordUnavailable']=True
 if k=='machines' and not access.can(a,'technical'):r.pop('agentToken',None)
 if k=='visits' and r.get('tracking'):
  if not access.admin(a) and r.get('technician')!=a.get('employee'):r.pop('tracking',None)
  else:r['tracking']={k:v for k,v in r['tracking'].items() if k!='mobileSession'}
 return r
def move(c,product,quantity,reason,source,a,chosen=None,warehouse=None):
 p=get(c,'products',product)
 if not p:raise ValueError('Produto não encontrado')
 warehouse=wh.valid(c,get,warehouse or wh.location(get(c,'stocklots',chosen) or {}))
 after=number(p.get('quantity'))+quantity
 local=wh.balance(c,records,p,warehouse)+wh.D(quantity)
 negative=(warehouse==wh.MAIN and reason in ('sales','os') and (get(c,'company','company') or {}).get('blockNegativeStock','Sim')=='Não' and not chosen and p.get('serialControl')!='Sim' and not any(x.get('product')==product for x in records(c,'stocklots')))
 if local<0 and quantity<0 and not negative:raise ValueError('Estoque insuficiente: movimentação deixaria saldo negativo')
 allocations=([{'lot':'','quantity':str(-quantity),'serial':''}] if negative and local<0 else stock.consume(c,records,get,save,product,__import__('decimal').Decimal(str(-quantity)),source,a,chosen,warehouse,reason in ('sales','os'))) if quantity<0 else []
 wh.adjust(c,get,save,product,warehouse,quantity)
 p['quantity']=after;save(c,'products',p)
 return save(c,'stockmoves',{'product':product,'quantity':quantity,'reason':reason,'source':source,'lots':allocations,'warehouse':warehouse,'date':commerce.today(),'operator':a['login']})
def apply_inventory(c,id,a):
 row=get(c,'inventories',id)
 if not row:raise ValueError('Contagem inexistente')
 if c.execute('SELECT 1 FROM adjustments WHERE inventory=?',(id,)).fetchone():raise ValueError('Contagem já aplicada')
 p=get(c,'products',row.get('product'))
 if not p:raise ValueError('Produto inexistente')
 if any(x.get('product')==p['id'] and wh.D(x['quantity'])!=0 for x in records(c,'warehousebalances')):raise ValueError('Transfira os saldos ao depósito principal antes do inventário global; use contagem por lote quando aplicável')
 if p.get('serialControl')=='Sim' or any(x.get('product')==p['id'] and number(x.get('quantity'))>0 for x in records(c,'stocklots')):raise ValueError('Use inventário por lote/série para item rastreado')
 if number(p.get('quantity'))!=number(row.get('expected')):raise ValueError('Saldo mudou desde a contagem. Refazer a conferência.')
 actual=number(row.get('counted'))
 if actual<0:raise ValueError('Contagem negativa')
 move(c,p['id'],actual-number(p.get('quantity')),'Ajuste de inventário',id,a)
 c.execute('INSERT INTO adjustments VALUES(?)',(id,));row['status']='Aplicado';save(c,'inventories',row);return row
def audit(c,a,action,k,row):
 access.audit(DB,a,action,k,{'id':row.get('id'),'client':client_ref(k,row)},c)
def settle_row(c,a,k,row,d):
 if not row or row.get('status') in ['Pago','Cancelado']:raise ValueError('Lançamento não elegível')
 amount=float(os_tools.cash(d.get('amount')));balance=round(number(row.get('amount'))+number(row.get('interest'))-number(row.get('discount'))-number(row.get('paid')),2)
 if amount<=0 or amount>balance:raise ValueError('Valor deve ser positivo e não ultrapassar o saldo')
 movement=commerce.ledger(c,records,get,save,a,amount,'Entrada' if k=='receivables' else 'Saída',row.get('name','Baixa'),d.get('method'),row['id'],k)
 account=d.get('account') or row.get('account')
 if account and not get(c,'bankaccounts',account):raise ValueError('Conta bancária inválida')
 if account and movement.get('physical'):raise ValueError('Dinheiro não movimenta conta bancária')
 movement['account']=account;save(c,'cashmoves',movement)
 row['paid']=round(number(row.get('paid'))+amount,2);row['status']='Pago' if amount==balance else 'Parcial';save(c,k,row)
 save(c,'payments',{'client':row.get('client'),'source':row['id'],'kind':k,'amount':amount,'date':commerce.today(),'method':d.get('method'),'operator':a['login']});audit(c,a,'baixar lançamento',k,row)
 return row
def company():
 with db() as c:return get(c,'company','company') or {}
def keyfile():
 f=DATA/'vault.key'
 if not f.exists():
  from cryptography.fernet import Fernet
  fd=os.open(f,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
  with os.fdopen(fd,'wb') as out:out.write(Fernet.generate_key())
 return f.read_bytes()
def cipher():
 from cryptography.fernet import Fernet
 return Fernet(keyfile())
def cert_info(raw,password,cnpj):
 from cryptography.hazmat.primitives.serialization.pkcs12 import load_key_and_certificates
 from cryptography.x509.oid import NameOID
 import re
 try:key,cert,chain=load_key_and_certificates(raw,password.encode())
 except ValueError:raise ValueError('Senha do certificado incorreta ou arquivo PFX/P12 inválido')
 if not key or not cert:raise ValueError('Certificado A1 sem chave privada')
 # ICP-Brasil CNPJ otherName, DER raw digits; subject CN fallback.
 ids=[]
 from cryptography import x509
 try:
  for other in cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(x509.OtherName):
   if other.type_id.dotted_string=='2.16.76.1.3.3':ids+=re.findall(r'\d{14}',other.value.decode('latin1'))
 except x509.ExtensionNotFound:pass
 for attr in cert.subject.get_attributes_for_oid(NameOID.COMMON_NAME):ids+=re.findall(r'\d{14}',attr.value)
 target=re.sub(r'\D','',cnpj or '')
 if len(target)!=14 or target not in ids:raise ValueError('CNPJ não confirmado no certificado')
 expiry=cert.not_valid_after_utc
 if expiry<=datetime.now(timezone.utc):raise ValueError('Certificado vencido')
 if cert.not_valid_before_utc>datetime.now(timezone.utc):raise ValueError('Certificado ainda não válido')
 return {'cnpj':target,'subject':cert.subject.rfc4514_string(),'issuer':cert.issuer.rfc4514_string(),'expires':expiry.date().isoformat()}
def cert_export(raw,password,cnpj):
 from cryptography.hazmat.primitives.serialization import BestAvailableEncryption
 from cryptography.hazmat.primitives.serialization.pkcs12 import load_key_and_certificates,serialize_key_and_certificates
 info=cert_info(raw,password,cnpj)
 key,cert,chain=load_key_and_certificates(raw,password.encode())
 return serialize_key_and_certificates(info['cnpj'].encode(),key,cert,chain,BestAvailableEncryption(b'12345678'))
def contract_finance(c,row,a):
 if row.get('status')!='Ativo' or not row.get('generateFinance') or row.get('billingCycle'):return 0
 if not access.can(a,'finance',True):raise PermissionError('Permissão financeira necessária para gerar cobranças')
 qty=int(row.get('quantity') or 1);amount=os_tools.cash(row.get('amount'));start=datetime.fromisoformat(row.get('date') or '').date()
 if not 1<=qty<=120 or amount<=0:raise ValueError('Informe 1 a 120 parcelas e valor positivo')
 if not get(c,'clients',row.get('client')):raise ValueError('Selecione o cliente')
 existing={r.get('planIndex') for r in records(c,'receivables') if r.get('plan')==row['id']}
 count=0
 for i in range(qty):
  if i+1 in existing:continue
  n=start.month-1+i;y=start.year+n//12;m=n%12+1;due=start.replace(year=y,month=m,day=min(start.day,calendar.monthrange(y,m)[1]))
  save(c,'receivables',{'client':row['client'],'name':f"{row['name']} ({i+1}/{qty})",'group':'Contrato','date':due.isoformat(),'amount':float(amount),'paid':0,'status':'Pendente','method':row.get('method') or 'Pix','boletoStatus':'A emitir' if row.get('method')=='Boleto' else '', 'plan':row['id'],'planIndex':i+1});count+=1
 return count
ATTEMPTS={}
def local_backup(force=False):
 cfg=company();hours=max(1,min(720,int(cfg.get('hours') or 24)));keep=max(1,min(100,int(cfg.get('keep') or 10)))
 root=Path(cfg.get('backupFolder') or DATA/'backups').resolve();root.mkdir(parents=True,exist_ok=True)
 files=sorted(root.glob('automacentral-*.zip'),key=lambda p:p.stat().st_mtime,reverse=True)
 if force or not files or time.time()-files[0].stat().st_mtime>=hours*3600:
  target=root/('automacentral-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.zip')
  backup_local.make_backup(DB,FILES,target)
  for p in sorted(root.glob('automacentral-*.zip'),reverse=True)[keep:]:p.unlink()
  return str(target)
SHUTDOWN=threading.Event()
def loop():
 while not SHUTDOWN.is_set():
  try:
   with db() as c:
    now=access.now();items=monitor.alerts(c,records,access,{'login':'__monitor__','role':'Administrador'},get(c,'company','company') or {})
    c.execute('UPDATE preventive_history SET active=0')
    for x in items:c.execute('INSERT INTO preventive_history VALUES(?,?,1,?,?) ON CONFLICT(id) DO UPDATE SET data=excluded.data,active=1,last_seen=excluded.last_seen',(x['id'],json.dumps(x,ensure_ascii=False),now,now))
    c.execute("DELETE FROM note_seen WHERE version='alert' AND note IN (SELECT id FROM preventive_history WHERE active=0)")
    automations.run(c,records,get,save,items,audit)
  except Exception as e:print('Monitor preventivo:',type(e).__name__,flush=True)
  try:
   with db() as c:c.execute('BEGIN IMMEDIATE');fin.recurring(c,records,get,save)
  except Exception as e:print('Recorrência:',type(e).__name__,flush=True)
  try:drive_direct.backup(DATA,DB,FILES,cipher())
  except Exception as e:print('Drive direto:',type(e).__name__,flush=True)
  try:local_backup()
  except Exception as e:print('Backup local:',type(e).__name__,flush=True)
  SHUTDOWN.wait(60)
def note_target(n,a):
 if n.get('recipients') is not None:return 'todos' in n['recipients'] or a.get('employee') in n['recipients']
 return n.get('recipient','todos') in ('','todos') or a['login'] in [x.strip() for x in str(n.get('recipient','')).split(',')]
def tag_list(value):
 vals=value if isinstance(value,list) else re.split(r'[,;\n]+',str(value or ''))
 return list(dict.fromkeys(str(x).strip()[:60] for x in vals if str(x).strip()))[:40]
def normalize_tags(c,row):
 if 'tags' not in row:return
 names=tag_list(row['tags']);alltags={x['name'].casefold():x for x in records(c,'tags')}
 fixed=[]
 for n in names:
  if n.casefold() not in alltags:alltags[n.casefold()]=save(c,'tags',{'name':n})
  fixed.append(alltags[n.casefold()]['name'])
 row['tags']=', '.join(dict.fromkeys(fixed))
def punch_photo(raw):
 from PIL import Image,ImageOps
 from io import BytesIO
 if len(raw)>5*1024*1024:raise ValueError('Foto maior que 5 MB')
 im=Image.open(BytesIO(raw))
 if im.width*im.height>20000000:raise ValueError('Imagem muito grande')
 im.verify();im=ImageOps.exif_transpose(Image.open(BytesIO(raw))).convert('RGB');im.thumbnail((800,800))
 output=BytesIO();im.save(output,format='JPEG',quality=80);return output.getvalue()
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def reply(self,body,status=200,typ='application/json',headers=None):
  if not isinstance(body,bytes):body=json.dumps(body,ensure_ascii=False).encode()
  self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('X-Frame-Options','DENY');self.send_header('Referrer-Policy','strict-origin-when-cross-origin')
  for k,v in (headers or {}).items():self.send_header(k,v)
  self.end_headers();self.wfile.write(body)
 def body(self):
  n=int(self.headers.get('Content-Length',0))
  if not 0<n<=35*1024*1024:raise ValueError('Tamanho inválido')
  return json.loads(self.rfile.read(n))
 def actor(self):
  a=access.session_actor(DB,self.headers)
  if not a:raise PermissionError('Entre no sistema')
  return a
 def allow(self,a,k,w=False):
  if not access.can(a,k,w):raise PermissionError('Sem permissão')
 def route(self):
  u=urlparse(self.path);return u.path,parse_qs(u.query)
 def do_GET(self):
  try:self.get()
  except PermissionError as e:self.reply({'error':str(e)},403)
  except Exception as e:self.reply({'error':str(e)},400)
 def get(self):
  p,q=self.route()
  static={'/':'index.html','/portal':'portal.html','/app.js':'app.js','/schema.js':'schema.js','/style.css':'style.css','/logo.svg':'public/logo.svg','/icon.png':'public/icon.png','/upgrade.js':'upgrade.js','/v60.js':'v60.js','/point-grid.js':'point-grid.js','/operations64.js':'operations64.js','/operations65.js':'operations65.js','/operations67.js':'operations67.js','/operations68.js':'operations68.js','/operations69.js':'operations69.js','/carteira70.js':'carteira70.js','/operations70.js':'operations70.js','/operations71.js':'operations71.js','/manifest.webmanifest':'manifest.webmanifest','/sw.js':'sw.js','/icon-192.png':'public/icon-192.png','/icon-512.png':'public/icon-512.png'}
  if p in static:
   f=ROOT/static[p];return self.reply(f.read_bytes(),typ=mimetypes.guess_type(f)[0] or 'application/octet-stream')
  if p.startswith('/company-image/'):
   slot=p.rsplit('/',1)[1]
   if slot not in ('logo','menuLogo','compactLogo','loginLogo','loginBackground'):raise ValueError('Imagem inválida')
   f=DATA/('company-'+slot+'.png');return self.reply(f.read_bytes() if f.exists() else (ROOT/'public/icon.png').read_bytes(),typ='image/png')
  if p=='/company-logo':
   f=DATA/'company-logo.png'
   return self.reply(f.read_bytes() if f.exists() else (ROOT/'public/icon.png').read_bytes(),typ='image/png')
  if p=='/api/branding':
   cfg=company();return self.reply({k:cfg.get(k) for k in ['name','trade','logo','menuLogo','compactLogo','loginLogo','accent','nav','loginBackground','footer']})
  a=self.actor()
  if p=='/api/purchase-suggestions':
   self.allow(a,'stock')
   with db() as c:return self.reply(purchases.suggestions(c,records))
  if p=='/api/purchase-xml':
   self.allow(a,'stock')
   with db() as c:r=get(c,'purchase_xml',q.get('id',[''])[0])
   if not r:raise ValueError('XML não disponível')
   return self.reply(r['xml'].encode(),typ='application/xml',headers={'Content-Disposition':'attachment; filename=nota.xml'})
  if p=='/api/knowledge-ai':
   self.allow(a,'support')
   with db() as c:cfg=knowledge_ai.config(c,cipher())
   return self.reply({'enabled':bool(cfg),'model':cfg.get('model','')})
  if p=='/api/technician-apk':
   self.allow(a,'support')
   f=ROOT/'AutomaCentral-Tecnico-0.6.8-teste.apk'
   if not f.is_file():raise ValueError('APK não disponível')
   return self.reply(f.read_bytes(),typ='application/vnd.android.package-archive',headers={'Content-Disposition':'attachment; filename='+f.name})
  if p=='/api/agent-installer':
   if not (access.admin(a) or access.can(a,'technical',True)):raise PermissionError('Acesso administrativo')
   f=ROOT/'AutomaCentral-Agent-Setup-0.6.9.exe'
   if not f.is_file():raise ValueError('Instalador Agent não disponível nesta instalação')
   return self.reply(f.read_bytes(),typ='application/octet-stream',headers={'Content-Disposition':'attachment; filename=AutomaCentral-Agent-Setup-0.6.9.exe'})
  if p=='/api/route':
   self.allow(a,'clients');cid=q.get('client',[''])[0]
   with db() as c:customer=get(c,'clients',cid)
   if not customer:raise ValueError('Cliente não localizado')
   return self.reply(route_tools.route(company(),customer))
  if p=='/api/lookup':
   if not any(access.can(a,k) for k in ('clients','stock','settings','staff','support')):raise PermissionError('Sem permissão')
   kind=q.get('kind',[''])[0];value=re.sub(r'\D','',q.get('value',[''])[0])
   if kind not in ('cnpj','cep') or len(value)!=(14 if kind=='cnpj' else 8):raise ValueError('Documento inválido')
   url='https://brasilapi.com.br/api/'+kind+('/v2/' if kind=='cep' else '/v1/')+value
   try:
    req=urllib.request.Request(url,headers={'User-Agent':'AutomaCentral/0.3.0','Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=10) as response:raw=json.loads(response.read(2000000))
   except (OSError,ValueError):raise ValueError('BrasilAPI indisponível ou cadastro não encontrado. Preencha manualmente.')
   if kind=='cnpj':
    fields={'name':raw.get('razao_social'),'trade':raw.get('nome_fantasia'),'address':', '.join(str(x) for x in [raw.get('logradouro'),raw.get('numero')] if x),'complement':raw.get('complemento'),'district':raw.get('bairro'),'city':raw.get('municipio'),'state':raw.get('uf'),'cep':raw.get('cep'),'cnae':raw.get('cnae_fiscal_descricao'),'registration':raw.get('descricao_situacao_cadastral'),'ibge':raw.get('codigo_municipio_ibge'),'email':raw.get('email'),'phone':raw.get('ddd_telefone_1')}
   else:
    fields={'address':raw.get('street'),'district':raw.get('neighborhood'),'city':raw.get('city'),'state':raw.get('state'),'cep':raw.get('cep')}
   return self.reply({k:v for k,v in fields.items() if v not in (None,'')})
  if p in ('/api/os-qr','/api/pix-qr'):
   kind=q.get('kind',['os'])[0]
   if kind not in ('os','receivables'):raise ValueError('Tipo inválido')
   self.allow(a,AREAS[kind])
   with db() as c:r=get(c,kind,q.get('id',[''])[0])
   if not r or r.get('status') in ('Pago','Cancelado') or (kind=='os' and r.get('paymentMode')=='Sem pagamento'):raise ValueError('Registro não elegível para Pix')
   amount=os_tools.cash(r.get('amount'))
   if kind=='receivables':amount+=os_tools.cash(r.get('interest'))-os_tools.cash(r.get('discount'))-os_tools.cash(r.get('paid'))
   cfg=company();imported=kind=='os' and not str(cfg.get('pixKey') or '').strip() and bool(r.get('pixPayload'))
   payload=os_tools.validate_pix(r['pixPayload']) if imported else os_tools.static_pix(cfg,amount,kind+':'+r['id'])
   if q.get('text',[''])[0]=='1':return self.reply({'payload':payload,'amount':str(amount),'type':'Dinâmico importado' if imported else 'Estático com valor'})
   return self.reply(os_tools.qr_render(payload),typ='image/svg+xml')
  if p=='/api/fiscal':
   if not (access.can(a,'clients') or access.can(a,'support')):raise PermissionError('Sem acesso aos dados fiscais')
   client=q.get('client',[''])[0]
   with db() as c:row=c.execute('SELECT value FROM config WHERE key=?',('fiscal:'+client,)).fetchone()
   cfg=json.loads(cipher().decrypt(row[0].encode())) if row else {}
   access.audit(DB,a,'consultar CSC','clients',{'client':client})
   return self.reply({k:cfg.get(k,'') for k in ('prodId','prodCSC','testId','testCSC')})
  if p=='/api/menu':
   with db() as c:r=c.execute('SELECT value FROM config WHERE key=?',('menu:'+a['login'],)).fetchone()
   return self.reply({'menu':json.loads(r[0]) if r else None})
  if p=='/api/licensing-monitor':
   self.allow(a,'clients')
   with db() as c:return self.reply(lc.monitor(c,records,access.can(a,'finance')))
  if p=='/api/state':
   with db() as c:
    out={k:[public_row(k,r,a) for r in records(c,k)] for k,v in AREAS.items() if access.can(a,v)}
    if 'machines' in out:
     status={x['id']:x for x in monitor.terminal_statuses(c,records,get(c,'company','company') or {})}
     for r in out['machines']:r.update(status[r['id']])
    if 'products' not in out and (access.can(a,'support') or access.can(a,'commercial')):out['products']=[{k:r.get(k) for k in ['id','name','sku','barcode','type','price']} for r in records(c,'products')]
    if access.can(a,'notes') or a.get('employee'):
     out['notes']=[n for n in records(c,'notes') if access.admin(a) or n.get('operator')==a['login'] or note_target(n,a)]
     seen={x['note']:x['version'] for x in c.execute('SELECT note,version FROM note_seen WHERE login=?',(a['login'],))}
     out['noteAlerts']=[n for n in out['notes'] if n.get('status')!='Concluído' and note_target(n,a) and n.get('operator')!=a['login'] and seen.get(n['id'])!=n.get('updated')]
    if access.can(a,'clients'):
     out['tags']=records(c,'tags')
     if 'softwares' not in out:out['softwares']=[{key:r.get(key,'') for key in ('id','name','release')} for r in records(c,'softwares')]
    if access.can(a,'support') or access.can(a,'clients') or access.can(a,'notes') or a.get('employee'):
     out['employeeDirectory']=[{k:r.get(k) for k in (['id','name','phone','role','logoData'] if access.can(a,'support') or access.can(a,'clients') or access.can(a,'staff') else ['id','name'])} for r in records(c,'employees')]
    if a.get('employee'):
     emp=get(c,'employees',a['employee']);a['photo']=emp.get('logoData','') if emp else ''
     if not access.can(a,'staff'):
      out['punches']=[r for r in records(c,'punches') if r.get('technician')==a['employee']]
      out['justifications']=[r for r in records(c,'justifications') if r.get('technician')==a['employee']]
    if 'certissued' in out:
     for rec in out['certissued']:
      bill=get(c,'receivables',rec.get('receivable')) if rec.get('receivable') else None
      rec['paid']=bill.get('paid',0) if bill else 0
    if not access.admin(a):
     if 'fieldexpenses' in out:out['fieldexpenses']=[r for r in out['fieldexpenses'] if r.get('technician')==a.get('employee')]
     if 'fieldruns' in out:out['fieldruns']=[r for r in out['fieldruns'] if r.get('technician')==a.get('employee')]
     if a.get('employee') and access.can(a,'support'):out['kitbalances']=[r for r in records(c,'kitbalances') if r.get('technician')==a['employee']] if not access.can(a,'stock') else out.get('kitbalances',[])
    if access.can(a,'support') and a.get('employee') and not access.can(a,'stock'):out['kituses']=[r for r in records(c,'kituses') if r['technician']==a['employee']]
    out['paymentmethods']=records(c,'paymentmethods') if any(access.can(a,k) for k in ('finance','clients','support','commercial')) else []
    out['company']=[public_row('company',{k:v for k,v in company().items() if k not in ['backupFolder']},a)] if not access.can(a,'settings') else [public_row('company',r,a) for r in records(c,'company')]
    return self.reply({'user':a,'data':out})
  if p.startswith('/api/check-photo/'):
   self.allow(a,'support');rid=p.rsplit('/',1)[1]
   with db() as c:r=c.execute('SELECT * FROM attachments WHERE id=? AND kind=?',(rid,'checkphoto')).fetchone()
   if not r:raise ValueError('Foto inexistente')
   with db() as c:run=get(c,'fieldruns',r['client'])
   if not run or (not access.admin(a) and run.get('technician')!=a.get('employee')):raise PermissionError('Foto de checklist não atribuído')
   return self.reply(cipher().decrypt((FILES/rid).read_bytes()),typ='image/jpeg')
  if p=='/api/os-equipment-labels':
   self.allow(a,'support')
   oid=q.get('id',[''])[0]
   with db() as c:
    order=get(c,'os',oid);client=get(c,'clients',order.get('client')) if order else None
   if not order:raise ValueError('OS não encontrada')
   base=q.get('base',[''])[0];url=urlparse(base)
   if len(base)>200 or url.scheme not in ('http','https') or not url.hostname or url.username or url.password or url.path not in ('','/') or url.query or url.fragment:raise ValueError('Informe o endereço HTTP/HTTPS da Central, sem caminho')
   link=url.scheme+'://'+url.netloc+'/?os='+quote(oid,safe='')
   copies=json.loads(q.get('copies',['[]'])[0])
   size=q.get('size',['60x40'])[0]
   return self.reply(labels.os_equipment_pdf(order,client or {},copies,link,size),typ='application/pdf',headers={'Content-Disposition':'inline; filename=etiquetas-os.pdf'})
  if p in ('/api/stock-barcode','/api/stock-qr','/api/stock-label'):
   self.allow(a,'stock');lid=q.get('id',[''])[0]
   with db() as c:
    lot=get(c,'stocklots',lid);prod=get(c,'products',lot['product']) if lot else None
   if not prod:raise ValueError('Produto inexistente')
   if p=='/api/stock-label':return self.reply(labels.label_pdf(lot,prod),typ='application/pdf',headers={'Content-Disposition':'inline; filename=etiqueta-60x40.pdf'})
   return self.reply(labels.qr_svg(lot),typ='image/svg+xml')
  if p=='/api/visit-tracking':
   self.allow(a,'support');vid=q.get('id',[''])[0]
   with db() as c:v=get(c,'visits',vid)
   if not v or (not access.admin(a) and v.get('technician')!=a.get('employee')):raise PermissionError('Visita não atribuída')
   t=public_row('visits',v,a).get('tracking') or {}
   if t.get('expiresAt',time.time()+1)<=time.time():t['active']=False
   return self.reply({'tracking':t,'status':v.get('status')})
  if p=='/api/import-export':
   kind=q.get('kind',[''])[0];self.allow(a,AREAS[kind],True)
   if not access.admin(a):raise PermissionError('Acesso administrativo')
   with db() as c:return self.reply(bulk.export_existing(c,records,kind),typ='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename='+kind+'-dados.xlsx'})
  if p=='/api/import-template':
   kind=q.get('kind',[''])[0];self.allow(a,AREAS[kind],True)
   return self.reply(bulk.template(kind),typ='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename=modelo-'+kind+'.xlsx'})
  if p=='/api/terminal-status':
   self.allow(a,'clients')
   with db() as c:return self.reply(monitor.terminal_statuses(c,records,get(c,'company','company') or {}))
  if p=='/api/alerts':
   with db() as c:return self.reply(monitor.alerts(c,records,access,a,get(c,'company','company') or {}))
  if p=='/api/alert-history':
   with db() as c:
    result=[]
    for x in c.execute('SELECT * FROM preventive_history ORDER BY last_seen DESC LIMIT 500'):
     item=json.loads(x['data']);area=AREAS.get(item['kind'])
     if area and access.can(a,area):result.append({**item,'active':bool(x['active']),'firstSeen':x['first_seen'],'lastSeen':x['last_seen']})
    return self.reply(result)
  if p=='/api/audit':
   self.allow(a,'clients');client=q.get('client',[''])[0]
   rows=access.get_audit(DB)
   if client:rows=[r for r in rows if r['detail'].get('client')==client]
   elif not access.admin(a):raise PermissionError('Acesso administrativo')
   return self.reply(rows)
  if p=='/api/users':
   if not access.admin(a):raise PermissionError('Acesso administrativo')
   return self.reply(access.users(DB))
  if p=='/api/profiles':
   if not access.admin(a):raise PermissionError('Acesso administrativo')
   return self.reply(access.profiles(DB))
  if p=='/api/license':
   self.allow(a,'settings')
   with db() as c:
    iid=c.execute("SELECT value FROM config WHERE key='installation'").fetchone()[0]
    lic=c.execute("SELECT value FROM config WHERE key='license'").fetchone()
    pub=os.getenv('AC_LICENSE_PUBLIC','')
    result={'installation':iid,'status':'Modo avaliação (assinatura não configurada)'}
    if pub:
     try:result.update(license_tool.verify(lic[0] if lic else '',pub,iid),status='Licença válida')
     except Exception:result['status']='Sem licença válida'
    return self.reply(result)
  if p=='/api/drive-direct':
   if not access.admin(a):raise PermissionError('Acesso administrativo')
   return self.reply(drive_direct.status(DATA,cipher()))
  if p=='/api/restore-status':
   if not access.admin(a):raise PermissionError('Acesso administrativo')
   return self.reply(restore.status(DATA))
  if p=='/api/birthdays':
   day=datetime.now(access.SAO_PAULO).date()
   with db() as c:
    people=[{'id':e['id'],'name':e.get('name','Funcionário')} for e in records(c,'employees') if e.get('status','Ativo')=='Ativo' and str(e.get('birth',''))[5:10]==day.isoformat()[5:]]
    myself=next((e for e in people if e['id']==a.get('employee')),None)
    seen=c.execute('SELECT 1 FROM note_seen WHERE login=? AND note=? AND version=?',(a['login'],'birthday',day.isoformat())).fetchone()
    return self.reply({'date':day.isoformat(),'people':people,'mine':myself if not seen else None})
  if p=='/api/drive':
   self.allow(a,'settings');return self.reply(drive_backup.config())
  if p=='/api/knowledge-files':
   self.allow(a,'support');article=q.get('article',[''])[0]
   with db() as c:return self.reply([dict(x) for x in c.execute("SELECT * FROM attachments WHERE client=? AND kind='knowledge'",(article,))])
  if p=='/api/files':
   self.allow(a,'clients');client=q.get('client',[''])[0]
   with db() as c:return self.reply([dict(x) for x in c.execute("SELECT * FROM attachments WHERE client=? AND kind!='knowledge'",(client,))])
  if p in ('/api/point-report','/api/point-grid'):
   employee=q.get('employee',[''])[0];start=q.get('start',[''])[0];end=q.get('end',[''])[0]
   if not access.can(a,'staff'):
    employee=a.get('employee')
    if not employee:raise PermissionError('Funcionário não vinculado')
   with db() as c:
    es=[e for e in records(c,'employees') if not employee or e['id']==employee]
    return self.reply(point_grid.grid(start,end,es,records(c,'schedules'),records(c,'scales'),records(c,'punches'),records(c,'justifications'),records(c,'bankadjust'),records(c,'pointcorrections')))
  if p=='/api/point-reminders':
   if not a.get('employee') or company().get('timeclock')!='Sim':return self.reply([])
   now=datetime.now(access.SAO_PAULO)
   with db() as c:
    e=get(c,'employees',a['employee'])
    return self.reply(point_grid.reminder(now.date(),e,records(c,'schedules'),records(c,'scales'),records(c,'punches'),now) if e else [])
  if p.startswith('/api/punch-photo/'):
   id=p.rsplit('/',1)[1]
   with db() as c:r=get(c,'punches',id)
   if not r or not r.get('photoId'):raise ValueError('Foto indisponível')
   if not access.can(a,'staff') and r.get('technician')!=a.get('employee'):raise PermissionError('Sem acesso à foto')
   return self.reply(cipher().decrypt((FILES/r['photoId']).read_bytes()),typ='image/jpeg')
  if p.startswith('/api/file/'):
   id=p.rsplit('/',1)[1]
   with db() as c:r=c.execute('SELECT * FROM attachments WHERE id=?',(id,)).fetchone()
   if not r:raise ValueError('Arquivo não localizado')
   if r['kind'] in ('punchphoto','checkphoto'):raise PermissionError('Use o acesso autorizado pelo controle de ponto')
   self.allow(a,'support' if r['kind']=='knowledge' else 'clients')
   if r['kind']=='cert':
    
    if not access.admin(a):raise PermissionError('Certificados: acesso exclusivo de administradores')
    with db() as c:ex=c.execute("SELECT value FROM config WHERE key=?",('cert-export:'+id,)).fetchone()
    if not ex:raise ValueError('Certificado anterior à atualização: envie novamente o certificado no cadastro para gerar a cópia de download. Nenhuma senha será solicitada ao baixar.')
    raw=cipher().decrypt(ex[0].encode())
   else:raw=cipher().decrypt((FILES/id).read_bytes())
   access.audit(DB,a,'baixar arquivo','clients',{'client':r['client'],'id':id})
   return self.reply(raw,typ='application/octet-stream',headers={'Content-Disposition':"attachment; filename*=UTF-8''"+quote(r['name'])})
  if p=='/api/backup':
   self.allow(a,'settings',True)
   with tempfile.TemporaryDirectory() as tmp:
    f=backup_local.make_backup(DB,FILES,Path(tmp)/'backup.zip');return self.reply(f.read_bytes(),typ='application/zip',headers={'Content-Disposition':'attachment; filename=AutomaCentral-backup.zip'})
  self.reply({'error':'Não encontrado'},404)
 def do_POST(self):
  try:self.post()
  except PermissionError as e:self.reply({'error':str(e)},403)
  except (ValueError,KeyError,TypeError) as e:self.reply({'error':str(e)},400)
  except Exception as e:print(type(e).__name__,str(e),flush=True);self.reply({'error':'Não foi possível concluir a operação.'},500)
 def post(self):
  p,q=self.route();origin=self.headers.get('Origin')
  if origin and urlparse(origin).netloc!=self.headers.get('Host'):raise PermissionError('Origem inválida')
  if p=='/api/restore-upload':
   a=self.actor()
   if not access.admin(a):raise PermissionError('Acesso administrativo')
   if not isinstance(self.connection,ssl.SSLSocket) and self.client_address[0] not in ('127.0.0.1','::1'):raise PermissionError('Restauração exige HTTPS ou servidor local')
   result=restore.stage(DATA,self.rfile,int(self.headers.get('Content-Length','0')),base64.b64decode(self.headers.get('X-Backup-Password','')).decode())
   access.audit(DB,a,'agendar restauração','backup',result);return self.reply(result)
  d=self.body()
  if p=='/api/login':
   ip=self.client_address[0];now=time.time();r=[x for x in ATTEMPTS.get(ip,[]) if now-x<60];ATTEMPTS[ip]=r
   if len(r)>=8:return self.reply({'error':'Aguarde um minuto'},429)
   pwd=os.getenv('AC_ADMIN_PASSWORD')
   # Formula diária somente em loopback e mediante opção explícita.
   login=str(d.get('login','')).lower()
   if login=='admin' and not pwd and not (os.getenv('AC_ALLOW_DAILY_ADMIN')=='1' and ip in ('127.0.0.1','::1')):raise PermissionError('Defina AC_ADMIN_PASSWORD no servidor')
   if login=='central' and str(d.get('password',''))=='12345678' and ip not in ('127.0.0.1','::1'):raise PermissionError('Troque a senha inicial pelo servidor local')
   a=access.authenticate(DB,login,str(d.get('password','')),pwd)
   if not a:r.append(now);raise PermissionError('Usuário ou senha inválidos')
   token=access.create_session(DB,a,pwd);access.audit(DB,a,'login','sessão')
   return self.reply({'ok':True},headers={'Set-Cookie':'ac_session='+token+'; HttpOnly; SameSite=Strict; Path=/'+('; Secure' if isinstance(self.connection,ssl.SSLSocket) else '')})
  if p=='/api/agent':
   if not isinstance(self.connection,ssl.SSLSocket):raise PermissionError('Agent exige HTTPS')
   m=str(d.get('machine',''));token=self.headers.get('Authorization','').removeprefix('Bearer ')
   with db() as c:
    row=c.execute('SELECT digest FROM agent_keys WHERE machine=?',(m,)).fetchone()
    if not row or not hmac.compare_digest(row[0],hashlib.sha256(token.encode()).hexdigest()):raise PermissionError('Agent não autorizado')
    rec=get(c,'machines',m)
    if not rec:raise ValueError('Máquina excluída')
    data=d.get('telemetry',{})
    if not isinstance(data,dict) or any(not isinstance(data[k],list) or len(data[k])>100 or any(not isinstance(x,dict) for x in data[k]) for k in ('volumes','disks','services','backups','network','software') if k in data):raise ValueError('Telemetria inválida')
    rec['telemetry']={k:data[k] for k in ['hostname','os','cpu','ram','disks','ip','volumes','services','backups','network','software','agentVersion','uptimeHours','ramFreePercent','remoteUpdate'] if k in data};rec['lastSeen']=access.now()
    job=rec.get('updateJob') or {};result=d.get('updateResult') or {}
    if isinstance(result,dict) and job and result.get('job')==job.get('id') and result.get('state') in ('installing','success','failed') and job.get('status') not in ('success','failed'):
     job.update(status=result['state'],detail=str(result.get('detail') or '')[:300],reported=access.now())
     if job['status']=='success' and data.get('agentVersion')!=job.get('version'):job['status']='failed';job['detail']='Versão reportada divergente'
    save(c,'machines',rec)
   cfg=rec.get('agentConfig') or {};response={'ok':True,'targets':cfg.get('targets',[]),'inventory':bool(cfg.get('inventory'))}
   if job.get('status')=='pending' and data.get('remoteUpdate') is True and data.get('agentVersion')=='0.6.9':
    release=ROOT/'agent-release'
    response['release']={'job':job['id'],'manifest':base64.b64encode((release/'manifest.json').read_bytes()).decode(),'signature':base64.b64encode((release/'manifest.sig').read_bytes()).decode(),'package':base64.b64encode((release/'release.exe').read_bytes()).decode()}
   return self.reply(response)
  if p=='/api/visit-mobile':
   if not isinstance(self.connection,ssl.SSLSocket) and self.client_address[0] not in ('127.0.0.1','::1'):raise PermissionError('Rastreamento móvel exige HTTPS')
   token=self.headers.get('Authorization','').removeprefix('Bearer ')
   with db() as c:
    c.execute('BEGIN IMMEDIATE')
    def mobile_photo(c,pid,run,image):
     (FILES/pid).write_bytes(cipher().encrypt(image));c.execute('INSERT INTO attachments VALUES(?,?,?,?,?)',(pid,run,'checklist.jpg',access.now(),'checkphoto'))
    def mobile_kit(c,v,d,a):
     b=get(c,'kitbalances',d.get('balance'))
     if not b or b.get('technician')!=a.get('employee') or b.get('technician')!=v.get('technician'):raise PermissionError('Peça fora do kit')
     n=stock.qty(d.get('quantity'))
     if n>stock.qty(b.get('quantity')):raise ValueError('Saldo do kit alterado, confira no servidor')
     r=stock.kit_use(c,records,get,save,a,{'technician':v['technician'],'product':b['product'],'lot':b.get('lot') or '__untracked__','os':v['os'],'quantity':str(n)},get(c,'company','company') or {})
     audit(c,a,'consumo kit móvel','kituses',r)
    result=tracking.mobile(c,token,d,lambda login:access.user(DB,login),get,save,(get(c,'company','company') or {}).get('location')=='Sim',audit,mobile_photo,mobile_kit)
   return self.reply(result)
  if p=='/api/customer-portal':
   token=str(d.get('token',''))
   with db() as c:
    client=c.execute('SELECT client FROM portal_keys WHERE digest=?',(hashlib.sha256(token.encode()).hexdigest(),)).fetchone()
    if not client or len(token)<35:raise PermissionError('Código de acesso inválido')
    cid=client[0];cust=get(c,'clients',cid)
    if not cust or cust.get('access') in ('Bloqueado','Inativo'):raise PermissionError('Acesso indisponível. Entre em contato com o suporte.')
    action=d.get('action','list')
    if action=='create':
     c.execute('BEGIN IMMEDIATE')
     title=str(d.get('name','')).strip()[:180];description=str(d.get('description','')).strip()[:4000]
     if not title or not description:raise ValueError('Informe assunto e descrição')
     recent=[x for x in records(c,'tickets') if x.get('client')==cid and x.get('createdBy')=='portal' and x.get('opened','')[:10]==access.now()[:10]]
     if len(recent)>=15:raise ValueError('Limite diário de solicitações atingido. Contate o suporte.')
     row=save(c,'tickets',{'name':title,'description':description,'client':cid,'status':'Pendente','priority':'Normal','channel':'Portal','createdBy':'portal','protocol':'AT-'+uuid.uuid4().hex[:8].upper(),'opened':access.now()})
    elif action=='rate':
     c.execute('BEGIN IMMEDIATE');row=get(c,'tickets',d.get('id'))
     if not row or row.get('client')!=cid or row.get('status')!='Resolvido' or d.get('rating') not in ('Ótimo','Bom','Regular','Ruim'):raise ValueError('Avaliação inválida')
     row['satisfaction']=d['rating'];save(c,'tickets',row)
    elif action!='list':raise ValueError('Ação inválida')
    out=[{k:x.get(k) for k in ('id','protocol','name','status','opened','satisfaction')} for x in records(c,'tickets') if x.get('client')==cid]
    return self.reply({'client':cust.get('trade') or cust.get('name'),'tickets':out})
  a=self.actor()
  if p in ('/api/licensing-rule','/api/licensing-key','/api/billing-cycle','/api/billing-action') and os.getenv('AC_LICENSE_PUBLIC'):
   with db() as c:
    iid=c.execute("SELECT value FROM config WHERE key='installation'").fetchone()[0];lic=c.execute("SELECT value FROM config WHERE key='license'").fetchone()
    try:license_tool.verify(lic[0] if lic else '',os.getenv('AC_LICENSE_PUBLIC'),iid)
    except Exception:raise PermissionError('Licença necessária para alterações')
  if p=='/api/licensing-rule':
   self.allow(a,'clients',True);self.allow(a,'catalog',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE')
    if d.get('action')=='delete':
     r=get(c,'licensingrules',d.get('id'))
     if not r:raise ValueError('Regra inexistente')
     c.execute('DELETE FROM records WHERE kind=? AND id=?',('licensingrules',r['id']));audit(c,a,'excluir regra','licensingrules',r)
    else:r=lc.save_rule(c,records,get,save,d);audit(c,a,'salvar regra','licensingrules',r)
   return self.reply({'ok':True})
  if p=='/api/cnpj-license':
   self.allow(a,'clients',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE')
    cl=get(c,'clients',d.get('client'));ver=get(c,'versions',d.get('system'))
    lid=lc.canonical_license_id(cl,ver)
    old=get(c,'cnpjlicenses',lid)
    if not old:
     legacy=next((i for i in lc.monitor(c,records,False) if i['id']==lid),None)
     if legacy and legacy.get('groupConflict') and d.get('confirmGroup') is not True:raise ValueError('Há chaves ou vencimentos antigos divergentes; confirme a centralização')
    result=lc.save_cnpj_license(c,get,save,d.get('client'),d.get('system'),d.get('key'),d.get('expiry'),d.get('expected'))
    audit(c,a,'cadastrar licença CNPJ','cnpjlicenses',result)
   return self.reply(result)
  if p=='/api/licensing-key':
   self.allow(a,'clients',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');item=next((i for i in lc.monitor(c,records,True) if i['id']==d.get('id')),None)
    if not item or item['type']!='Licença' or item['mode']!='Data':raise ValueError('Licença por data não localizada')
    if item.get('cnpjMissing'):raise ValueError('Cadastre o CNPJ do cliente antes de renovar')
    if item.get('licenseScope')=='CNPJ' and (d.get('groupToken')!=item.get('groupToken') or (item.get('groupConflict') and d.get('confirmGroup') is not True)):raise ValueError('Confira os registros do CNPJ e confirme a renovação em conjunto')
    if item.get('recordConflict'):raise ValueError('Mais de um sistema compatível no terminal; confira os vínculos antes de renovar')
    r=get(c,item['kind'],item['record']);key=str(d.get('key') or '').strip();expiry=lc.valid_date(d.get('expiry'))
    if not key or len(key)>10000 or not expiry:raise ValueError('Informe chave emitida e vencimento')
    if d.get('expected')!=r.get('updated'):raise ValueError('Registro alterado; atualize a tela')
    rule=item['rule'];expected=lc.due_date(rule,item['licenseExpiry'],commerce.today())
    if expected and expiry!=expected:raise ValueError('Vencimento diferente da regra: '+expected)
    if rule.get('endMonth') and expiry!=lc.date.fromisoformat(expiry).replace(day=calendar.monthrange(lc.date.fromisoformat(expiry).year,lc.date.fromisoformat(expiry).month)[1]).isoformat():raise ValueError('Use o último dia do mês')
    mirror=get(c,'machines',item.get('mirror')) if item.get('mirror') else None
    if item.get('licenseScope')!='CNPJ' and mirror and ((mirror.get('license') and r.get('license') and mirror['license']!=r['license']) or (mirror.get('expiry') and r.get('expiry') and mirror['expiry']!=r['expiry'])):raise ValueError('Chave ou vencimento divergente entre terminal e sistema; confira os cadastros antes de renovar')
    if rule.get('syncBoleto') and not item.get('sharedContract'):
     self.allow(a,'finance',True);bill=get(c,'receivables',item.get('bill')) if item.get('bill') else None
     if not bill or not lc.eligible(bill):raise ValueError('Não há último boleto vinculado e elegível para sincronizar')
     if any(t['id']!=bill['id'] and t.get('plan')==bill.get('plan') and t.get('status')!='Cancelado' and t.get('date')==expiry for t in records(c,'receivables')):raise ValueError('Já existe boleto na data selecionada')
     bill['date']=expiry;save(c,'receivables',bill);audit(c,a,'sincronizar vencimento licença','receivables',bill)
    if item.get('licenseScope')=='CNPJ':
     old=get(c,'cnpjlicenses',item['id'])
     result=lc.save_cnpj_license(c,get,save,item['client'],item['system'],key,expiry,(old or {}).get('updated'))
     audit(c,a,'renovar licença CNPJ','cnpjlicenses',result)

    else:
     r.update(license=key,expiry=expiry);save(c,item['kind'],r);audit(c,a,'renovar licença externa',item['kind'],r)
     if mirror:mirror.update(license=key,expiry=expiry);save(c,'machines',mirror);audit(c,a,'sincronizar licença vinculada','machines',mirror)

   return self.reply({'ok':True})
  if p=='/api/billing-cycle':
   self.allow(a,'finance',True);kind=d.get('kind')
   if kind not in ('contracts','monthly'):raise ValueError('Plano inválido')
   if kind=='contracts':self.allow(a,'clients',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');plan=get(c,kind,d.get('id'))
    if not plan or not get(c,'clients',plan.get('client')):raise ValueError('Plano não encontrado')
    action=d.get('action')
    if action=='renew':count=lc.renew(c,records,get,save,kind,plan,d)
    elif action=='manage':count=lc.manage(c,records,get,save,kind,plan,d)
    else:raise ValueError('Ação inválida')
    audit(c,a,'renovar mensalidades' if action=='renew' else 'gerenciar mensalidades',kind,plan)
   return self.reply({'count':count})
  if p=='/api/billing-action':
   self.allow(a,'finance',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');action=d.get('action');client=d.get('client')
    if not get(c,'clients',client):raise ValueError('Cliente inválido')
    ids=d.get('ids')
    if not isinstance(ids,list) or not 1<=len(ids)<=120 or len(set(ids))!=len(ids):raise ValueError('Seleção inválida')
    selected=[get(c,'receivables',i) for i in ids]
    if any(not r or r.get('client')!=client for r in selected):raise ValueError('Lançamento fora do cliente')
    for r in selected:
     if action=='receive':settle_row(c,a,'receivables',r,{**d,'amount':str(lc.balance(r)/100)})
     elif action in ('cancel','delete'):
      if not lc.eligible(r):raise ValueError('Lançamento protegido')
      if action=='delete':
       if not access.admin(a) or r.get('plan') or r.get('seriesId') or r.get('contract'):raise PermissionError('Exclusão apenas de lançamento avulso elegível por administrador; use cancelar para mensalidades')
       c.execute('DELETE FROM records WHERE kind=? AND id=?',('receivables',r['id']));audit(c,a,'excluir lançamento avulso','receivables',r)
      else:r['status']='Cancelado';save(c,'receivables',r);audit(c,a,'cancelar lançamento','receivables',r)
     else:raise ValueError('Ação inválida')
   return self.reply({'count':len(ids)})
  if p=='/api/print-config':
   if not access.admin(a):raise PermissionError('Somente administrador')
   with db() as c:
    c.execute('BEGIN IMMEDIATE');cfg=get(c,'company','company');cfg['printer80']=str(d.get('printer80') or '').strip()[:200];cfg['printerA4']=str(d.get('printerA4') or '').strip()[:200];save(c,'company',cfg);audit(c,a,'configurar impressão','company',cfg)
   return self.reply({'ok':True})
  if p=='/api/direct-print':
   self.allow(a,'commercial',True)
   fmt=d.get('format');key=str(d.get('request') or '')
   if fmt not in ('80','A4') or not re.fullmatch(r'[a-zA-Z0-9-]{12,100}',key):raise ValueError('Formato ou identificador inválido')
   with db() as c:
    c.execute('BEGIN IMMEDIATE');sale=get(c,'sales',d.get('sale'));cfg=get(c,'company','company') or {};old=get(c,'printjobs',key)
    if old:return self.reply(old)
    if not sale or not sale.get('posted'):raise ValueError('Venda não finalizada')
    printer=cfg.get('printer80' if fmt=='80' else 'printerA4')
    if not printer:raise ValueError('Impressora não configurada')
    job=print_tools.content(sale,cfg,get(c,'clients',sale.get('client')) or {},fmt,DATA/'company-logo.png');job['printer']=printer
    r=save(c,'printjobs',{'id':key,'name':sale['name'],'sale':sale['id'],'format':fmt,'printer':printer,'status':'Enviando','date':commerce.today(),'operator':a['login']})
   try:
    print_tools.spool(ROOT,DATA,job);r['status']='Enviado ao spooler'
   except Exception:r['status']='Falha ou confirmação incerta — confira antes de reimprimir'
   with db() as c:save(c,'printjobs',r);audit(c,a,'impressão direta','printjobs',r)
   return self.reply(r)
  if p=='/api/sale-return':
   for area in ('stock','commercial','finance'):self.allow(a,area,True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');r=return_tools.process(c,records,get,save,move,a,d);audit(c,a,'devolução/troca','salesreturns',r)
   return self.reply(r)
  if p=='/api/warehouse':
   self.allow(a,'stock',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE')
    if d.get('action')=='transfer':r=wh.transfer(c,records,get,save,a,d)
    elif d.get('action')=='save':
     n=str(d.get('name') or '').strip()[:100];old=get(c,'warehouses',d.get('id'))
     if not n or (d.get('id') and not old) or any(x['name'].casefold()==n.casefold() and x['id']!=d.get('id') for x in records(c,'warehouses')):raise ValueError('Nome inválido ou repetido')
     r=save(c,'warehouses',{'id':d.get('id'),'name':n})
    else:raise ValueError('Operação inválida')
    audit(c,a,d.get('action'),'warehouses',r)
   return self.reply(r)
  if p=='/api/stock-loss':
   self.allow(a,'stock',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');r=ops64.loss(c,records,get,save,move,a,d);audit(c,a,'registrar baixa','stocklosses',r)
   return self.reply(r)
  if p=='/api/ticket-os':
   self.allow(a,'support',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');r=ops64.ticket_os(c,records,get,save,a,d);audit(c,a,'gerar OS do atendimento','os',r)
   return self.reply(r)
  if p=='/api/service-action':
   self.allow(a,'support',True)
   k=d.get('kind');action=d.get('action');rid=d.get('id')
   if k not in ('os','visits') or action not in ('cancel','delete'):raise ValueError('Operação inválida')
   if action=='delete' and not access.admin(a):raise PermissionError('Exclusão exclusiva do administrador')
   with db() as c:
    c.execute('BEGIN IMMEDIATE');r=get(c,k,rid)
    if not r:raise ValueError('Registro inexistente')
    canceled='Cancelado' if k=='os' else 'Cancelada'
    if action=='cancel' and r.get('status')==canceled:return self.reply(r)
    if k=='os':
     if r.get('posted') or r.get('signature'):raise ValueError('OS movimentada ou assinada protegida; não é possível cancelar ou excluir')
     if any(x.get('os')==rid and x.get('status') in ('Consumido','Finalizado') for x in records(c,'kituses')):raise ValueError('Estorne o consumo do kit antes de cancelar ou excluir')
     if action=='cancel' and any(x.get('os')==rid and x.get('status') in ('Agendada','Em visita') for x in records(c,'visits')):raise ValueError('Cancele ou conclua as visitas em aberto antes de cancelar a OS')
     if action=='delete':
      if r.get('ticket') or any(x.get('os')==rid for x in records(c,'tickets')):raise ValueError('OS vinculada a atendimento: use Cancelar para preservar o histórico')
      if any(x.get('os')==rid for kind in ('visits','fieldruns','fieldexpenses','kituses','stocklosses','rmas') for x in records(c,kind)):raise ValueError('OS com registros vinculados: use Cancelar para preservar o histórico')
     if any(x.get('source')==rid for kind in ('receivables','payables','stockmoves','cashmoves') for x in records(c,kind)):raise ValueError('OS com movimentação registrada: operação protegida')
    else:
     if action=='delete' and (r.get('startedAt') or r.get('completedAt') or r.get('tracking') or r.get('checkin') or r.get('status') in ('Em visita','Concluída') or any(x.get('visits')==rid for x in records(c,'fieldexpenses')) or any(x.get('visit')==rid for x in records(c,'mobileevents'))):raise ValueError('Visita com histórico de execução: use Cancelar')
     tracking.stop(c,r,save)
    if action=='delete':
     c.execute('DELETE FROM records WHERE kind=? AND id=?',(k,rid));audit(c,a,'excluir',k,r);return self.reply({'ok':True})
    r.update(status=canceled,canceledAt=access.now(),canceledBy=a['login'])
    r=save(c,k,r);audit(c,a,'cancelar',k,r)
   return self.reply(r)
  if p=='/api/visit-status':
   self.allow(a,'support',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');v=get(c,'visits',d.get('id'))
    if not v or (not access.admin(a) and (not a.get('employee') or v.get('technician')!=a['employee'])):raise PermissionError('Visita não atribuída')
    allowed={'Agendada':'Em visita','Em visita':'Concluída'}
    if allowed.get(v.get('status'))!=d.get('status'):raise ValueError('Transição inválida')
    v['status']=d['status']
    if v['status']=='Em visita':v['startedAt']=access.now()
    else:
     tracking.stop(c,v,save);v['completedAt']=access.now()
    r=save(c,'visits',v)
    if v.get('os'):
     o=get(c,'os',v['os'])
     if o and not o.get('posted') and not o.get('signature') and o.get('status') not in ('Pronto','Cancelado') and v['status']=='Em visita':
      o['status']='Em execução';save(c,'os',o)
    audit(c,a,'alterar etapa de visita','visits',r)
   return self.reply(r)
  if p=='/api/lot-entry':
   self.allow(a,'stock',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');r=stock.add_lot(c,records,get,save,move,a,d);audit(c,a,'entrada rastreável','stocklots',r)
   return self.reply(r)
  if p=='/api/lot-batch':
   self.allow(a,'stock',True)
   serials=d.get('serials')
   if not isinstance(serials,list) or not 1<=len(serials)<=500:raise ValueError('Informe até 500 séries')
   serials=[str(x).strip() for x in serials]
   if any(not x or len(x)>150 for x in serials) or len(set(x.casefold() for x in serials))!=len(serials):raise ValueError('Série vazia, longa ou repetida')
   with db() as c:
    c.execute('BEGIN IMMEDIATE');out=[]
    for serial in serials:
     r=stock.add_lot(c,records,get,save,move,a,{**d,'serial':serial,'quantity':1});out.append(r);audit(c,a,'entrada série em massa','stocklots',r)
   return self.reply(out)
  if p=='/api/lot-edit':
   self.allow(a,'stock',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');r=get(c,'stocklots',d['id'])
    if not r or r.get('status')=='Estornado':raise ValueError('Registro inexistente ou estornado')
    if (r.get('classified') or r.get('originLot')) and d.get('action') in ('delete','reverse','void'):raise ValueError('Lote identificado em saldo existente: reverta por conferência administrativa')
    if any(x.get('lot')==r['id'] and float(x.get('quantity',0))<0 for x in records(c,'lotmoves')) or any(x.get('lot')==r['id'] and float(x['quantity'])>0 for x in records(c,'kitbalances')):raise ValueError('Lote/série já movimentado: alterações e estorno bloqueados')
    if d.get('action')=='void':
     n=number(r['quantity'])
     if n<=0:raise ValueError('Sem saldo para estornar')
     move(c,r['product'],-n,'Estorno de entrada rastreável',r['id'],a,r['id']);r=get(c,'stocklots',r['id']);r['status']='Estornado'
    else:
     serial=str(d.get('serial',r.get('serial',''))).strip();code=str(d.get('lot',r.get('lot',''))).strip()
     if len(serial)>150 or len(code)>100 or not (serial or code) or (get(c,'products',r['product']).get('serialControl')=='Sim' and not serial):raise ValueError('Lote/série inválido')
     if serial and (number(r['quantity'])!=1 or any(x['id']!=r['id'] and x.get('product')==r['product'] and x.get('serial','').casefold()==serial.casefold() for x in records(c,'stocklots'))):raise ValueError('Série duplicada ou saldo diferente de uma unidade')
     expiry=d.get('expiry') or ''
     if expiry:date.fromisoformat(expiry)
     old={k:r.get(k) for k in ('serial','lot','expiry')}
     r.update(serial=serial,lot=code,expiry=expiry,name=get(c,'products',r['product'])['name']+' · '+(serial or code));access.audit(DB,a,'corrigir lote/série','stocklots',{'id':r['id'],'antes':old,'depois':{k:r.get(k) for k in old}},c)
    r=save(c,'stocklots',r);audit(c,a,d.get('action','editar'),'stocklots',r)
   return self.reply(r)
  if p=='/api/lot-count':
   self.allow(a,'stock',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');r=stock.count_lot(c,records,get,save,move,a,d);audit(c,a,'inventário rastreável','stocklots',{'id':d['lot']})
   return self.reply(r)
  if p=='/api/kit':
   self.allow(a,'stock',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');r=stock.kit(c,records,get,save,move,a,d);audit(c,a,d['action'],'kitbalances',r)
   return self.reply(r)
  if p=='/api/agent-update':
   if not access.admin(a):raise PermissionError('Somente administrador')
   with db() as c:
    c.execute('BEGIN IMMEDIATE');r=get(c,'machines',d.get('id'))
    if not r:raise ValueError('Terminal inexistente')
    t=r.get('telemetry') or {};old=r.get('updateJob') or {}
    if t.get('agentVersion')!='0.6.9' or t.get('remoteUpdate') is not True:raise ValueError('Instale o Agent 0.6.9 e autorize atualização no painel local')
    if old.get('status') in ('pending','installing'):raise ValueError('Atualização já agendada')
    if not (ROOT/'agent-release'/'release.exe').is_file():raise ValueError('Pacote assinado indisponível')
    r['updateJob']={'id':str(uuid.uuid4()),'version':'0.6.10','status':'pending','date':access.now(),'operator':a['login']};save(c,'machines',r);audit(c,a,'agendar atualização assinada','machines',r)
   return self.reply(r['updateJob'])
  if p=='/api/agent-config':
   if not (access.admin(a) or access.can(a,'technical',True)):raise PermissionError('Acesso técnico')
   with db() as c:
    c.execute('BEGIN IMMEDIATE');r=get(c,'machines',d.get('id'))
    if not r:raise ValueError('Terminal inexistente')
    r['agentConfig']=agent_tools.configure(d);save(c,'machines',r);audit(c,a,'configurar monitoramento','machines',r)
   return self.reply({'ok':True})
  if p=='/api/purchase':
   self.allow(a,'stock',True)
   action=d.get('action')
   with db() as c:
    c.execute('BEGIN IMMEDIATE')
    if action=='preview':return self.reply(purchases.xml_invoice(d.get('xml')))
    if action=='save':r=purchases.save_draft(c,records,get,save,a,d)
    elif action=='receive':
     self.allow(a,'finance',True)
     r=purchases.receive(c,records,get,save,move,a,d)
    elif action=='cancel':
     r=get(c,'purchases',d.get('id'))
     if not r or r['status'] in ('Recebida','Cancelada'):raise ValueError('Compra não pode ser cancelada')
     r['status']='Cancelada';r=save(c,'purchases',r)
    else:raise ValueError('Operação inválida')
    audit(c,a,action,'purchases',r)
   return self.reply(r)
  if p=='/api/automation-rule':
   if not access.admin(a):raise PermissionError('Somente administrador')
   with db() as c:
    c.execute('BEGIN IMMEDIATE')
    if d.get('id') and not get(c,'automationrules',d['id']):raise ValueError('Regra inexistente')
    r=save(c,'automationrules',{'id':d.get('id'),**automations.validate(c,get,d)});audit(c,a,'salvar regra','automationrules',r)
   return self.reply(r)
  if p=='/api/knowledge-ai-config':
   if not access.admin(a):raise PermissionError('Somente administrador')
   with db() as c:r=knowledge_ai.configure(c,cipher(),d);audit(c,a,'configurar assistente','knowledge',{})
   return self.reply(r)
  if p=='/api/knowledge-assist':
   self.allow(a,'support')
   question=str(d.get('question','')).strip()[:2500]
   if len(question)<3:raise ValueError('Descreva o problema')
   with db() as c:
    articles=knowledge_ai.search(records,c,question,d.get('house',''));cfg=knowledge_ai.config(c,cipher())
   response=knowledge_ai.answer(cfg,question,articles) if d.get('external') is True else ''
   return self.reply({'articles':articles,'answer':response})
  if p=='/api/kit-use':
   self.allow(a,'support',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE')
    emp=d.get('technician')
    if d.get('action')=='reverse':
     old=get(c,'kituses',d.get('id'));emp=old.get('technician') if old else ''
    if not access.admin(a) and emp!=a.get('employee'):raise PermissionError('Kit de outro funcionário')
    r=stock.kit_reverse(c,records,get,save,a,d) if d.get('action')=='reverse' else stock.kit_use(c,records,get,save,a,d,get(c,'company','company') or {})
    audit(c,a,'estorno consumo kit' if d.get('action')=='reverse' else 'consumo kit OS','kituses',r)
   return self.reply(r)
  if p=='/api/field-expense':
   self.allow(a,'support',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE')
    if d.get('action')=='approve':
     self.allow(a,'finance',True)
     if not access.admin(a):raise PermissionError('Aprovação administrativa')
     r=get(c,'fieldexpenses',d['id'])
     if not r or r.get('status')!='Pendente':raise ValueError('Despesa já analisada')
     if d.get('decision') not in ('Aprovada','Recusada'):raise ValueError('Decisão inválida')
     r['status']=d['decision']
     if r['status']=='Aprovada':
      cat=next((x['id'] for x in records(c,'financialcategories') if x['name']=='Gastos de campo'),None)
      bill=save(c,'payables',{'name':r['name'],'client':r['client'],'contract':r.get('contract'),'category':cat,'date':commerce.today(),'competence':r['date'],'amount':r['amount'],'paid':0,'status':'Pendente','sourceKind':'fieldexpense','source':r['id'],'technician':r['technician']});r['payable']=bill['id']
     r=save(c,'fieldexpenses',r)
    else:
     emp=d.get('technician') if access.admin(a) else a.get('employee')
     if not emp or not get(c,'employees',emp) or not get(c,'clients',d.get('client')):raise ValueError('Selecione técnico e cliente')
     if not str(d.get('name','')).strip() or fin.cents(d.get('amount'))<=0:raise ValueError('Descrição e valor obrigatórios')
     if d.get('contract') and (not get(c,'contracts',d['contract']) or get(c,'contracts',d['contract']).get('client')!=d['client']):raise ValueError('Contrato de outro cliente')
     for k in ('os','visits'):
      if d.get(k):
       doc=get(c,k,d[k])
       if not doc or doc.get('client')!=d['client'] or (not access.admin(a) and doc.get('technician')!=emp):raise ValueError('Serviço não corresponde ao cliente/técnico')
     r=save(c,'fieldexpenses',{**{k:d.get(k) for k in ('name','client','contract','os','visits','type','notes')},'technician':emp,'date':commerce.today(),'amount':str(os_tools.cash(d['amount'])),'status':'Pendente'})
    audit(c,a,'gasto de campo','fieldexpenses',r)
   return self.reply(r)
  if p=='/api/check-template':
   self.allow(a,'support',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');r=checklist.template(d);rid=d.get('id')
    if rid and not get(c,'fieldtemplates',rid):raise ValueError('Modelo inexistente')
    r=save(c,'fieldtemplates',{**r,'id':rid or None});audit(c,a,'salvar modelo','fieldtemplates',r)
   return self.reply(r)
  if p=='/api/check-run':
   self.allow(a,'support',True);action=d['action']
   with db() as c:
    c.execute('BEGIN IMMEDIATE')
    if action=='create':
     t=get(c,'fieldtemplates',d['template']);cid=d['client'];emp=d['technician']
     if not t or not get(c,'clients',cid) or not get(c,'employees',emp):raise ValueError('Selecione modelo, cliente e técnico')
     if not access.admin(a) and emp!=a.get('employee'):raise PermissionError('Atribuição a outro técnico restrita a administrador')
     osid=d.get('os') or ''
     if osid:
      o=get(c,'os',osid)
      if not o or o.get('status')=='Cancelado' or o.get('client')!=cid or (o.get('technician') and o['technician']!=emp):raise ValueError('OS cancelada ou não corresponde ao cliente/técnico')
     r=save(c,'fieldruns',{'os':osid,'name':t['name'],'client':cid,'technician':emp,'template':t['id'],'sections':t['sections'],'answers':{},'status':'Pendente','date':commerce.today()})
    else:
     r=get(c,'fieldruns',d['id'])
     if not r or r.get('status')=='Concluído':raise ValueError('Checklist concluído ou inexistente')
     if not access.admin(a) and r.get('technician')!=a.get('employee'):raise PermissionError('Checklist de outro técnico')
     if action=='photo':
      qids={q['id'] for s in r['sections'] for q in s['items']};qid=d['item']
      if qid not in qids:raise ValueError('Item inexistente')
      ans=r.setdefault('answers',{}).setdefault(qid,{'value':'','note':'','photos':[]})
      if len(ans['photos'])>=5:raise ValueError('Limite de cinco fotos por item')
      image=checklist.photo(d['data']);pid=uuid.uuid4().hex;(FILES/pid).write_bytes(cipher().encrypt(image))
      c.execute('INSERT INTO attachments VALUES(?,?,?,?,?)',(pid,r['id'],'checklist.jpg',access.now(),'checkphoto'))
      ans['photos'].append(pid);r=save(c,'fieldruns',r)
     elif action in ('save','complete'):
      r['answers']=checklist.answers(r,d.get('answers',{}),action=='complete')
      r['status']='Concluído' if action=='complete' else 'Em andamento'
      if action=='complete':r['completedAt']=access.now()
      r=save(c,'fieldruns',r)
     else:raise ValueError('Ação inválida')
    audit(c,a,action,'fieldruns',r)
   return self.reply(r)
  if p=='/api/classify':
   self.allow(a,'finance',True);kind=d['kind']
   if kind not in ('receivables','payables','cashmoves'):raise ValueError('Registro inválido')
   with db() as c:
    c.execute('BEGIN IMMEDIATE');r=get(c,kind,d['id'])
    if not r:raise ValueError('Registro inexistente')
    for f,k in [('category','financialcategories'),('center','costcenters'),('contract','contracts')]:
     if d.get(f) and not get(c,k,d[f]):raise ValueError('Referência inválida')
     r[f]=d.get(f) or ''
    if kind!='cashmoves' and d.get('competence'):fin.day(d['competence']);r['competence']=d['competence']
    r=save(c,kind,r);audit(c,a,'classificação gerencial',kind,r)
   return self.reply(r)
  if p=='/api/finance-report':
   self.allow(a,'finance')
   with db() as c:return self.reply(fin.report(c,records,get,d['start'],d['end'],d.get('opening',0)))
  if p=='/api/installments':
   self.allow(a,'finance',True)
   kind=d['kind'];r={k:v for k,v in d['row'].items() if k in ('name','client','supplier','group','date','competence','amount','interest','discount','category','center','contract','account','method','notes','installmentLabel')}
   r['operator']=a['login']
   if not access.admin(a) and number(r.get('discount'))>0:raise PermissionError('Desconto financeiro exige administrador')
   with db() as c:
    c.execute('BEGIN IMMEDIATE');res=fin.split(c,get,save,kind,r,int(d['count']));audit(c,a,'gerar parcelas',kind,res[0])
   return self.reply({'count':len(res)})
  if p=='/api/ofx':
   self.allow(a,'finance',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');n=fin.import_ofx(c,records,get,save,d['account'],base64.b64decode(d['data'],validate=True));audit(c,a,'importar OFX','bankaccounts',{'id':d['account']})
   return self.reply({'count':n})
  if p=='/api/reconcile':
   self.allow(a,'finance',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');r=get(c,'banktransactions',d['id'])
    if not r:raise ValueError('Movimento bancário inexistente')
    if d.get('action')=='undo':
     r.update(status='Pendente',cashmove='');save(c,'banktransactions',r);audit(c,a,'desconciliar','banktransactions',r);return self.reply(r)
    m=get(c,'cashmoves',d.get('cashmove'))
    if not m or m.get('physical') or r.get('status')=='Conciliado':raise ValueError('Selecione movimento bancário não conciliado')
    signed=fin.cents(m['amount'])*(1 if m['direction']=='Entrada' else -1)
    if signed!=r['signedCents']:raise ValueError('Valor ou direção divergentes')
    if m.get('account') and m['account']!=r['account']:raise ValueError('Conta bancária divergente')
    if any(x.get('cashmove')==m['id'] and x.get('status')=='Conciliado' for x in records(c,'banktransactions')):raise ValueError('Movimento já conciliado')
    r.update(status='Conciliado',cashmove=m['id']);save(c,'banktransactions',r);audit(c,a,'conciliar','banktransactions',r)
   return self.reply(r)
  if p=='/api/bulk':
   kind=d['kind'];self.allow(a,AREAS[kind],True)
   # Only admin may execute mass edits; foreign-key lookups use existing records.
   if not access.admin(a):raise PermissionError('Importação/manutenção em massa restrita a administrador')
   raw=base64.b64decode(d['data'],validate=True) if d.get('data') else None
   with db() as c:
    c.execute('BEGIN IMMEDIATE');r=bulk.process(c,records,get,save,a,kind,raw,d.get('updates'),d.get('commit') is True)
    if d.get('commit') is True:audit(c,a,'importação/manutenção em massa',kind,{'id':str(r['count'])})
   return self.reply(r)
  if p=='/api/network-map':
   self.allow(a,'clients',True)
   if company().get('networkMap')=='Não':raise PermissionError('Mapa de rede desativado')
   cid=d['client'];nodes=d.get('nodes',[]);links=d.get('links',[])
   if not isinstance(nodes,list) or not isinstance(links,list) or len(nodes)>300 or len(links)>600:raise ValueError('Limite do diagrama excedido')
   with db() as c:
    c.execute('BEGIN IMMEDIATE')
    if not get(c,'clients',cid):raise ValueError('Cliente inexistente')
    ids=set()
    previous=get(c,'networkmaps',cid) or {}
    old_nodes={n['id']:n for n in previous.get('nodes',[])}
    for n in nodes:
     if not isinstance(n,dict) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,80}',str(n.get('id',''))) or n['id'] in ids:raise ValueError('Identificador inválido')
     ids.add(n['id'])
     for key in ('x','y'):
      if not math.isfinite(float(n[key])) or not 0<=float(n[key])<=10000:raise ValueError('Posição inválida')
     if n.get('machine'):
      m=get(c,'machines',n['machine'])
      if not m or m.get('client')!=cid:raise ValueError('Máquina de outro cliente')
     for key in ('name','type','ip','connection','notes','zone'):n[key]=str(n.get(key,''))[:500]
     password=n.pop('wifiPassword',None)
     n.pop('wifiPasswordEnc',None);n.pop('wifiPasswordUnavailable',None)
     if n['type'] in ('Roteador','Access point','Modem de internet'):
      n['ssid']=str(n.get('ssid',''))[:500]
      if password is None:
       old_secret=old_nodes.get(n['id'],{}).get('wifiPasswordEnc')
       if old_secret:n['wifiPasswordEnc']=old_secret
      elif not isinstance(password,str) or len(password)>500:raise ValueError('Senha Wi-Fi inválida')
      elif password:n['wifiPasswordEnc']=cipher().encrypt(password.encode()).decode()
     else:n.pop('ssid',None)
    for l in links:
     if l.get('from') not in ids or l.get('to') not in ids or l['from']==l['to'] or l.get('type') not in ('Ethernet','Wi-Fi','USB','Serial','Fibra','Bluetooth','Energia','Outro'):raise ValueError('Conexão inválida')
    r=save(c,'networkmaps',{'id':cid,'client':cid,'name':'Mapa de rede','nodes':nodes,'links':links});audit(c,a,'salvar topologia','networkmaps',r)
   return self.reply(public_row('networkmaps',r,a))
  if p=='/api/visit-pair':
   self.allow(a,'support',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');v=get(c,'visits',d['id'])
    if v and (v.get('tracking') or {}).get('expiresAt',time.time()+1)<=time.time():tracking.stop(c,v,save);v=get(c,'visits',d['id'])
    result=tracking.issue(c,v,a,(get(c,'company','company') or {}).get('location')=='Sim')
    audit(c,a,'parear aplicativo de visita','visits',v)
   return self.reply(result)
  if p=='/api/visit-track':
   self.allow(a,'support',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');v=get(c,'visits',d['id'])
    action=d.get('action')
    if not v or (not access.admin(a) and (not a.get('employee') or v.get('technician')!=a['employee'])):raise PermissionError('Visita não atribuída')
    if action=='stop':
     tracking.stop(c,v,save);audit(c,a,'encerrar rastreamento','visits',v)
     return self.reply({'ok':True})
    tracking.check_visit(v,a,(get(c,'company','company') or {}).get('location')=='Sim')
    track=v.get('tracking') or {'active':False,'points':[]}
    if action=='start':
     if track.get('active') and track.get('mode')=='android' and track.get('expiresAt',0)>time.time():raise ValueError('Aplicativo Android já ativo. Encerre-o antes de iniciar no navegador.')
     c.execute('DELETE FROM mobile_tracking WHERE visit=?',(v['id'],))
     track={'active':True,'started':access.now(),'lastSeen':access.now(),'mode':'web','points':track.get('points',[])[-tracking.MAX_POINTS:]}
    elif action=='point':
     if not track.get('active') or track.get('mode')=='android':raise PermissionError('Compartilhamento web não ativo')
     tracking.append_point(track,d);track['lastSeen']=access.now()
    else:raise ValueError('Ação inválida')
    v['tracking']=track;save(c,'visits',v)
    if action!='point':audit(c,a,action+' rastreio','visits',v)
   return self.reply({'ok':True})
  if p=='/api/portal-key':
   self.allow(a,'clients',True)
   with db() as c:
    cid=d.get('client')
    if not get(c,'clients',cid):raise ValueError('Cliente inexistente')
    if d.get('revoke'):
     c.execute('DELETE FROM portal_keys WHERE client=?',(cid,));audit(c,a,'revogar portal','clients',{'id':cid});return self.reply({'ok':True})
    token=secrets.token_urlsafe(36)
    c.execute('INSERT OR REPLACE INTO portal_keys VALUES(?,?)',(cid,hashlib.sha256(token.encode()).hexdigest()));audit(c,a,'gerar acesso portal','clients',{'id':cid})
   return self.reply({'token':token})
  if p=='/api/os-signature':
   self.allow(a,'support',True)
   from PIL import Image
   from io import BytesIO
   raw=str(d.get('image',''))
   if not raw.startswith('data:image/png;base64,') or len(raw)>600000:raise ValueError('Imagem inválida')
   try:
    im=Image.open(BytesIO(base64.b64decode(raw.split(',',1)[1],validate=True)))
    if im.width>1800 or im.height>1000:raise ValueError('Imagem muito grande')
    im=im.convert('RGBA');out=BytesIO();im.save(out,format='PNG')
   except Exception:raise ValueError('Assinatura inválida')
   signer=str(d.get('signer','')).strip()[:150]
   if not signer:raise ValueError('Informe o nome de quem assina')
   with db() as c:
    c.execute('BEGIN IMMEDIATE');r=get(c,'os',d.get('id'))
    if not r or r.get('signature') or r.get('status')=='Cancelado':raise ValueError('OS inexistente, cancelada ou já assinada')
    r['signature']={'signer':signer,'image':'data:image/png;base64,'+base64.b64encode(out.getvalue()).decode(),'date':access.now(),'operator':a['login']};save(c,'os',r);audit(c,a,'registrar assinatura','os',r)
   return self.reply({'ok':True})
  if p=='/api/alert-ack':
   with db() as c:
    if d.get('id') not in {x['id'] for x in monitor.alerts(c,records,access,a,get(c,'company','company') or {})}:raise ValueError('Alerta inexistente')
    c.execute('INSERT OR REPLACE INTO note_seen VALUES(?,?,?)',(a['login'],d['id'],'alert'))
   return self.reply({'ok':True})
  if p=='/api/cash':
   self.allow(a,'finance',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');r=commerce.cash_action(c,records,get,save,a,d)
    if d['action']=='entry':
     for f,kind in [('category','financialcategories'),('center','costcenters'),('account','bankaccounts'),('client','clients'),('contract','contracts')]:
      if d.get(f) and not get(c,kind,d[f]):raise ValueError('Referência inválida')
      if d.get(f):r[f]=d[f]
     if r.get('physical') and r.get('account'):raise ValueError('Dinheiro não movimenta conta bancária')
     r=save(c,'cashmoves',r)
    if d['action']!='preview':audit(c,a,d['action'],'cash',r)
   return self.reply(r)
  if p=='/api/convert-order':
   self.allow(a,'commercial',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');r=get(c,'orders',d['id'])
    if not r or r.get('status')=='Cancelado':raise ValueError('Pedido inválido')
    if r.get('sale'):return self.reply(get(c,'sales',r['sale']))
    if not r.get('itemRows'):raise ValueError('Cadastre os itens antes de converter')
    selected_warehouses={wh.location(get(c,'stocklots',x.get('lot')) or {}) for x in r['itemRows'] if x.get('lot')}
    warehouse=next(iter(selected_warehouses)) if len(selected_warehouses)==1 else wh.MAIN
    num=ops64.next_number(c,records,'sales','VD');sale=save(c,'sales',commerce.items(c,get,{'name':num,'number':num,'client':r['client'],'itemRows':r['itemRows'],'saleDiscount':r.get('saleDiscount',0),'notes':r.get('notes',''),'warehouse':warehouse,'status':'Pendente','date':commerce.today(),'order':r['id']}));r.update(sale=sale['id'],status='Convertido');save(c,'orders',r);audit(c,a,'converter pedido','orders',r)
   return self.reply(sale)
  if p=='/api/post-document':
   k=d['kind']
   if k not in ('sales','os','certissued'):raise ValueError('Documento inválido')
   self.allow(a,AREAS[k],True);self.allow(a,'finance',True)
   if k!='certissued':self.allow(a,'stock',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');r=get(c,k,d['id'])
    if not r:raise ValueError('Documento inexistente')
    if r.get('posted'):return self.reply(r)
    if d.get('account') and not get(c,'bankaccounts',d['account']):raise ValueError('Conta bancária inválida')
    if d.get('contract') and (not get(c,'contracts',d['contract']) or get(c,'contracts',d['contract']).get('client')!=r.get('client')):raise ValueError('Contrato inválido')
    r.update(paymentMethod=d.get('paymentMethod'),paymentMode=d.get('paymentMode'),dueDate=d.get('dueDate'),account=d.get('account'),contract=d.get('contract'))
    if k=='sales':
     r['installments']=d.get('installments') or 1
     r['tendered']=d.get('tendered') or ''
     r['paymentLines']=d.get('paymentLines') or []
     r['number']=r.get('number') or ops64.next_number(c,records,'sales','VD')
    if k=='sales' and d.get('seller'):
     emp=get(c,'employees',d['seller'])
     if not emp:raise ValueError('Vendedor inválido')
     rate=float(emp.get('commissionRate') or 0)
     if not 0<=rate<=100:raise ValueError('Comissão inválida')
     r['seller']=emp['id'];r['commission']=str(os_tools.cash(number(r['amount'])*rate/100))
    kitEmp=d.get('kitTechnician') if k=='os' else None
    if kitEmp and (kitEmp!=r.get('technician') or not get(c,'employees',kitEmp)):raise ValueError('Kit deve pertencer ao técnico responsável pela OS')
    prec=[x for x in records(c,'kituses') if k=='os' and x.get('os')==r['id'] and x.get('status')=='Consumido']
    from decimal import Decimal
    pre=[]
    for u in prec:
     if u['technician']!=r.get('technician'):raise ValueError('Consumo pertence a outro técnico')
     for x in u['allocations']:pre.append({'product':u['product'],'lot':x['lot'],'serial':x.get('serial',''),'left':Decimal(x['quantity'])})
    def consume_move(c,product,quantity,reason,source,a,chosen=None):
     if quantity<0 and pre:
      left=Decimal(str(-quantity));alloc=[]
      for x in pre:
       if x['product']==product and (x['lot'] or '')==(chosen or '') and x['left']>0 and left>0:
        take=min(x['left'],left);x['left']-=take;left-=take;alloc.append({'lot':x['lot'],'serial':x['serial'],'quantity':str(take)})
      if alloc:
       if left:
        if kitEmp:alloc+=stock.kit_consume(c,records,get,save,kitEmp,product,left,source,a,chosen)
        else:alloc+=move(c,product,-float(left),reason,source,a,chosen).get('lots',[])
       return save(c,'stockmoves',{'product':product,'quantity':quantity,'reason':'Consumo kit registrado na OS','source':source,'lots':alloc,'date':commerce.today(),'operator':a['login']})
     if kitEmp and quantity<0:
      allocations=stock.kit_consume(c,records,get,save,kitEmp,product,__import__('decimal').Decimal(str(-quantity)),source,a,chosen)
      return save(c,'stockmoves',{'product':product,'quantity':quantity,'reason':'Consumo kit técnico','source':source,'technician':kitEmp,'lots':allocations,'date':commerce.today(),'operator':a['login']})
     return move(c,product,quantity,reason,source,a,chosen,r.get('warehouse') or wh.MAIN if k=='sales' else None)
    r=commerce.post(c,records,get,save,consume_move,a,k,r)
    if any(x['left']>0 for x in pre):raise ValueError('OS não contém todos os itens já consumidos do kit. Revise itens ou estorne o consumo.')
    for u in prec:u['status']='Finalizado';save(c,'kituses',u)
    if k=='sales' and number(r.get('commission'))>0:
     category=next((x['id'] for x in records(c,'financialcategories') if x['name']=='Comissões'),None)
     save(c,'payables',{'name':'Comissão '+r['name'],'client':r.get('client') or '','contract':r.get('contract'),'source':r['id']+'-commission','sourceKind':'commission','seller':r['seller'],'category':category,'date':commerce.today(),'competence':commerce.today(),'amount':r['commission'],'paid':0,'status':'Pendente'})
    audit(c,a,'finalizar',k,r)
   return self.reply(r)
  if p=='/api/logout':
   access.logout(DB,self.headers);return self.reply({'ok':True},headers={'Set-Cookie':'ac_session=; Max-Age=0; Path=/'})
  if p=='/api/password':
   if a.get('owner'):raise ValueError('Configure a senha técnica no ambiente do servidor')
   current=str(d.get('current',''));new=str(d.get('new',''))
   if len(new)<12 or not access.authenticate(DB,a['login'],current):raise ValueError('Senha atual incorreta ou nova senha menor que 12 caracteres')
   with db() as c:c.execute('UPDATE jj_users SET password=? WHERE login=?',(access.passwd_hash(new),a['login']));c.execute('DELETE FROM ac_sessions WHERE login=?',(a['login'],))
   return self.reply({'ok':True})
  if p=='/api/users':
   if not access.admin(a):raise PermissionError('Acesso administrativo')
   access.save_user(DB,a,d);return self.reply({'ok':True})
  if p=='/api/profiles':return self.reply(access.save_profile(DB,a,d))
  if p=='/api/license':
   self.allow(a,'technical',True)
   pub=os.getenv('AC_LICENSE_PUBLIC','')
   if not pub:raise ValueError('Configure AC_LICENSE_PUBLIC no servidor')
   with db() as c:
    iid=c.execute("SELECT value FROM config WHERE key='installation'").fetchone()[0]
    try:result=license_tool.verify(d['token'],pub,iid)
    except Exception:raise ValueError('Contrachave inválida ou vencida')
    c.execute("INSERT OR REPLACE INTO config VALUES('license',?)",(d['token'],))
   return self.reply(result)
  if p=='/api/drive':
   self.allow(a,'settings',True);return self.reply(drive_backup.backup(DB,FILES,True) if d.get('run') else drive_backup.save(d))
  if p=='/api/drive-direct':
   if not access.admin(a):raise PermissionError('Acesso administrativo')
   if d.get('action')=='connect':
    if self.client_address[0] not in ('127.0.0.1','::1'):raise PermissionError('Autorize no navegador do próprio servidor')
    return self.reply(drive_direct.connect(DATA,cipher(),d))
   if d.get('action')=='run':return self.reply(drive_direct.backup(DATA,DB,FILES,cipher(),True))
   if d.get('action') in ('pause','disconnect','resume'):return self.reply(drive_direct.disable(DATA,cipher(),d['action']=='disconnect',d['action']=='resume'))
   raise ValueError('Ação inválida')
  if p=='/api/restore-cancel':
   if not access.admin(a):raise PermissionError('Acesso administrativo')
   restore.cancel(DATA);return self.reply({'ok':True})
  if p=='/api/birthday-seen':
   with db() as c:c.execute('INSERT OR REPLACE INTO note_seen VALUES(?,?,?)',(a['login'],'birthday',datetime.now(access.SAO_PAULO).date().isoformat()))
   return self.reply({'ok':True})
  if p=='/api/backup-now':
   self.allow(a,'settings',True);return self.reply({'path':local_backup(True)})
  if p=='/api/enroll':
   if not (access.admin(a) or access.can(a,'technical',True)):raise PermissionError('Somente administrador ou responsável técnico')
   m=d['id'];token=secrets.token_urlsafe(32)
   with db() as c:
    rec=get(c,'machines',m)
    if not rec:raise ValueError('Máquina inexistente')
    rec['agentEnrolledAt']=access.now();rec.pop('lastSeen',None);save(c,'machines',rec)
    c.execute('INSERT OR REPLACE INTO agent_keys VALUES(?,?)',(m,hashlib.sha256(token.encode()).hexdigest()));audit(c,a,'gerar credencial Agent','machines',{'id':m})
   return self.reply({'machine':m,'token':token})
  if p=='/api/knowledge-upload':
   self.allow(a,'support',True);raw=base64.b64decode(d['content'],validate=True)
   if len(raw)>10*1024*1024:raise ValueError('Limite de 10 MB por arquivo')
   id=str(uuid.uuid4());article=str(d['article']);name=Path(d['name']).name[:150]
   with db() as c:
    if not get(c,'knowledge',article):raise ValueError('Artigo não encontrado')
    (FILES/id).write_bytes(cipher().encrypt(raw));c.execute("INSERT INTO attachments VALUES(?,?,?,?,?)",(id,article,name,access.now(),'knowledge'));audit(c,a,'anexar arquivo','knowledge',{'id':article})
   return self.reply({'ok':True})
  if p=='/api/upload':
   self.allow(a,'clients',True);client=d['client'];raw=base64.b64decode(d['content'],validate=True)
   if len(raw)>20*1024*1024:raise ValueError('Limite de 20 MB')
   id=str(uuid.uuid4());name=Path(d['name']).name[:150];kind=d.get('kind','file')
   with db() as c:
    cust=get(c,'clients',client)
    if not cust:raise ValueError('Cliente inexistente')
    if kind=='cert':
     if not access.admin(a):raise PermissionError('Certificados: acesso exclusivo de administradores')
     info=cert_info(raw,d.get('password',''),cust.get('cnpj'));name=info['cnpj']+'.pfx'
     normalized=cert_export(raw,d.get('password',''),cust.get('cnpj'))
     c.execute('INSERT INTO config VALUES(?,?)',('cert-export:'+id,cipher().encrypt(normalized).decode()))
     info['exportReady']=True;cust['certificate']=info;cust['certificateId']=id;save(c,'clients',cust)
    (FILES/id).write_bytes(cipher().encrypt(raw));c.execute('INSERT INTO attachments VALUES(?,?,?,?,?)',(id,client,name,access.now(),kind));audit(c,a,'enviar arquivo','clients',cust)
   return self.reply({'ok':True})
  if p=='/api/cert-prepare':
   if not access.admin(a):raise PermissionError('Certificados: acesso exclusivo de administradores')
   id=str(d['id'])
   with db() as c:
    r=c.execute("SELECT * FROM attachments WHERE id=? AND kind='cert'",(id,)).fetchone()
    if not r:raise ValueError('Certificado inexistente')
    cust=get(c,'clients',r['client']);raw=cipher().decrypt((FILES/id).read_bytes());normalized=cert_export(raw,str(d.get('password','')),cust.get('cnpj'))
    c.execute('INSERT INTO config VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',('cert-export:'+id,cipher().encrypt(normalized).decode()))
    if cust.get('certificateId')==id:
     cust['certificate']['exportReady']=True;save(c,'clients',cust)
    audit(c,a,'preparar certificado','clients',cust)
   return self.reply({'ok':True})
  if p=='/api/note-seen':
   id=str(d.get('id',''))
   with db() as c:
    n=get(c,'notes',id)
    if not n or not note_target(n,a):raise PermissionError('Nota não atribuída')
    c.execute('INSERT INTO note_seen VALUES(?,?,?) ON CONFLICT(login,note) DO UPDATE SET version=excluded.version',(a['login'],id,n.get('updated','')))
   return self.reply({'ok':True})
  if p=='/api/justification-self':
   if not a.get('employee'):raise PermissionError('Funcionário não vinculado')
   day=datetime.fromisoformat(str(d.get('date',''))).date().isoformat();reason=str(d.get('reason','')).strip()[:2000]
   if not reason:raise ValueError('Informe a justificativa')
   minutes=int(d.get('minutes') or 0)
   if not 0<=minutes<=1440:raise ValueError('Minutos inválidos')
   with db() as c:
    rec=save(c,'justifications',{'technician':a['employee'],'date':day,'reason':reason,'fullDay':'Sim' if d.get('fullDay')=='Sim' else 'Não','minutes':minutes,'status':'Pendente','operator':a['login']});audit(c,a,'solicitar justificativa','justifications',rec)
   return self.reply(rec)
  if p=='/api/point-correction':
   self.allow(a,'staff',True)
   day=date.fromisoformat(d['date'])
   if day>datetime.now(access.SAO_PAULO).date():raise ValueError('Não é permitido corrigir datas futuras')
   emp=str(d['employee']);row=point_grid.correction(d)
   with db() as c:
    c.execute('BEGIN IMMEDIATE')
    if not get(c,'employees',emp):raise ValueError('Funcionário inválido')
    rec=save(c,'pointcorrections',{**row,'technician':emp,'date':day.isoformat(),'operator':a['login']})
    audit(c,a,'ajuste de apuração','pointcorrections',rec)
   return self.reply(rec)
  if p=='/api/point-schedule':
   self.allow(a,'staff',True)
   row=point_grid.normalize_schedule(d)
   with db() as c:
    c.execute('BEGIN IMMEDIATE')
    old=get(c,'schedules',str(d.get('id',''))) if d.get('id') else None
    if d.get('id') and not old:raise ValueError('Horário não localizado')
    rec=save(c,'schedules',{**(old or {}),**row,'operator':a['login']})
    audit(c,a,'salvar jornada','schedules',rec)
   return self.reply(rec)
  if p=='/api/point-assign':
   self.allow(a,'staff',True)
   start=date.fromisoformat(d['start']);end=date.fromisoformat(d['end']) if d.get('end') else None
   if end and end<start:raise ValueError('Vigência inválida')
   employees=d.get('employees')
   if not isinstance(employees,list) or not employees or len(employees)>500:raise ValueError('Selecione funcionários')
   with db() as c:
    c.execute('BEGIN IMMEDIATE');s=get(c,'schedules',d['schedule'])
    if not s or s.get('status')=='Inativo':raise ValueError('Horário não ativo')
    existing=records(c,'scales')
    for eid in set(employees):
     if not get(c,'employees',eid):raise ValueError('Funcionário inválido')
     if any(x.get('technician')==eid and x.get('status')=='Ativa' and (not x.get('endDate') or x['endDate']>=start.isoformat()) and (not end or not x.get('startDate') or x['startDate']<=end.isoformat()) for x in existing):raise ValueError('Há escala vigente sobreposta. Encerre a anterior em Escalas de trabalho antes de vincular.')
    for eid in set(employees):
     row=save(c,'scales',{'name':s['name'],'technician':eid,'schedule':s['id'],'startDate':start.isoformat(),'endDate':end.isoformat() if end else '', 'cycle':'Semanal','weekdays':'0,1,2,3,4,5,6','status':'Ativa','operator':a['login']})
     audit(c,a,'vincular jornada','scales',row)
   return self.reply({'count':len(set(employees))})
  if p=='/api/punch-self':
   if company().get('timeclock')!='Sim':raise PermissionError('Controle de ponto desativado')
   emp=a.get('employee')
   if not emp:raise PermissionError('Vincule o usuário a um funcionário')
   kind=str(d.get('type',''))
   if kind not in ('Entrada','Saída','Intervalo','Retorno'):raise ValueError('Tipo de marcação inválido')
   instant=datetime.now(timezone.utc);now=instant.astimezone(access.SAO_PAULO);rid=str(d.get('requestId') or uuid.uuid4())
   if not re.fullmatch(r'[0-9a-zA-Z_-]{16,80}',rid):raise ValueError('Identificador inválido')
   geo=None
   if isinstance(d.get('location'),dict):
    try:
     lat,lon,acc=(float(d['location'][k]) for k in ('lat','lon','accuracy'))
     if not all(math.isfinite(v) for v in (lat,lon,acc)) or not -90<=lat<=90 or not -180<=lon<=180 or not 0<=acc<=100000:raise ValueError()
     geo={'lat':lat,'lon':lon,'accuracy':acc}
    except (KeyError,TypeError,ValueError):raise ValueError('Localização inválida')
   image=None
   if d.get('photo'):
    try:image=punch_photo(base64.b64decode(d['photo'],validate=True))
    except Exception:raise ValueError('Foto inválida; capture novamente ou registre sem foto com justificativa')
   with db() as c:
    c.execute('BEGIN IMMEDIATE')
    old=get(c,'punches',rid)
    if old:
     if old.get('technician')!=emp or old.get('type')!=kind:raise PermissionError('Identificador de marcação em uso')
     return self.reply(old)
    e=get(c,'employees',emp)
    if not e or e.get('status')=='Inativo':raise PermissionError('Funcionário inativo')
    photoid=''
    if image:
     photoid=str(uuid.uuid4());(FILES/photoid).write_bytes(cipher().encrypt(image))
     c.execute('INSERT INTO attachments VALUES(?,?,?,?,?)',(photoid,rid,'evidencia.jpg',access.now(),'punchphoto'))
    rec=save(c,'punches',{'id':rid,'technician':emp,'date':now.date().isoformat(),'time':now.strftime('%H:%M:%S'),'type':kind,'method':'Celular' if d.get('mobile') else 'Portal','operator':a['login'],'recordedAt':instant.isoformat(),'location':geo,'photoId':photoid,'evidenceNote':str(d.get('evidenceNote',''))[:500]})
    audit(c,a,'marcação pelo funcionário','punches',rec)
   return self.reply(rec)
  if p=='/api/checkin':
   self.allow(a,'support',True)
   if company().get('location')!='Sim':raise PermissionError('Localização desativada')
   with db() as c:
    v=get(c,'visits',d['id'])
    if not v or v.get('status')!='Em visita':raise ValueError('Abra uma visita em andamento')
    lat=float(d['lat']);lon=float(d['lon'])
    if not -90<=lat<=90 or not -180<=lon<=180:raise ValueError('Coordenada inválida')
    v.update(checkin={'lat':lat,'lon':lon,'at':access.now(),'login':a['login']});save(c,'visits',v);audit(c,a,'check-in autorizado','visits',v)
   return self.reply({'ok':True})
  if p=='/api/monthly':
   self.allow(a,'finance',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');plan=get(c,'monthly',d['id'])
    if not plan:raise ValueError('Plano não encontrado')
    if plan.get('billingCycle'):raise ValueError('Use Gerenciar ou Renovar mensalidades para o ciclo atual')
    qty=int(plan.get('quantity') or 0);start=datetime.fromisoformat(plan['date']).date();amount=number(plan['amount'])
    if not 1<=qty<=120 or amount<=0:raise ValueError('Quantidade de 1 a 120 e valor positivo obrigatórios')
    existing={r.get('planIndex') for r in records(c,'receivables') if r.get('plan')==plan['id']}
    count=0
    for i in range(qty):
     if i+1 in existing:continue
     n=start.month-1+i;y=start.year+n//12;m=n%12+1;due=start.replace(year=y,month=m,day=min(start.day,calendar.monthrange(y,m)[1]))
     save(c,'receivables',{'client':plan['client'],'name':f"{plan.get('name','Mensalidade')}.{i+1}",'group':'Mensalidade','date':due.isoformat(),'amount':amount,'paid':0,'status':'Pendente','method':plan.get('method') or 'Pix','boletoStatus':'A emitir' if plan.get('method')=='Boleto' else '', 'plan':plan['id'],'planIndex':i+1});count+=1
    audit(c,a,'gerar mensalidades','monthly',plan)
   return self.reply({'count':count})
  if p=='/api/settle':
   self.allow(a,'finance',True);k=d['kind']
   if k not in ['receivables','payables']:raise ValueError('Tipo inválido')
   with db() as c:
    c.execute('BEGIN IMMEDIATE');row=settle_row(c,a,k,get(c,k,d['id']),d)
   return self.reply(row)
  if p=='/api/xml-products':
   self.allow(a,'stock')
   result=xml_products.extract(d.get('files'))
   if d.get('action')=='export':return self.reply(xml_products.export(result),typ='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename=produtos-xml.xlsx'})
   if d.get('action')!='preview':raise ValueError('Ação inválida')
   return self.reply(xml_products.preview(result))
  if p=='/api/grid-stock':
   self.allow(a,'stock',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');prod=get(c,'products',d.get('id'))
    if not prod or prod.get('type')=='Serviço':raise ValueError('Produto inválido')
    if d.get('quantity') in ('',None) or d.get('expected') in ('',None):raise ValueError('Informe quantidade')
    desired=os_tools.dec(d['quantity'],'Quantidade')
    expected=wh.D(d['expected'])
    if not expected.is_finite() or expected!=wh.D(prod.get('quantity')):raise ValueError('O saldo mudou; atualize a grade e tente novamente')
    if desired==expected:return self.reply(prod)
    inv=save(c,'inventories',{'product':prod['id'],'expected':float(expected),'counted':float(desired),'location':'principal','date':commerce.today(),'status':'Em conferência','notes':'Ajuste direto na grade de produtos','operator':a['login']})
    row=apply_inventory(c,inv['id'],a);audit(c,a,'ajustar estoque pela grade','inventories',row)
    return self.reply(get(c,'products',prod['id']))
  if p=='/api/count':
   self.allow(a,'stock',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');row=apply_inventory(c,d['id'],a);audit(c,a,'aplicar inventário','inventories',row)
   return self.reply(row)
  if p=='/api/move':
   self.allow(a,'stock',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');prod=get(c,'products',d['product'])
    if prod and prod.get('serialControl')=='Sim' and number(d['quantity'])>0:raise ValueError('Use entrada por série')
    row=move(c,d['product'],number(d['quantity']),d.get('reason','Manual'),'manual',a);audit(c,a,'movimentar','stockmoves',row)
   return self.reply(row)
  if p=='/api/menu':
   model=d.get('menu')
   if not isinstance(model,list) or len(model)>20:raise ValueError('Menu inválido')
   seen=set()
   for g in model:
    if not isinstance(g,list) or len(g)!=2 or not isinstance(g[0],str) or len(g[0])>80 or not isinstance(g[1],list) or len(g[1])>100:raise ValueError('Menu inválido')
    for k in g[1]:
     if not isinstance(k,str) or len(k)>50 or k in seen:raise ValueError('Item de menu inválido')
     seen.add(k)
   with db() as c:c.execute('INSERT INTO config VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',('menu:'+a['login'],json.dumps(model)))
   return self.reply({'ok':True})
  if p=='/api/boleto-status':
   self.allow(a,'finance',True)
   with db() as c:
    c.execute('BEGIN IMMEDIATE');r=get(c,'receivables',d['id'])
    if not r or r.get('status')=='Cancelado':raise ValueError('Lançamento não encontrado')
    if d.get('boletoStatus') not in ['A emitir','Emitido','Baixado']:raise ValueError('Situação inválida')
    r.update(method='Boleto',boletoStatus=d['boletoStatus'],boletoNumber=str(d.get('boletoNumber',''))[:100],bank=str(d.get('bank',''))[:100])
    save(c,'receivables',r);audit(c,a,'atualizar controle do boleto','receivables',r)
   return self.reply(r)
  if p=='/api/fiscal':
   if not (access.can(a,'clients',True) or access.can(a,'support',True)):raise PermissionError('Sem permissão para editar dados fiscais')
   client=d['client']
   with db() as c:
    if not get(c,'clients',client):raise ValueError('Cliente não encontrado')
    key='fiscal:'+client;old=c.execute('SELECT value FROM config WHERE key=?',(key,)).fetchone()
    cfg=json.loads(cipher().decrypt(old[0].encode())) if old else {}
    for f in ['prodId','prodCSC','testId','testCSC']:
     if f in d:cfg[f]=str(d[f])[:2000]
    secret=cipher().encrypt(json.dumps(cfg).encode()).decode();c.execute('INSERT INTO config VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(key,secret));audit(c,a,'alterar dados fiscais','clients',{'id':client})
   return self.reply({'ok':True})
  if p=='/api/logo':
   kind=d.get('kind','company');id=d.get('id','company')
   if kind not in ('company','houses','versions','systems','employees','products'):raise ValueError('Tipo de logo inválido')
   self.allow(a,AREAS[kind],True)
   if kind=='company' and not access.admin(a):raise PermissionError('Administrador necessário')
   from PIL import Image
   from io import BytesIO
   raw=base64.b64decode(d['data'],validate=True)
   if len(raw)>2000000:raise ValueError('Imagem excede 2 MB')
   im=Image.open(BytesIO(raw));
   if im.width*im.height>16000000:raise ValueError('Imagem muito grande')
   im.verify();im=Image.open(BytesIO(raw));im.thumbnail((1600,900) if kind=='company' and d.get('slot')=='loginBackground' else (640,256) if kind=='company' else (256,256))
   out=BytesIO();im.convert('RGBA').save(out,format='PNG')
   with db() as c:
    r=get(c,kind,id)
    if not r:raise ValueError('Salve o cadastro antes de enviar o logo')
    if kind=='company':
     slot=d.get('slot','logo')
     if slot not in ('logo','menuLogo','compactLogo','loginLogo','loginBackground'):raise ValueError('Imagem inválida')
     filename='company-'+slot+'.png';(DATA/filename).write_bytes(out.getvalue());r[slot]='/company-image/'+slot+'?v='+str(int(time.time()))
    else:r['logoData']='data:image/png;base64,'+base64.b64encode(out.getvalue()).decode()
    save(c,kind,r)
   return self.reply({'ok':True})
  if p=='/api/record':
   pub=os.getenv('AC_LICENSE_PUBLIC','')
   if pub:
    with db() as c:
     iid=c.execute("SELECT value FROM config WHERE key='installation'").fetchone()[0];lic=c.execute("SELECT value FROM config WHERE key='license'").fetchone()
     try:license_tool.verify(lic[0] if lic else '',pub,iid)
     except Exception:raise PermissionError('Licença necessária para alterações')
   k=d['kind'];self.allow(a,AREAS[k],True)
   row=d.get('row',{});id=row.get('id')
   with db() as c:
    c.execute('BEGIN IMMEDIATE');old=get(c,k,id) if id else None
    if k in ('cashmoves','cashsessions','dayclosings','banktransactions','networkmaps','fieldtemplates','fieldruns','stocklots','lotmoves','kitbalances','kituses','fieldexpenses','stocklosses','purchases','purchasesuggestions','automationrules','automationevents','warehouses','warehousebalances','stocktransfers','salesreturns','printjobs','licensingrules','cnpjlicenses'):raise ValueError('Use as operações específicas')
    if k in ('clients','company') and d.get('action')!='delete':route_tools.normalize_geo(row,old)
    if k=='softwares':
     if d.get('action')=='delete':
      if any(id in (m.get('softwareIds') or []) for m in records(c,'machines')):raise ValueError('Software vinculado a um terminal; desvincule antes de excluir')
     else:
      combined={**(old or {}),**row}
      n=terminal_tools.clean(combined.get('name',''))
      if not n:raise ValueError('Informe o nome do software')
      h=combined.get('house','')
      if h and not get(c,'houses',h):raise ValueError('Software house inválida')
      release=terminal_tools.clean(combined.get('release',''))
      if any(x['id']!=id and x.get('name','').casefold()==n.casefold() and x.get('house','')==h and x.get('release','').casefold()==release.casefold() for x in records(c,'softwares')):raise ValueError('Software já cadastrado')
      row={key:val for key,val in row.items() if key in ('id','name','house','release','notes')}
      row.update(name=n,house=h,release=release,notes=terminal_tools.clean(combined.get('notes',''),2000))
    if k=='machines' and 'softwareIds' in row:
     ids=row['softwareIds']
     if not isinstance(ids,list) or len(ids)>200 or any(not isinstance(x,str) or not get(c,'softwares',x) for x in ids):raise ValueError('Software inválido')
     row['softwareIds']=list(dict.fromkeys(ids))
    if k=='versions' and d.get('action')!='delete':
     scope=row.get('licenseScope',(old or {}).get('licenseScope','Terminal')) or 'Terminal'
     if scope not in ('Terminal','CNPJ'):raise ValueError('Tipo de licenciamento inválido')
     row['licenseScope']=scope
     lc.version_price(row,old)
    if k=='houses' and 'licenseScopes' in row:
     raw=row.pop('licenseScopes')
     if isinstance(raw,str):raw=json.loads(raw)
     if not isinstance(raw,dict) or len(raw)>500:raise ValueError('Configuração de licenciamento inválida')
     for vid,scope in raw.items():
      ver=get(c,'versions',vid)
      if not old or not ver or ver.get('house')!=id or scope not in ('Terminal','CNPJ'):raise ValueError('Sistema não pertence à software house ou tipo inválido')
      if ver.get('licenseScope','Terminal')!=scope:
       ver['licenseScope']=scope;save(c,'versions',ver);audit(c,a,'alterar escopo de licença','versions',ver)
    if k=='employees' and not access.admin(a):raise PermissionError('Cadastro de funcionários restrito ao administrador')
    if k=='employees':
     gender=row.get('gender',(old or {}).get('gender',''))
     if gender not in ('','Feminino','Masculino','Outro'):raise ValueError('Sexo inválido')
     if gender=='Outro' and not str(row.get('genderOther',(old or {}).get('genderOther',''))).strip():raise ValueError('Informe a descrição')
     if gender!='Outro':row['genderOther']=''

    if k=='clienttasks' and d.get('action')!='delete':row=client_task_tools.validate(c,get,row,old,a,access.now)
    if k=='tickets' and old and old.get('status')=='Resolvido' and not access.admin(a):raise PermissionError('Atendimento resolvido: somente administrador pode alterar')
    if k=='tickets':
     if (old or {}).get('status')==ops64.TICKET_TRANSFERRED or (old or {}).get('os'):raise ValueError('Atendimento encaminhado: continue pela OS vinculada')
     if row.get('status')==ops64.TICKET_TRANSFERRED:raise ValueError('Use a ação Gerar OS')
     for f in ('os','handoffAt','handoffBy','handoffLegacy'):row.pop(f,None)
    if k in ('os','visits'):
     canceled='Cancelado' if k=='os' else 'Cancelada'
     if d.get('action')=='delete' or row.get('status')==canceled:raise ValueError('Use a ação Cancelar ou Excluir na ficha do registro')
     if old and old.get('status')==canceled:raise ValueError('Registro cancelado protegido contra alterações')
    if k=='visits':
     merged={**(old or {}),**row}
     if merged.get('os'):
      o=get(c,'os',merged['os'])
      if not o or o.get('client')!=merged.get('client'):raise ValueError('OS não pertence ao cliente da visita')
      if o.get('status')=='Cancelado':raise ValueError('OS cancelada não permite novas visitas ou alterações')
      if o.get('technician') and o['technician']!=merged.get('technician'):raise ValueError('Técnico da visita deve ser o responsável da OS')
     row.pop('tracking',None)
     if old and (row.get('status',old.get('status'))!='Em visita' or row.get('technician',old.get('technician'))!=old.get('technician')):
      tracking.stop(c,old,save)
      if old.get('tracking'):row['tracking']=old['tracking']
    if k=='os':
     selected_templates=row.pop('checklistTemplateIds',[])
     if not isinstance(selected_templates,list) or len(selected_templates)>100 or any(not isinstance(t,str) for t in selected_templates):raise ValueError('Seleção de checklists inválida')
     row.pop('ticket',None)
     if old and old.get('ticket') and row.get('client',old.get('client'))!=old.get('client'):raise ValueError('Cliente da OS vinculada não pode ser alterado')
     if old and any(u.get('os')==id and u.get('status')=='Consumido' for u in records(c,'kituses')) and (d.get('action')=='delete' or row.get('status')=='Cancelado' or row.get('technician',old.get('technician'))!=old.get('technician')):raise ValueError('Estorne o consumo do kit antes de cancelar, excluir ou trocar o técnico')
     if old and any(x.get('os')==id for x in records(c,'fieldruns')) and any(row.get(f,old.get(f))!=old.get(f) for f in ('client','technician')):raise ValueError('OS com checklist vinculado: cliente e técnico não podem ser alterados')
     row.pop('signature',None)
     if old and old.get('signature'):raise ValueError('OS assinada protegida contra edição')
    if k in ('sales','orders','os','certissued'):
     for f in ('posted','postedDate','receivable','receivables','paymentLines','paymentBreakdown','change','sale','order','costTotal'):row.pop(f,None)
     if old and (old.get('posted') or (k=='sales' and old.get('status')=='Cancelado') or (k=='orders' and old.get('sale'))):raise ValueError('Documento movimentado/convertido protegido contra alterações')
    if k in ('contracts','monthly'):
     for f in ('billingCycle','billingDocument','billingDate','billingQuantity','billingAmount','billingInterval','billingDays','billingNotes'):row.pop(f,None)
     if d.get('action')!='delete':
      if k=='contracts':
       row['name']=(old or {}).get('name') or ops64.next_number(c,records,'contracts','CTR')
       row['number']=(old or {}).get('number') or row['name']
      if k=='monthly' and not old:raise ValueError('Crie um contrato no Financeiro do cliente; mensalidades são cobranças do contrato')
      merged={**(old or {}),**row};cid=merged.get('client')
      if not get(c,'clients',cid):raise ValueError('Cliente inválido')
      if 'links' in row:
       links=lc.validate_links(c,records,get,merged,row['links'],old)
       row['links']=links
       row['system']=links[0][2:] if len(links)==1 and links[0].startswith('s:') else ''
       row['machine']=links[0][2:] if len(links)==1 and links[0].startswith('m:') else ''
      elif isinstance((old or {}).get('links'),list):
       if any(f in row and row[f]!=(old or {}).get(f) for f in ('system','machine')):raise ValueError('Atualize os vínculos usando a lista de sistemas')
       links=lc.validate_links(c,records,get,merged,lc.contract_links(merged),old)
      else:
       links=lc.contract_links(merged)
       if len(links)>1:raise ValueError('Use a lista de sistemas para vincular várias instalações')
       lc.validate_links(c,records,get,merged,links,old)
      lc.contract_prices(c,records,get,row,old,links)
      merged={**(old or {}),**row}
      if merged.get('status')=='Ativo':
       changed=not old or any(merged.get(f)!=old.get(f) for f in ('client','name','method','status')) or set(lc.contract_links(merged))!=set(lc.contract_links(old or {}))
       if changed:
        scopes=lc.link_scopes(c,records,merged)
        for pk in ('contracts','monthly'):
         for other in records(c,pk):
          if (pk==k and other['id']==id) or other.get('status')!='Ativo':continue
          if other.get('client')==cid and lc.norm(merged.get('name')).strip() and lc.norm(merged.get('name')).strip()==lc.norm(other.get('name')).strip():raise ValueError('Já existe contrato ativo com este número / título no cliente')
          if merged.get('method')=='Boleto' and other.get('method')=='Boleto' and scopes&lc.link_scopes(c,records,other):raise ValueError('Já existe cobrança por boleto ativa para um dos sistemas/terminais; gerencie ou renove o contrato existente')

    if k=='contracts':
     for f in ('slaHours','includedHours','includedVisits','extraHourPrice','adjustmentPercent'):
      if row.get(f) not in ('',None):os_tools.dec(row[f],f)
    if k=='tickets' and d.get('action')!='delete':
     contract=get(c,'contracts',row.get('contract') or (old or {}).get('contract'))
     if contract and contract.get('client')!=(row.get('client') or (old or {}).get('client')):raise ValueError('Contrato não pertence ao cliente')
     if contract and not old and not row.get('deadline') and float(contract.get('slaHours') or 0)>0:
      row['deadline']=(datetime.now(access.SAO_PAULO)+timedelta(hours=float(contract['slaHours']))).date().isoformat()
      row['slaUntil']=(datetime.now(timezone.utc)+timedelta(hours=float(contract['slaHours']))).isoformat()
    if k=='rmas' and d.get('action')!='delete':
     merged={**(old or {}),**row}
     if not get(c,'products',merged.get('product')) or not get(c,'suppliers',merged.get('supplier')):raise ValueError('Informe produto e fornecedor')
     if merged.get('client') and not get(c,'clients',merged['client']):raise ValueError('Cliente inexistente')
     if merged.get('os') and not get(c,'os',merged['os']):raise ValueError('OS inexistente')
     ops64.rma_number(c,records,row,old)
    if k=='equipmenthistory' and row.get('machine'):
     m=get(c,'machines',row['machine'])
     if not m or m.get('client')!=row.get('client') :raise ValueError('Terminal não pertence ao cliente')
    if k=='paymentmethods':
     if d.get('action')=='delete':raise ValueError('Inative a espécie em vez de excluir')
     n=str(row.get('name','')).strip()[:80]
     if not n or any(x['id']!=id and x['name'].casefold()==n.casefold() for x in records(c,k)):raise ValueError('Nome inválido ou duplicado')
     if old and old['name']!=n:raise ValueError('Inative e crie outra espécie para preservar o histórico')
     shortcut=str(row.get('shortcut') or '')
     if shortcut and (not re.fullmatch(r'F(?:[1-9]|1[0-2])',shortcut) or any(x['id']!=id and x.get('shortcut')==shortcut and x.get('status')=='Ativo' for x in records(c,k))):raise ValueError('Atalho inválido ou já utilizado')
     row['name']=n
    if k in ['stockmoves','payments']:raise ValueError('Registro protegido')
    if k=='punches' and old:raise ValueError('Marcação original protegida. Use justificativa ou ajuste de banco de horas.')
    if k=='punches':
     for f in ('photoId','location','recordedAt'):row.pop(f,None)
     raise ValueError('Registre o ponto pelo botão Registrar meu ponto. Para correções, use justificativas ou ajustes.')
    if k=='employees' and d.get('action')=='delete' and c.execute('SELECT 1 FROM ac_user_options WHERE employee=?',(id,)).fetchone():raise ValueError('Funcionário vinculado a usuário; inative em vez de excluir')
    if k=='notes' and 'recipients' in row:
     ids=row['recipients']
     if not isinstance(ids,list) or not ids or any(x!='todos' and not get(c,'employees',x) for x in ids):raise ValueError('Selecione destinatários válidos')
    if k=='machines':
     normalize_tags(c,row)
     if d.get('action')!='delete':terminal_tools.normalize(row,old)
    if k=='certissued':
     combined={**(old or {}),**row}
     if not combined.get('name') or not combined.get('expiry') or not combined.get('issued'):raise ValueError('Titular, emissão e validade obrigatórios')
     if datetime.fromisoformat(combined['expiry']).date()<datetime.fromisoformat(combined['issued']).date():raise ValueError('Validade anterior à emissão')
    if k=='equipment':
     product=get(c,'products',row.get('product') or (old or {}).get('product'))
     row['name']=(product or {}).get('name') or row.get('serial') or (old or {}).get('name') or 'Comodato'
     if row.get('status')=='Devolvido' and not row.get('returnedAt'):row['returnedAt']=datetime.now(access.SAO_PAULO).date().isoformat()
    if k in ('scales','justifications','bankadjust') and not get(c,'employees',row.get('technician') or (old or {}).get('technician')):raise ValueError('Selecione um funcionário')
    if k=='scales':
     if not get(c,'schedules',row.get('schedule') or (old or {}).get('schedule')):raise ValueError('Selecione um horário')
     combined={**(old or {}),**row}
     if not combined.get('startDate'):raise ValueError('Informe a vigência inicial')
     if combined.get('endDate') and combined['endDate']<combined['startDate']:raise ValueError('Vigência final anterior à inicial')
     if combined.get('cycle')=='Cíclica' and (int(combined.get('workDays') or 0)<1 or int(combined.get('offDays') or 0)<0):raise ValueError('Informe dias trabalhados e folgas do ciclo')
    if k=='bankadjust':
     row['minutes']=int(row.get('minutes',0));
     if not row.get('reason') or abs(row['minutes'])>10080:raise ValueError('Justificativa e minutos válidos obrigatórios')
    if k=='justifications' and row.get('status') not in ('Pendente','Aprovada','Recusada'):raise ValueError('Situação inválida')
    if k=='notes' and old and not access.admin(a) and old.get('operator')!=a['login']:raise PermissionError('Nota de outro operador')
    if k=='inventories' and old and old.get('status')=='Aplicado':raise ValueError('Inventário aplicado é imutável')
    if k in ['receivables','payables'] and old and old.get('sourceKind'):raise ValueError('Cobrança vinculada a documento; utilize a baixa financeira')
    if k in ['receivables','payables'] and old:
     row['paid']=old.get('paid',0)
     if old.get('status') in ['Pago','Parcial']:raise ValueError('Lançamento baixado protegido contra alterações')
    if k in ['receivables','payables']:
     for f in ('source','sourceKind','plan','planIndex','recurringId','seriesId','installment','installments'):row.pop(f,None)
     fin.validate(c,get,k,{**(old or {}),**row})
     if not access.admin(a) and number(row.get('discount'))>number((old or {}).get('discount')):raise PermissionError('Desconto financeiro exige administrador')
     if not old:row['paid']=0;row['status']='Pendente'
    if k=='recurring':
     r={**(old or {}),**row};kind=r.get('kind')
     if kind not in ('receivables','payables'):raise ValueError('Tipo inválido')
     fin.validate(c,get,kind,r)
     if r.get('endDate') and fin.day(r['endDate'])<fin.day(r['date']):raise ValueError('Término anterior ao início')
     if old and any(row.get(f,old.get(f))!=old.get(f) for f in ('date','kind')):raise ValueError('Início e tipo fixos. Encerre e crie outra recorrência.')
    if k=='financialcategories' and row.get('nature') not in fin.NATURES:raise ValueError('Natureza inválida')
    if k in ('productcategories','productdepartments'):
     f='category' if k=='productcategories' else 'department'
     n=str(row.get('name') or (old or {}).get('name') or '').strip()[:120]
     if not n or any(x['id']!=id and x['name'].casefold()==n.casefold() for x in records(c,k)):raise ValueError('Nome inválido ou duplicado')
     if old and d.get('action')=='delete' and any(x.get(f)==old['name'] for x in records(c,'products')):raise ValueError('Cadastro em uso')
     if old and d.get('action')!='delete' and old['name']!=n:
      for prod in records(c,'products'):
       if prod.get(f)==old['name']:prod[f]=n;save(c,'products',prod)
     row['name']=n
    if k=='products' and d.get('action')!='delete':
     if old:row['quantity']=old.get('quantity',0)
     row=stock.product_codes(c,records,row,old)
     if not old and row.get('serialControl')=='Sim' and number(row.get('quantity'))>0:raise ValueError('Cadastre séries pela entrada rastreável')
    if k in ('machines','systems') and d.get('action')!='delete':
     candidate={**(old or {}),**row}
     cm={x['id']:x for x in records(c,'machines')};cv={x['id']:x for x in records(c,'versions')};cc={x['id']:x for x in records(c,'clients')}
     if lc.cnpj_scope(candidate,k,cc,cm,cv):
      for field in ('license','expiry'):
       if field in row and row[field]!=(old or {}).get(field) and row[field] not in ('',None):raise ValueError('Licença por CNPJ: cadastre a chave e o vencimento na guia Sistemas do cliente')
       row.pop(field,None)
    if k=='machines':
     row.pop('updateJob',None)
    if k=='machines' and old:
     for field in ['telemetry','lastSeen','agentEnrolledAt','agentConfig','updateJob']:
      if field in old:row[field]=old[field]
    if k=='clients':
     for field in ['certificate','certificateId']:
      row.pop(field,None)
      if old and field in old:row[field]=old[field]
    if k=='company':
     if row.get('cashBlind','Não') not in ('Sim','Não'):raise ValueError('Conferência cega inválida')
     if row.get('blockNegativeStock','Sim') not in ('Sim','Não'):raise ValueError('Política de estoque inválida')
     for f,lo,hi in [('agentOffline',1,1440),('agentDisk',1,100),('agentBackup',1,8760)]:
      if f in row and not lo<=float(row[f])<=hi:raise ValueError('Limite de monitoramento inválido')
    if k=='company' and not access.admin(a):raise PermissionError('Acesso administrativo')
    if k=='company' and not access.admin(a):
     for f in ['location','timeclock','footer']:
      if f in row and row[f]!=(old or {}).get(f):raise PermissionError('Parâmetro restrito ao administrador técnico')
    if k in ['punches','visits'] and company().get('timeclock' if k=='punches' else 'location')!='Sim' and k=='punches':raise PermissionError('Módulo de ponto desativado')
    if d.get('action')=='delete':
     if k in ['clients','products','machines','company','punches','receivables','payables','sales','os','inventories','bankaccounts','financialcategories','recurring','costcenters','rmas']:raise ValueError('Registro protegido; use alteração de situação')
     if k=='tags' and old and any(old['name'].casefold() in [t.casefold() for t in tag_list(m.get('tags'))] for m in records(c,'machines')):raise ValueError('Tag em uso: renomeie ou retire dos terminais antes de excluir')
     if old:c.execute('DELETE FROM records WHERE kind=? AND id=?',(k,id));audit(c,a,'excluir',k,old)
     return self.reply({'ok':True})
    if k=='inventories' and not old:
     prod=get(c,'products',row.get('product'));row['expected']=number(prod.get('quantity')) if prod else 0;row['status']='Em conferência'
    if k=='tickets' and not old:
     row['createdBy']=a['login'];row['technician']=row.get('technician') or a.get('employee','');row['protocol']='AT-'+uuid.uuid4().hex[:8].upper();row['opened']=access.now()
    if k=='tickets' and row.get('status')=='Resolvido' and (not old or old.get('status')!='Resolvido'):row['closed']=access.now()
    if k in ('sales','orders') and ('itemRows' in row or not old):row=commerce.items(c,get,{**(old or {}),**row})
    if k=='certissued' and 'amount' in row:row['amount']=str(os_tools.cash(row['amount']))
    if k=='sales':
     row['warehouse']=wh.valid(c,get,row.get('warehouse') or (old or {}).get('warehouse'))
     row['number']=(old or {}).get('number') or ops64.next_number(c,records,'sales','VD')
     row['name']=row['number']
     if row.get('client') and not get(c,'clients',row['client']):raise ValueError('Cliente inválido')
    if k=='os':
     row['number']=(old or {}).get('number') or ops64.next_number(c,records,'os','OS')
     if not (old or {}).get('name'):row['name']=row['number']
    if k=='os':
     for line in row.get('itemRows') or []:
      if not isinstance(line,dict):raise ValueError('Item inválido')
      serial=str(line.get('serial','')).strip()
      prod=get(c,'products',line.get('product')) if line.get('product') else None
      if serial and prod and prod.get('serialControl')=='Sim' and not line.get('lot'):
       matches=[x for x in records(c,'stocklots') if x.get('product')==prod['id'] and str(x.get('serial','')).casefold()==serial.casefold()]
       if len(matches)!=1:raise ValueError('Série não localizada no estoque: '+serial)
       line['lot']=matches[0]['id']
     row=os_tools.normalize(row,old,get(c,'company','company') or {},lambda kind,id:get(c,kind,id))
    if k=='fees':row['amount']=str(os_tools.cash(row.get('amount')))
    if k=='tags':
     n=str(row.get('name','')).strip()[:60]
     if not n or ',' in n or ';' in n:raise ValueError('Nome de tag inválido')
     if any(x['id']!=id and x['name'].casefold()==n.casefold() for x in records(c,'tags')):raise ValueError('Já existe uma tag com esse nome')
     row['name']=n
     if old and old['name']!=n:
      for m in records(c,'machines'):
       ts=tag_list(m.get('tags'))
       if any(t.casefold()==old['name'].casefold() for t in ts):
        m['tags']=', '.join(dict.fromkeys(n if t.casefold()==old['name'].casefold() else t for t in ts));save(c,'machines',m)
    row['operator']=a['login'];row=save(c,k,{**(old or {}),**row})
    if k=='os' and selected_templates:
     emp=row.get('technician');cid=row.get('client')
     if not emp or not get(c,'employees',emp) or not get(c,'clients',cid):raise ValueError('Selecione cliente e técnico responsável para vincular os checklists')
     if not access.admin(a) and emp!=a.get('employee'):raise PermissionError('Atribuição a outro técnico restrita a administrador')
     existing={x.get('template') for x in records(c,'fieldruns') if x.get('os')==row['id']}
     for tid in dict.fromkeys(selected_templates):
      if tid in existing:continue
      t=get(c,'fieldtemplates',tid)
      if not t:raise ValueError('Modelo de checklist inexistente')
      run=save(c,'fieldruns',{'os':row['id'],'name':t['name'],'client':cid,'technician':emp,'template':tid,'sections':t['sections'],'answers':{},'status':'Pendente','date':commerce.today()})
      audit(c,a,'vincular checklist à OS','fieldruns',run)
    if k=='contracts':
     if row.get('system'):
      system=get(c,'systems',row['system'])
      if not system or system.get('client')!=row.get('client'):raise ValueError('Sistema não pertence ao cliente')
     row['generatedCount']=contract_finance(c,row,a) if not old or d.get('syncFinance') else 0;save(c,k,row)
    if k=='recurring':fin.recurring(c,records,get,save)
    if k=='tickets' and old and old.get('status')=='Resolvido':
     changes={f:{'antes':old.get(f),'depois':row.get(f)} for f in ('status','name','description','solution','technician','client') if old.get(f)!=row.get(f)}
     access.audit(DB,a,'alterar atendimento resolvido',k,{'id':row['id'],'client':row.get('client'),'changes':changes},c)
    else:audit(c,a,'alterar' if old else 'criar',k,row)
   return self.reply(row)
  self.reply({'error':'Não encontrado'},404)
if __name__=='__main__':
 restore.apply(DATA);init();p=argparse.ArgumentParser();p.add_argument('--host',default='127.0.0.1');p.add_argument('--port',type=int,default=8093);p.add_argument('--cert');p.add_argument('--key');p.add_argument('--stop-file',type=Path);p.add_argument('--ready-file',type=Path);args=p.parse_args()
 if bool(args.cert)!=bool(args.key):p.error('Informe certificado e chave juntos')
 if args.host not in ['127.0.0.1','localhost','::1'] and not args.cert:p.error('Acesso de rede exige HTTPS')
 server=ThreadingHTTPServer((args.host,args.port),Handler)
 if args.cert:
  ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(args.cert,args.key);server.socket=ctx.wrap_socket(server.socket,server_side=True,do_handshake_on_connect=False)
 local_worker=threading.Thread(target=loop,daemon=True);local_worker.start();drive_worker=threading.Thread(target=drive_backup.loop,args=(DB,FILES,SHUTDOWN),daemon=True);drive_worker.start()
 print('AutomaCentral em '+('https' if args.cert else 'http')+'://'+args.host+':'+str(args.port),flush=True)
 if args.stop_file:
  server.daemon_threads=False
  def monitor_stop():
   while not args.stop_file.exists():time.sleep(.25)
   SHUTDOWN.set();server.shutdown()
  threading.Thread(target=monitor_stop,daemon=True).start()
 if args.ready_file:args.ready_file.write_text(str(os.getpid()),encoding='ascii')
 try:server.serve_forever()
 finally:
  SHUTDOWN.set();server.server_close()
  if args.stop_file:
   local_worker.join();drive_worker.join()
  if args.ready_file:args.ready_file.unlink(missing_ok=True)

