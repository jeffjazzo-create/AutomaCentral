"""Restricted spreadsheet import; financial history, secrets and side effects excluded."""
import csv,io,base64,json,unicodedata,zipfile
from datetime import date,datetime
from decimal import Decimal,InvalidOperation
from pathlib import Path
from openpyxl import Workbook,load_workbook
from os_tools import cash
import finance_tools as fin, stock_tools as stock

SAFE={'clients','machines','systems','accountants','resellers','contacts','equipmenthistory','tickets','tasks','events','visits','knowledge','fees','checklists','products','suppliers','equipment','quotes','employees','schedules','houses','versions','terminaltypes','remoteproviders','categories','tags','financialcategories','costcenters','bankaccounts','salesgoals','recurring','receivables','payables','contracts','certissued'}
BLOCK={'id','operator','paid','status','telemetry','lastSeen','signature','password','token','certificate','certificateId','customLicense','license','remoteId1','remoteId2','url','logoData','quantity','photoId','location','checkin','opened','closed','source','sourceKind','plan','planIndex','seriesId','recurringId','itemRows','posted','installment','installments','generateFinance'}
# status is accepted only with explicit allowed values on ordinary catalogs
STATUS_SAFE={'clients','products','suppliers','employees','equipment','systems','accountants','resellers','contacts','houses','versions','terminaltypes','remoteproviders','categories','financialcategories','costcenters','bankaccounts','salesgoals','recurring','visits','tickets','tasks','events','knowledge','checklists','equipmenthistory'}
def schemas():
    return json.loads(Path(__file__).with_name('import_schema.json').read_text(encoding='utf-8'))
def fields(kind):
    if kind not in SAFE:raise ValueError('Este cadastro exige operação específica; importação genérica indisponível')
    return {x['key']:x for x in schemas()[kind] if x['key'] not in BLOCK or (x['key']=='status' and kind in STATUS_SAFE)}
def template(kind):
    fs=fields(kind);w=Workbook();s=w.active;s.title='Importar';s.append(['id',*fs]);s.append(['']* (len(fs)+1));s.freeze_panes='B2'
    info=w.create_sheet('Campos');info.append(['Campo','Descrição','Tipo / opções'])
    for k,f in fs.items():info.append([k,f['label'],', '.join(f['options']) if isinstance(f.get('options'),list) else 'ID ou nome exato no cadastro '+str(f.get('options'))])
    info.append(['id','Vazio cria registro; ID existente altera somente campos preenchidos','Obtenha pelo modelo de exportação'])
    o=io.BytesIO();w.save(o);return o.getvalue()
def workbook(raw):
    if len(raw)>5_000_000:raise ValueError('Arquivo limitado a 5 MB')
    if raw[:2]==b'PK':
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if sum(x.file_size for x in z.infolist())>40_000_000:raise ValueError('Planilha descompactada muito grande')
        w=load_workbook(io.BytesIO(raw),read_only=True,data_only=False)
        try:
            s=w.active
            if s.max_row>1001 or s.max_column>100:raise ValueError('Limite de 1.000 registros e 100 colunas')
            result=[]
            for row in s.iter_rows():
                if any(x.data_type=='f' for x in row):raise ValueError('Remova fórmulas; importe somente valores')
                result.append([x.value for x in row])
            return result
        finally:w.close()
    try:t=raw.decode('utf-8-sig')
    except UnicodeDecodeError:t=raw.decode('cp1252')
    dialect=csv.Sniffer().sniff(t[:4096],delimiters=';,\t')
    return list(csv.reader(io.StringIO(t),dialect))
def normalize(s):return unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().lower().strip()
def validate_row(c,records,get,kind,old,row):
    r={**(old or {}),**row}
    if not str(r.get('name') or r.get('reason') or r.get('date') or '').strip():raise ValueError('Preencha nome/descrição')
    if kind in ('receivables','payables'):
        if old and (old.get('sourceKind') or old.get('recurringId') or old.get('seriesId') or old.get('status') in ('Pago','Parcial')):raise ValueError('Lançamento protegido')
        fin.validate(c,get,kind,r);r['paid']=0;r['status']='Pendente'
    if kind=='recurring':
        if r.get('kind') not in ('receivables','payables'):raise ValueError('Tipo de recorrência inválido')
        fin.validate(c,get,r['kind'],r)
    if kind=='machines':
        if not get(c,'clients',r.get('client')):raise ValueError('Cliente obrigatório')
    if kind=='equipmenthistory' and r.get('machine') and get(c,'machines',r['machine']).get('client')!=r.get('client'):raise ValueError('Terminal de outro cliente')
    if kind=='contracts':
        if not get(c,'clients',r.get('client')):raise ValueError('Cliente obrigatório')
        r['generateFinance']=False
    if kind=='certissued':
        if not r.get('issued') or not r.get('expiry') or date.fromisoformat(r['expiry'])<date.fromisoformat(r['issued']):raise ValueError('Emissão e validade obrigatórias')
        if old and old.get('posted'):raise ValueError('Certificado movimentado protegido')
    if kind=='products':
        r['quantity']=(old or {}).get('quantity',0)
        if old:r=stock.product_codes(c,records,r,old)
        else:
            for key in ('sku','barcode'):
                if r.get(key) and any(str(x.get(key,'')).casefold()==str(r[key]).casefold() for x in records(c,kind)):raise ValueError('Código duplicado: '+key)
        for f in ('price','cost','minimum'): 
            if r.get(f) is not None:cash(r[f])
    if kind=='tickets' and ((old or {}).get('os') or (old or {}).get('status')=='Finalizado em OS' or r.get('status')=='Finalizado em OS'):raise ValueError('Atendimento encaminhado: continue pela OS vinculada')
    if kind=='tickets' and not old:
        from access_local import now
        import uuid
        r.update(protocol='AT-'+uuid.uuid4().hex[:8].upper(),opened=now(),createdBy='importação')
    if kind=='tags':
        if any(x['id']!=r.get('id') and normalize(x.get('name'))==normalize(r['name']) for x in records(c,kind)):raise ValueError('Tag duplicada')
        if old and r['name']!=old['name']:raise ValueError('Renomeie tags na tela de cadastro')
    return r
def process(c,records,get,save,a,kind,raw=None,updates=None,commit=False):
    fs=fields(kind);errors=[];out=[];seen=set()
    if raw is not None:
        rows=workbook(raw)
        if not rows or len(rows)>1001:raise ValueError('Limite de 1.000 registros')
        aliases={normalize(x['label']):k for k,x in fs.items()}
        head=[('id' if normalize(x)=='id' else x if x in fs else aliases.get(normalize(x))) for x in rows[0]]
        if not any(head) or len(set(x for x in head if x))!=len([x for x in head if x]):raise ValueError('Cabeçalhos inválidos ou duplicados')
        if any(x is None and str(v or '').strip() for x,v in zip(head,rows[0])):raise ValueError('Coluna desconhecida: use o modelo Excel')
        updates=[{k:row[i] for i,k in enumerate(head) if k and i<len(row) and row[i] not in ('',None)} for row in rows[1:]]
    if not isinstance(updates,list) or len(updates)>1000:raise ValueError('Lista inválida')
    for i,source in enumerate(updates,2):
        if not source:continue
        try:
            if not isinstance(source,dict):raise ValueError('Linha inválida')
            rid=str(source.get('id') or '');old=get(c,kind,rid) if rid else None
            if rid and (not old or rid in seen):raise ValueError('ID inexistente ou repetido')
            seen.add(rid) if rid else None
            r={}
            for key,v in source.items():
                if key=='id':continue
                if key not in fs:raise ValueError('Campo protegido: '+key)
                f=fs[key];typ=f['type']
                if typ=='number':
                    d=Decimal(str(v).replace(',','.'))
                    if not d.is_finite() or abs(d)>1000000000:raise ValueError('Número inválido')
                    v=str(d)
                elif typ=='date':v=v.date().isoformat() if isinstance(v,datetime) else v.isoformat() if isinstance(v,date) else date.fromisoformat(str(v)).isoformat()
                elif typ=='select':
                    if str(v) not in (f['options'] if key!='method' else [x['name'] for x in records(c,'paymentmethods') if x.get('status')=='Ativo']):raise ValueError('Opção inválida para '+key)
                    v=str(v)
                elif typ=='ref':
                    target=f['options'];matches=[x for x in records(c,target) if x.get('id')==str(v) or normalize(x.get('name'))==normalize(v)]
                    if len(matches)!=1:raise ValueError('Referência ausente ou ambígua: '+key)
                    v=matches[0]['id']
                else:v=str(v)[:10000]
                r[key]=v
            r=validate_row(c,records,get,kind,old,r);r['operator']=a['login']
            out.append(r)
        except Exception as e:errors.append({'line':i,'error':str(e)})
    if commit and errors:raise ValueError('Nenhum registro gravado: corrija os erros da prévia')
    if kind=='products':
        codes=set();bars=set()
        for r in out:
            sk=str(r.get('sku') or '').casefold();ba=str(r.get('barcode') or '')
            if (sk and sk in codes) or (ba and ba in bars):errors.append({'line':0,'error':'Código interno ou código de barras duplicado no lote'})
            if sk:codes.add(sk)
            if ba:bars.add(ba)
        if commit and errors:raise ValueError('Código duplicado no lote')
    if commit:
        for r in out:
            if kind=='products':r=stock.product_codes(c,records,r,get(c,kind,r.get('id')) if r.get('id') else None)
            save(c,kind,r)
    return {'count':len(out),'errors':errors[:50],'preview':[{k:r.get(k) for k in ['id','name','date','status']} for r in out[:20]]}

def export_existing(c,records,kind):
    fs=fields(kind);w=Workbook();s=w.active;s.title='Importar';s.append(['id',*fs])
    for r in records(c,kind):
        s.append([str(r.get('id',''))]+[str(r.get(k) or '') for k in fs])
        for cell in s[s.max_row]:
            if cell.data_type=='f':cell.data_type='s'
    s.freeze_panes='B2';o=io.BytesIO();w.save(o);return o.getvalue()
