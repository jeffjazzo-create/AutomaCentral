"""Backups completos para Google Drive via rclone configurado pelo proprietário."""
import os, json, re, time, uuid, subprocess, threading, tempfile
from pathlib import Path
from datetime import datetime, timezone
import backup_local
ROOT=Path(__file__).resolve().parent
CONFIG=ROOT/'dados'/'drive-backup.json'
LOCK=threading.Lock()
def config():
    try:c=json.loads(CONFIG.read_text())
    except (OSError,ValueError):c={}
    return {'enabled':False,'remote':'','hours':24,'lastSuccess':0,'lastAttempt':0,'status':'Não configurado','installation':uuid.uuid4().hex[:12],**c}
def store(c):
    CONFIG.parent.mkdir(exist_ok=True)
    temp=CONFIG.with_suffix('.tmp');temp.write_text(json.dumps(c,ensure_ascii=False));os.chmod(temp,0o600);os.replace(temp,CONFIG)
def valid_remote(value):
    if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*:[^\\\x00-\x1f]{1,250}',value) or any(x in ('..','.') for x in value.split(':',1)[1].split('/')):
        raise ValueError('Informe remote:pasta (ex.: gdrive:AutomaCentral/Backups).')
    return value.rstrip('/')
def save(p):
    with LOCK:
        c=config();remote=valid_remote(str(p.get('remote','')).strip());h=int(p.get('hours',24))
        if h<1 or h>720:raise ValueError('Intervalo entre 1 e 720 horas.')
        c.update(enabled=bool(p.get('enabled')),remote=remote,hours=h,keep=max(1,min(100,int(p.get("keep",10)))));store(c);return c
def run_cmd(*args):
    try:return subprocess.run(['rclone',*args,'--contimeout','20s','--timeout','5m'],check=True,capture_output=True,text=True,timeout=1800).stdout
    except FileNotFoundError:raise RuntimeError('Instale o rclone e configure uma conta Google Drive.')
    except subprocess.TimeoutExpired:raise RuntimeError('Tempo limite do rclone.')
    except subprocess.CalledProcessError:raise RuntimeError('O rclone não concluiu a operação. Verifique autorização, espaço e pasta.')
def backup(db,files,force=False):
    if not LOCK.acquire(blocking=False):return {'status':'Backup já em andamento.'}
    try:
        c=config()
        if not force and (not c['enabled'] or time.time()-max(c.get('lastSuccess',0),c.get('lastAttempt',0))<c['hours']*3600):return c
        remote=valid_remote(c['remote'])
        # namespace individual; never delete unrelated backups
        prefix='AutomaCentral-'+c['installation']+'-'
        c['lastAttempt']=int(time.time());c['status']='Preparando e enviando backup';store(c)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
                path=Path(tmp)/(prefix+stamp+'.zip')
                backup_local.make_backup(db,files,path,include_system=True)
                run_cmd('copyto',str(path),remote+'/'+path.name)
                info=json.loads(run_cmd('lsjson','--stat',remote+'/'+path.name))
                if info.get('Size')!=path.stat().st_size:raise RuntimeError('A verificação de tamanho não confirmou a cópia.')
                names=run_cmd('lsf','--files-only',remote).splitlines()
                own=sorted([n for n in names if re.fullmatch(re.escape(prefix)+r'\d{8}T\d{12}Z\.zip',n)],reverse=True)
                # Remove no more than our verified old snapshots, after successful new upload.
                for name in own[max(1,min(100,int(c.get("keep",10)))):]:run_cmd('deletefile',remote+'/'+name)
            c['lastSuccess']=int(time.time());c['status']='Backup confirmado no Google Drive'
        except Exception as e:c['status']=str(e)[:250]
        store(c);return c
    finally:LOCK.release()
def loop(db,files,stop=None):
    while stop is None or not stop.is_set():
        try:backup(db,files)
        except Exception:pass
        if stop is None:time.sleep(60)
        else:stop.wait(60)
