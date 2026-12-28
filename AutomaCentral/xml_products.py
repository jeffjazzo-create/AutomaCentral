"""Extract product fields as recorded in NF-e/NFC-e XML. No tax inference or stock changes."""
import base64, io, re
from decimal import Decimal, InvalidOperation
from xml.etree import ElementTree as ET
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

HEADERS=['Código','Nome','Unidade','Preço de venda','% ICMS','CST ICMS','cBenef','CST IBS/CBS','cClassTrib IBS/CBS','NCM','CEST','CST PIS','CST COFINS','% PIS','% COFINS']
NUMERIC={3,4,13,14}
def text(node,path):
    x=node.find(path) if node is not None else None
    return (x.text or '').strip() if x is not None else ''
def number(v):
    if not v:return None
    try:
        n=Decimal(v)
        if not n.is_finite() or n<0 or n>Decimal('1000000000000'):raise ValueError()
        return n
    except (InvalidOperation,ValueError):raise ValueError('Valor numérico inválido no XML')
def extract(files):
    if not isinstance(files,list) or not 1<=len(files)<=200:raise ValueError('Selecione de 1 a 200 XMLs')
    unique={};total=0;size=0;notes=[];sources=defaultdict(set);codes=defaultdict(set)
    for f in files:
        if not isinstance(f,dict):raise ValueError('Arquivo inválido')
        filename=str(f.get('name') or 'XML')[:200]
        try:
            raw=base64.b64decode(f.get('data',''),validate=True)
            size+=len(raw)
            if len(raw)>5_000_000 or size>20_000_000:raise ValueError('Limite de 5 MB por XML e 20 MB no conjunto')
            if re.search(br'<!\s*(?:DOCTYPE|ENTITY)',raw.replace(b'\x00',b''),re.I):raise ValueError('DTD e entidades não são permitidos')
            root=ET.fromstring(raw)
            for e in root.iter():e.tag=e.tag.rsplit('}',1)[-1]
            docs=[root] if root.tag=='infNFe' else root.findall('.//infNFe')
            if not docs:raise ValueError('XML não contém NF-e ou NFC-e')
            for info in docs:
                issuer=text(info,'emit/CNPJ') or text(info,'emit/CPF') or filename
                dets=info.findall('det')
                if not dets:raise ValueError('Nota sem itens')
                for det in dets:
                    prod=det.find('prod');tax=det.find('imposto')
                    code=text(prod,'cProd')
                    if not code:raise ValueError('Item sem código')
                    icms=tax.find('ICMS/*') if tax is not None else None
                    pis=tax.find('PIS/*') if tax is not None else None
                    cof=tax.find('COFINS/*') if tax is not None else None
                    ibs=tax.find('IBSCBS') if tax is not None else None
                    row=(code,text(prod,'xProd'),text(prod,'uCom'),number(text(prod,'vUnCom')),number(text(icms,'pICMS')),text(icms,'CST') or text(icms,'CSOSN'),text(prod,'cBenef'),text(ibs,'CST'),text(ibs,'cClassTrib'),text(prod,'NCM'),text(prod,'CEST'),text(pis,'CST'),text(cof,'CST'),number(text(pis,'pPIS')),number(text(cof,'pCOFINS')))
                    key=(issuer,row)
                    unique.setdefault(key,row);sources[key].add(filename);codes[(issuer,code)].add(row)
                    total+=1
                    if total>50000:raise ValueError('Limite de 50.000 itens por operação')
        except (ET.ParseError,ValueError,TypeError) as exc:
            raise ValueError(filename+': '+str(exc)) from None
    result=sorted(unique,key=lambda x:(x[0],x[1][0].casefold(),x[1][1].casefold(),str(x[1])))
    conflicts=sum(len(v)>1 for v in codes.values())
    return {'rows':[unique[k] for k in result],'sources':[(k[0],k[1][0],sorted(sources[k]),len(codes[(k[0],k[1][0])])>1) for k in result],'total':total,'files':len(files),'conflicts':conflicts}
def preview(result):
    return {'headers':HEADERS,'rows':[[float(v) if isinstance(v,Decimal) else v for v in row] for row in result['rows'][:100]],'unique':len(result['rows']),'total':result['total'],'files':result['files'],'conflicts':result['conflicts']}
def export(result):
    w=Workbook();s=w.active;s.title='Produtos';s.append(HEADERS)
    def safe(s,row):
        s.append(list(row))
        for c in s[s.max_row]:
            if isinstance(c.value,str):c.data_type='s'
    for row in result['rows']:
        safe(s,row)
        for i in NUMERIC:
            s.cell(s.max_row,i+1).number_format='0.00########'
    source=w.create_sheet('Origens');source.append(['Linha em Produtos','Emitente','Código','Arquivos XML','Divergência no mesmo código'])
    for i,(issuer,code,files,conflict) in enumerate(result['sources'],2):safe(source,[i,issuer,code,', '.join(files)[:32000],'Sim' if conflict else 'Não'])
    for sh,widths in [(s,[17,45,12,18,13,13,17,15,22,15,15,12,13,12,13]),(source,[20,23,16,65,32])]:
        sh.freeze_panes='A2';sh.auto_filter.ref=sh.dimensions
        for c in sh[1]:c.font=Font(color='FFFFFF',bold=True);c.fill=PatternFill('solid',fgColor='24476A');c.alignment=Alignment(wrap_text=True,vertical='center')
        sh.row_dimensions[1].height=30
        for i,width in enumerate(widths,1):sh.column_dimensions[get_column_letter(i)].width=width
    out=io.BytesIO();w.save(out);return out.getvalue()
