"""Stage validated data-only restoration; apply before server begins serving."""
import base64,os,re,shutil,sqlite3,tempfile,threading,time,uuid,zipfile,json
from pathlib import Path
from contextlib import closing
from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
LOCK=threading.Lock()
LIMIT=2*1024**3
MAGIC=b'ACBACK01'
PAT=re.compile(r'dados/(?:automacentral\.sqlite3|vault\.key|company-[A-Za-z]+\.png|anexos/[a-fA-F0-9-]{16,64})$')
def key(password,salt):
    if len(password)<12:raise ValueError('Senha do backup deve ter pelo menos 12 caracteres')
    return PBKDF2HMAC(algorithm=hashes.SHA256(),length=32,salt=salt,iterations=600000).derive(password.encode())
def encrypt(source,dest,password):
    salt=os.urandom(16);nonce=os.urandom(12);header=MAGIC+salt+nonce
    c=Cipher(algorithms.AES(key(password,salt)),modes.GCM(nonce)).encryptor();c.authenticate_additional_data(header)
    with open(source,'rb') as f,open(dest,'wb') as o:
        o.write(header)
        for chunk in iter(lambda:f.read(1024*1024),b''):o.write(c.update(chunk))
        o.write(c.finalize());o.write(c.tag)
def decrypt(source,dest,password):
    with open(source,'rb') as f:
        header=f.read(36)
        if len(header)!=36 or header[:8]!=MAGIC:raise ValueError('Arquivo criptografado inválido')
        f.seek(-16,2);tag=f.read(16);end=f.tell()-16;f.seek(36)
        c=Cipher(algorithms.AES(key(password,header[8:24])),modes.GCM(header[24:],tag)).decryptor();c.authenticate_additional_data(header)
        with open(dest,'wb') as o:
            while f.tell()<end:o.write(c.update(f.read(min(1024*1024,end-f.tell()))))
            try:o.write(c.finalize())
            except Exception:raise ValueError('Senha incorreta ou backup adulterado')
def allowed_name(name):return bool(PAT.fullmatch(name))
def stage(data,stream,length,password=''):
    data=Path(data)
    if not 0<length<=LIMIT:raise ValueError('Arquivo deve ter até 2 GB')
    with LOCK,tempfile.TemporaryDirectory(dir=data) as tmp:
        root=Path(tmp);src=root/'upload';remaining=length
        with src.open('wb') as f:
            while remaining:
                b=stream.read(min(1024*1024,remaining))
                if not b:raise ValueError('Upload interrompido')
                f.write(b);remaining-=len(b)
        with src.open('rb') as f:encrypted=f.read(8)==MAGIC
        if encrypted:dest=root/'decoded.zip';decrypt(src,dest,password);src=dest
        extracted=root/'validated';extracted.mkdir();(extracted/'anexos').mkdir()
        with zipfile.ZipFile(src) as z:
            entries=[i for i in z.infolist() if allowed_name(i.filename)]
            if len(entries)>50000 or sum(i.file_size for i in entries)>LIMIT or len({i.filename for i in entries})!=len(entries):raise ValueError('Backup acima do limite ou com arquivos duplicados')
            for i in entries:
                dst=extracted/i.filename.removeprefix('dados/')
                with z.open(i) as f,dst.open('wb') as o:shutil.copyfileobj(f,o,1024*1024)
        db=extracted/'automacentral.sqlite3'
        if not db.is_file():raise ValueError('Backup não contém a base AutomaCentral')
        # Commit the validated changes and close the handle before moving the
        # extracted directory; Windows does not allow moving an open SQLite file.
        with closing(sqlite3.connect(db,timeout=20)) as c, c:
            c.execute('PRAGMA trusted_schema=OFF')
            tables={x[0] for x in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {'records','attachments','jj_users','config'}<=tables or c.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Base inválida ou corrompida')
            attachments=[x[0] for x in c.execute('SELECT id FROM attachments')]
            for a in attachments:
                if not isinstance(a,str) or not re.fullmatch('[a-fA-F0-9-]{16,64}',a) or not (extracted/'anexos'/a).is_file():raise ValueError('Backup incompleto: anexo ausente')
            if attachments and not (extracted/'vault.key').is_file():raise ValueError('Backup incompleto: chave do cofre ausente')
            if 'ac_sessions' in tables:c.execute('DELETE FROM ac_sessions')
            if 'mobile_tracking' in tables:c.execute('DELETE FROM mobile_tracking')
            # Do not reactivate old tracking sessions when restoring.
            for id,raw in c.execute("SELECT id,data FROM records WHERE kind='visits'").fetchall():
                r=json.loads(raw)
                if isinstance(r.get('tracking'),dict):r['tracking']['active']=False;r['tracking'].pop('mobileSession',None);c.execute("UPDATE records SET data=? WHERE kind='visits' AND id=?",(json.dumps(r,ensure_ascii=False),id))
            count=c.execute('SELECT count(*) FROM records').fetchone()[0]
        pending=data/'restore-pending'
        if pending.exists():raise ValueError('Já há restauração aguardando reinício. Cancele antes de enviar outra.')
        os.replace(extracted,pending)
        return {'pending':True,'records':count,'attachments':len(attachments),'message':'Backup validado. Reinicie o servidor para restaurar; dados atuais serão preservados antes da troca.'}
def status(data):return {'pending':(Path(data)/'restore-pending').exists()}
def cancel(data):
    with LOCK:
        p=Path(data)/'restore-pending'
        if p.exists():shutil.rmtree(p)
def apply(data):
    data=Path(data);pending=data/'restore-pending';journal=data/'restore-journal.json'
    def rollback(j):
        old=Path(j['old'])
        for name in j['names']:
            src=old/name;dst=data/name
            if src.exists():
                if dst.is_dir():shutil.rmtree(dst)
                elif dst.exists():dst.unlink()
                os.replace(src,dst)
            elif name not in j['existing'] and dst.exists():
                if dst.is_dir():shutil.rmtree(dst)
                else:dst.unlink()
        journal.unlink(missing_ok=True)
    if journal.exists():
        j=json.loads(journal.read_text());rollback(j)
        if pending.exists():os.replace(pending,data/('restore-incomplete-'+uuid.uuid4().hex))
        return
    if not pending.exists():return
    old=data/('pre-restauracao-'+time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6]);old.mkdir()
    names=sorted(set(['automacentral.sqlite3','automacentral.sqlite3-wal','automacentral.sqlite3-shm','vault.key','drive-direct.enc','anexos']+[p.name for p in data.glob('company-*.png')]+[p.name for p in pending.glob('company-*.png')]))
    j={'old':str(old),'names':names,'existing':[n for n in names if (data/n).exists()]}
    tmp=journal.with_suffix('.tmp');tmp.write_text(json.dumps(j));os.replace(tmp,journal)
    try:
        for n in names:
            if (data/n).exists():os.replace(data/n,old/n)
        for n in names:
            if (pending/n).exists():os.replace(pending/n,data/n)
        finished=data/('restore-applied-'+uuid.uuid4().hex);os.replace(pending,finished);journal.unlink();shutil.rmtree(finished)
    except BaseException:
        rollback(j)
        if pending.exists():os.replace(pending,data/('restore-failed-'+uuid.uuid4().hex))
        raise
