"""Direct Drive OAuth for Windows desktop: own credentials, PKCE and loopback callback."""
import base64,hashlib,secrets,json,threading,time,tempfile,os,urllib.request,urllib.parse,http.client
from http.server import HTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from datetime import datetime,timezone
import backup_local,restore_tools
LOCK=threading.RLock();RUN=threading.Lock();PENDING=None
TOKEN='https://oauth2.googleapis.com/token'
API='https://www.googleapis.com/drive/v3/'
SCOPE='https://www.googleapis.com/auth/drive.file'
def read(data,cipher):
    try:return json.loads(cipher.decrypt((Path(data)/'drive-direct.enc').read_bytes()))
    except FileNotFoundError:return {}
def write(data,cipher,c):
    p=Path(data)/'drive-direct.enc';tmp=p.with_suffix('.tmp');tmp.write_bytes(cipher.encrypt(json.dumps(c).encode()));os.replace(tmp,p)
def status(data,cipher):
    with LOCK:
        c=read(data,cipher)
        return {'connected':bool(c.get('refresh_token')),'enabled':bool(c.get('enabled')),'hours':c.get('hours',24),'folder':c.get('folderName','AutomaCentral Backups'),'status':c.get('status','Não conectado'),'lastSuccess':c.get('lastSuccess',0),'pending':bool(PENDING)}
def token(params):
    with urllib.request.urlopen(urllib.request.Request(TOKEN,data=urllib.parse.urlencode(params).encode(),headers={'Content-Type':'application/x-www-form-urlencoded'}),timeout=30) as r:return json.load(r)
def connect(data,cipher,p):
    global PENDING
    cid=str(p.get('clientId','')).strip();secret=str(p.get('clientSecret','')).strip();password=str(p.get('password',''))
    if not cid.endswith('.apps.googleusercontent.com') or not secret or len(password)<12:raise ValueError('Informe credencial OAuth Desktop e senha de backup de pelo menos 12 caracteres')
    hours=int(p.get('hours',24))
    if not 1<=hours<=720:raise ValueError('Intervalo inválido')
    with LOCK:
        if PENDING:raise ValueError('Há uma autorização em andamento. Aguarde ou cancele no navegador.')
        state=secrets.token_urlsafe(32);verifier=secrets.token_urlsafe(64)
        challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
        class Callback(BaseHTTPRequestHandler):
            def log_message(self,*a):pass
            def do_GET(self):
                q=urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query);ok=False
                if urllib.parse.urlparse(self.path).path=='/' and q.get('state',[''])[0]==state:
                    try:
                        code=q['code'][0]
                        result=token({'code':code,'client_id':cid,'client_secret':secret,'redirect_uri':redirect,'code_verifier':verifier,'grant_type':'authorization_code'})
                        if not result.get('refresh_token'):raise ValueError('Google não retornou autorização duradoura')
                        with LOCK:write(data,cipher,{'clientId':cid,'clientSecret':secret,'password':password,'refresh_token':result['refresh_token'],'hours':hours,'enabled':True,'folderName':'AutomaCentral Backups','status':'Conectado','installation':secrets.token_hex(8)})
                        ok=True
                    except Exception:pass
                    done.set()
                message=('Google Drive conectado. Volte ao AutomaCentral.' if ok else 'Autorização não concluída. Volte ao AutomaCentral.').encode('utf-8')
                self.send_response(200 if ok else 400);self.send_header('Content-Type','text/plain; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(message)));self.end_headers();self.wfile.write(message)
        http=HTTPServer(('127.0.0.1',0),Callback);http.timeout=1;done=threading.Event();redirect='http://127.0.0.1:'+str(http.server_port)+'/'
        PENDING=done
        def wait():
            global PENDING
            try:
                deadline=time.monotonic()+300
                while not done.is_set() and time.monotonic()<deadline:http.handle_request()
            finally:
                http.server_close()
                with LOCK:
                    if PENDING is done:PENDING=None
        threading.Thread(target=wait,daemon=True).start()
        params={'client_id':cid,'redirect_uri':redirect,'response_type':'code','scope':SCOPE,'access_type':'offline','prompt':'consent','state':state,'code_challenge':challenge,'code_challenge_method':'S256'}
        return {'url':'https://accounts.google.com/o/oauth2/v2/auth?'+urllib.parse.urlencode(params)}
def disable(data,cipher,disconnect=False,resume=False):
    with LOCK:
        if PENDING:raise ValueError('Aguarde a tentativa de conexão terminar')
        if RUN.locked():raise ValueError('Backup em andamento')
        c=read(data,cipher)
        if disconnect:
            (Path(data)/'drive-direct.enc').unlink(missing_ok=True)
        else:
            if not c.get('refresh_token'):raise ValueError('Conecte o Google Drive primeiro')
            c['enabled']=bool(resume);write(data,cipher,c)
        return status(data,cipher)
def request(url,access,body=None,method=None,headers=None):
    h={'Authorization':'Bearer '+access,**(headers or {})}
    with urllib.request.urlopen(urllib.request.Request(url,data=body,method=method,headers=h),timeout=45) as r:return r.headers,json.loads(r.read() or b'{}')
def get_access(c):
    return token({'refresh_token':c['refresh_token'],'client_id':c['clientId'],'client_secret':c['clientSecret'],'grant_type':'refresh_token'})['access_token']
def backup(data,db,files,cipher,force=False):
    if not RUN.acquire(False):return status(data,cipher)
    try:
        with LOCK:
            c=read(data,cipher)
            if not c.get('refresh_token') or (not force and (not c.get('enabled') or time.time()-max(c.get('lastSuccess',0),c.get('lastAttempt',0))<c.get('hours',24)*3600)):return status(data,cipher)
            c['lastAttempt']=int(time.time());c['status']='Preparando backup criptografado';write(data,cipher,c)
        try:
            access=get_access(c);meta={'name':c['folderName'],'mimeType':'application/vnd.google-apps.folder'}
            if not c.get('folderId'):
                _,f=request(API+'files?fields=id',access,json.dumps(meta).encode(),headers={'Content-Type':'application/json'});c['folderId']=f['id']
            with tempfile.TemporaryDirectory() as tmp:
                src=Path(tmp)/'backup.zip';dst=Path(tmp)/('AutomaCentral-'+c['installation']+'-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.acb')
                backup_local.make_backup(db,files,src,include_system=False);restore_tools.encrypt(src,dst,c['password'])
                meta={'name':dst.name,'parents':[c['folderId']]}
                h,_=request('https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&fields=id,size',access,json.dumps(meta).encode(),headers={'Content-Type':'application/json','X-Upload-Content-Type':'application/octet-stream','X-Upload-Content-Length':str(dst.stat().st_size)})
                loc=urllib.parse.urlparse(h['Location'])
                if loc.scheme!='https' or loc.hostname!='www.googleapis.com':raise ValueError('Destino de upload inválido')
                conn=http.client.HTTPSConnection(loc.hostname,timeout=120)
                try:
                    with dst.open('rb') as f:conn.request('PUT',loc.path+('?' +loc.query if loc.query else ''),body=f,headers={'Content-Length':str(dst.stat().st_size),'Content-Type':'application/octet-stream','Authorization':'Bearer '+access})
                    resp=conn.getresponse();raw=resp.read()
                    if resp.status not in (200,201) or int(json.loads(raw).get('size',-1))!=dst.stat().st_size:raise ValueError('Upload sem confirmação')
                finally:conn.close()
            c['lastSuccess']=int(time.time());c['status']='Backup criptografado confirmado no Google Drive'
        except Exception:c['status']='Falha no envio; confirme autorização, pasta, espaço e conexão.'
        with LOCK:write(data,cipher,c)
        return status(data,cipher)
    finally:RUN.release()
