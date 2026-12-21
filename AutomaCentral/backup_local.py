"""Backup consistente do SQLite + anexos. Executado localmente pelo servidor."""
import sqlite3, zipfile, tempfile, shutil, os, time, threading
from pathlib import Path
from contextlib import closing
from datetime import datetime
LOCK=threading.Lock()
def make_backup(db, folder, target, include_system=True):
    db,folder,target=Path(db),Path(folder),Path(target)
    target.parent.mkdir(parents=True,exist_ok=True)
    with LOCK,tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp); snap=tmp/'automacentral.sqlite3'
        # sqlite3.Connection as a context manager commits/rolls back but does
        # not close its file handle. Windows refuses to delete an open snapshot.
        if not db.is_file():raise FileNotFoundError('Banco de dados não encontrado')
        with closing(sqlite3.connect(db,timeout=20)) as src, closing(sqlite3.connect(snap,timeout=20)) as dst:
            src.backup(dst)
            if dst.execute('PRAGMA quick_check').fetchone()[0]!='ok':
                raise ValueError('Cópia do banco de dados não passou na verificação de integridade')
        # Both handles are closed before zipping and removing the temporary directory.
        with zipfile.ZipFile(tmp/'backup.zip','w',zipfile.ZIP_DEFLATED) as z:
            z.write(snap,'dados/automacentral.sqlite3')
            if include_system:
                root=Path(__file__).resolve().parent
                names=['server.py','access_local.py','backup_local.py','drive_backup.py','index.html','portal.html','app.js','style.css','README.md','agent.ps1','license_tool.py','schema.js','upgrade.js','manifest.webmanifest','sw.js','os_tools.py','point_tools.py','point_grid.py','point-grid.js','commercial_tools.py','monitoring_tools.py','finance_tools.py','bulk_tools.py','stock_tools.py','label_tools.py','tracking_tools.py','certificates_local.py','certificate_share.py','qrencoder_local.py','checklist_tools.py','v60.js','operations64.py','operations64.js','operations65.js','operations67.js','operations68.js','operations69.js','operations70.js','operations71.js','carteira70.js','agent_tools.py','automation_tools.py','knowledge_ai.py','purchase_tools.py','return_tools.py','warehouse_tools.py','print_tools.py','PrintReceipt.ps1','licensing_tools.py','restore_tools.py','drive_direct.py','import_schema.json','Instalar-Atualizar-Windows.cmd','Instalar-Atualizar-Windows.ps1','Instalar-Agent.ps1','Instalar.cmd','Iniciar.cmd','Iniciar-Rede-HTTPS.cmd','Tray.ps1','Iniciar-Bandeja.cmd','AutomaCentral.iss','requirements.txt']
                for name in names:
                    p=root/name
                    if p.is_file():z.write(p,name)
                for p in (root/'public').glob('*'):
                    if p.is_file():z.write(p,'public/'+p.name)
                config=db.parent/'drive-backup.json'
                if config.is_file():z.write(config,'dados/drive-backup.json')
            logo=db.parent/'company-logo.png'
            if logo.is_file():z.write(logo,'dados/company-logo.png')
            for img in db.parent.glob('company-*.png'):
                if img!=logo:z.write(img,'dados/'+img.name)
            vault=db.parent/'vault.key'
            if vault.is_file():z.write(vault,'dados/vault.key')
            for p in folder.iterdir():
                if p.is_file():z.write(p,'dados/anexos/'+p.name)
        # Publish only a fully written ZIP, atomically on the destination disk.
        fd,staging=tempfile.mkstemp(prefix='.'+target.name+'-',suffix='.tmp',dir=target.parent)
        os.close(fd)
        try:
            shutil.copyfile(tmp/'backup.zip',staging)
            os.chmod(staging,0o600)
            os.replace(staging,target)
        finally:
            Path(staging).unlink(missing_ok=True)
    return target
def daily_backups(db,folder,root):
    root=Path(root)
    while True:
        try:
            stamp=datetime.now().strftime('%Y-%m-%d')
            target=root/f'automacentral-{stamp}.zip'
            if not target.exists():
                make_backup(db,folder,target)
                for p in sorted(root.glob('automacentral-????-??-??.zip'),reverse=True)[10:]:p.unlink()
        except Exception as e: print('Backup diário falhou:',str(e))
        time.sleep(1800)
