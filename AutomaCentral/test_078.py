"""Regression: SQLite handles explicitly closed before temp cleanup (Windows semantics)."""
import os, tempfile, threading, json, urllib.request, http.cookiejar, shutil, zipfile, io, sqlite3
from pathlib import Path
from contextlib import closing
os.environ['AC_DATA']=tempfile.mkdtemp()
import server as s, backup_local as bl, restore_tools as rt
s.init()
with closing(s.db()) as c,c:
 s.save(c,'clients',{'id':'a','name':'Alfa'})
 fid='11111111-1111-1111-1111-111111111111'
 c.execute("INSERT INTO attachments VALUES(?,?,?,?,?)",(fid,'a','arquivo.txt','2026-12-20','file'))
(s.FILES/fid).write_bytes(b'exemplo de anexo')
(s.DATA/'vault.key').write_bytes(b'test-vault-key')
real_connect=sqlite3.connect
opened={}
class Tracked(sqlite3.Connection):
 def close(self):
  try:return super().close()
  finally:opened.pop(id(self),None)
def tracked(path,*args,**kw):
 kw['factory']=Tracked
 c=real_connect(path,*args,**kw);opened[id(c)]=str(path)
 return c
real_zip=zipfile.ZipFile
def zip_guard(path,*args,**kwargs):
 if str(path).endswith('backup.zip') and args and args[0]=='w':
  assert not opened,('SQLite ainda aberto ao compactar',opened)
 return real_zip(path,*args,**kwargs)
sqlite3.connect=tracked;zipfile.ZipFile=zip_guard
try:
 target=bl.make_backup(s.DB,s.FILES,s.DATA/'direct.zip')
 assert not opened,opened
 with real_zip(target) as z:
  assert z.testzip() is None
  names=set(z.namelist());assert {'operations71.js','licensing_tools.py','operations68.js','warehouse_tools.py','dados/vault.key','dados/anexos/'+fid}<=names
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'db';p.write_bytes(z.read('dados/automacentral.sqlite3'))
   with closing(real_connect(p)) as c:
    assert c.execute("SELECT count(*) FROM records WHERE kind='clients'").fetchone()[0]==1
 # Simulate the Windows move prohibition if any SQLite connection is still live.
 real_replace=os.replace
 def guarded_replace(src,dst):
  if Path(src).name=='validated':
   assert not opened,('SQLite ainda aberto ao mover diretório',opened)
  return real_replace(src,dst)
 os.replace=guarded_replace
 try:
  raw=target.read_bytes();r=rt.stage(s.DATA,io.BytesIO(raw),len(raw));assert r['pending']
  assert not opened
  rt.cancel(s.DATA)
 finally:os.replace=real_replace
finally:sqlite3.connect=real_connect;zipfile.ZipFile=real_zip
# End-to-end through both buttons' HTTP routes.
srv=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
threading.Thread(target=srv.serve_forever,daemon=True).start()
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def api(path,d=None):
 req=urllib.request.Request('http://127.0.0.1:'+str(srv.server_port)+'/api/'+path,data=None if d is None else json.dumps(d).encode(),headers={'Content-Type':'application/json'})
 with op.open(req) as r:return r.read()
api('login',{'login':'central','password':'12345678'})
path=Path(json.loads(api('backup-now',{}))['path']);assert path.is_file()
with real_zip(path) as z:assert z.testzip() is None
with real_zip(io.BytesIO(api('backup'))) as z:
 assert z.testzip() is None and z.read('dados/anexos/'+fid)==b'exemplo de anexo'
srv.shutdown()
print('OK: fechamento explícito de SQLite, backup local, download completo, módulos atuais, anexos e validação da restauração.')
