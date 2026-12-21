"""Local server spooler, fixed document content, explicit retries only."""
import os,json,subprocess,tempfile,textwrap
from pathlib import Path
from os_tools import cash
def money(x):return 'R$ '+f'{cash(x):,.2f}'.replace(',','_').replace('.',',').replace('_','.')
def content(sale,cfg,client,fmt,logo):
    width=39 if fmt=='80' else 89
    lines=[]
    def add(s):
        for line in str(s or '').splitlines():lines.extend(textwrap.wrap(line,width=width) or [''])
    add(cfg.get('trade') or cfg.get('name') or 'AutomaCentral');add('CNPJ: '+str(cfg.get('cnpj') or ''));add(cfg.get('address'));add('RECIBO NÃO FISCAL');add(sale['name']+'  '+str(sale.get('postedDate','')));add('Cliente: '+str(client.get('name') or 'Consumidor'))
    add('-'*width)
    for x in sale.get('itemRows',[]):
        add(x['name']);add(str(x['qty'])+' x '+money(x['unit'])+' = '+money(x['subtotal']))
    add('-'*width);add('Subtotal: '+money(sale.get('subtotal')));add('Desconto: '+money(sale.get('saleDiscount')));add('TOTAL: '+money(sale['amount']))
    for x in sale.get('paymentBreakdown',[]):add(x['method']+': '+money(x['amount']))
    if not sale.get('paymentBreakdown'):add(str(sale.get('paymentMethod') or '')+' · '+str(sale.get('paymentMode') or ''))
    add('Troco: '+money(sale.get('change')));add('Obrigado pela preferência!')
    return {'title':sale['name'],'format':fmt,'logo':str(logo) if logo.is_file() else '', 'lines':lines}
def spool(root,data,job):
    if os.name!='nt':raise RuntimeError('Impressão direta exige servidor Windows')
    with tempfile.NamedTemporaryFile(dir=data,suffix='.json',delete=False,mode='w',encoding='utf-8') as f:
        json.dump(job,f,ensure_ascii=False);path=f.name
    try:
        ps=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
        p=subprocess.run([str(ps),'-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(root/'PrintReceipt.ps1'),'-Job',path],capture_output=True,timeout=60,creationflags=0x08000000)
        if p.returncode:raise RuntimeError('Falha do spooler ou driver')
    finally:Path(path).unlink(missing_ok=True)
