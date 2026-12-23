"""Regras de OS e validação estrutural de payload Pix importado do PSP."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from io import BytesIO
import re

def dec(v, label='Valor', limit='10000000'):
    try:
        x=Decimal(str(v or 0))
        if not x.is_finite() or x<0 or x>Decimal(limit):raise ValueError()
        return x
    except (InvalidOperation,ValueError,TypeError):raise ValueError(label+' inválido')

def cash(v):
    return dec(v).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP)

def tlv(payload):
    out={};i=0
    while i<len(payload):
        tag=payload[i:i+2];length=payload[i+2:i+4]
        if len(tag)!=2 or not tag.isdigit() or len(length)!=2 or not length.isdigit():raise ValueError('Pix Copia e Cola inválido')
        n=int(length);value=payload[i+4:i+4+n]
        if len(value)!=n or tag in out:raise ValueError('Pix Copia e Cola inválido')
        out[tag]=value;i+=4+n
    return out

def crc16(s):
    crc=0xffff
    for b in s:
        crc^=b<<8
        for _ in range(8):crc=((crc<<1)^0x1021)&0xffff if crc&0x8000 else (crc<<1)&0xffff
    return f'{crc:04X}'

def validate_pix(payload):
    p=str(payload or '').strip()
    if not p:return ''
    if len(p)>1024 or not p.isascii():raise ValueError('Pix Copia e Cola inválido')
    tags=tlv(p)
    if tags.get('00')!='01' or tags.get('01')!='12' or tags.get('53')!='986' or tags.get('58')!='BR' or not re.search(r'6304[0-9A-Fa-f]{4}$',p) or crc16(p[:-4].encode())!=p[-4:].upper():raise ValueError('Informe um Pix dinâmico válido, criado no banco')
    found=False
    for i in range(26,52):
        if str(i) in tags:
            v=tlv(tags[str(i)])
            if v.get('00','').lower()=='br.gov.bcb.pix' and v.get('25') and re.fullmatch(r'[A-Za-z0-9.-]+(?::[0-9]+)?/[^\s]+',v['25']):found=True
    if not found:raise ValueError('Pix dinâmico exige a URL de cobrança do PSP')
    return p

def qr_svg(payload):
    from reportlab.graphics.barcode.qr import QrCodeWidget
    from reportlab.graphics.shapes import Drawing
    from reportlab.graphics import renderSVG
    q=QrCodeWidget(validate_pix(payload));x1,y1,x2,y2=q.getBounds();w=x2-x1;h=y2-y1
    drawing=Drawing(w,h);drawing.add(q)
    return renderSVG.drawToString(drawing).encode()

def normalize(row,old,config,lookup):
    row={**(old or {}),**row}
    if not isinstance(row.get('equipmentRows'),list) and not isinstance(row.get('itemRows'),list):return row
    equipment=row.get('equipmentRows') or [];items=row.get('itemRows') or [];charges=row.get('extraRows') or []
    if not all(isinstance(x,list) and len(x)<=100 for x in [equipment,items,charges]):raise ValueError('Limite de 100 itens por seção')
    if not row.get('client') or not lookup('clients',row['client']):raise ValueError('Selecione um cliente válido')
    cleaned=[]
    for x in equipment:
        title=str(x.get('name','')).strip()[:200]
        machine=x.get('machine','')
        if machine:
            m=lookup('machines',machine)
            if not m or m.get('client')!=row['client']:raise ValueError('Equipamento não pertence ao cliente')
            title=title or m.get('name','')
        if not title:raise ValueError('Descreva o equipamento')
        cleaned.append({'name':title,'machine':machine,'serial':str(x.get('serial',''))[:100],'defect':str(x.get('defect',''))[:1000]})
    row['equipmentRows']=cleaned;row['equipment']=', '.join(x['name'] for x in cleaned)
    total=Decimal(0);out=[]
    for x in items:
        product=x.get('product','');desc=str(x.get('name','')).strip()[:200];kind=x.get('type','Peça')
        if kind not in ['Peça','Serviço']:raise ValueError('Tipo de item inválido')
        if product:
            p=lookup('products',product)
            if not p:raise ValueError('Produto/serviço não encontrado')
            desc=desc or p.get('name','');kind='Serviço' if p.get('type')=='Serviço' else 'Peça'
        if not desc:raise ValueError('Descreva o item')
        qty=dec(x.get('qty'),'Quantidade','100000')
        if qty<=0:raise ValueError('Quantidade deve ser maior que zero')
        unit=cash(x.get('unit'));sub=(qty*unit).quantize(Decimal('.01'),rounding=ROUND_HALF_UP);total+=sub
        serial=str(x.get('serial','')).strip()[:150];lot=x.get('lot','')
        if lot:
            track=lookup('stocklots',lot)
            if not track or track.get('product')!=product:raise ValueError('Lote/série não pertence ao produto')
            tracked=str(track.get('serial',''))
            if tracked:
                if serial and serial.casefold()!=tracked.casefold():raise ValueError('Número de série diverge do lote selecionado')
                if qty!=1:raise ValueError('Informe uma unidade por série')
                serial=tracked
        out.append({'product':product,'name':desc,'type':kind,'qty':str(qty),'unit':str(unit),'subtotal':str(sub),'lot':lot,'serial':serial})
    row['itemRows']=out
    for field,typ in [('labor','Mão de obra'),('travel','Deslocamento')]:
        if config.get(field+'Mode','Livre')=='Tabela':
            fee=row.get(field+'Fee','')
            if fee:
                t=lookup('fees',fee)
                if not t or t.get('type')!=typ:raise ValueError('Tarifa inválida')
                # preserve the contracted fee snapshot if the registered selection is unchanged
                v=cash(old.get(field,0)) if old and old.get(field+'Fee')==fee else cash(t.get('amount'))
            else:v=Decimal(0)
        else:v=cash(row.get(field))
        row[field]=str(v);total+=v
    out=[]
    for x in charges:
        desc=str(x.get('name','')).strip()[:200]
        if not desc:raise ValueError('Identifique o valor adicional')
        v=cash(x.get('amount'));total+=v;out.append({'name':desc,'amount':str(v)})
    row['extraRows']=out
    if total>Decimal('10000000'):raise ValueError('Total excede limite')
    row['amount']=str(total)
    if row.get('attendance') not in ['Interno','Externo']:raise ValueError('Informe atendimento interno ou externo')
    payload=validate_pix(row.get('pixPayload'))
    if payload:
        if old and old.get('pixPayload')==payload and cash(old.get('amount'))!=total:raise ValueError('Total alterado: remova o Pix anterior e obtenha uma nova cobrança no banco')
        if cash(row.get('pixAmount'))!=total:raise ValueError('O valor confirmado da cobrança Pix deve coincidir com o total da OS')
    row['pixPayload']=payload
    return row

def field(tag,value):
    value=str(value)
    if not value.isascii() or len(value)>99:raise ValueError('Campo Pix inválido')
    return tag+f'{len(value):02d}'+value

def static_pix(config,amount,reference):
    import unicodedata
    key=str(config.get('pixKey') or '').strip()
    if re.fullmatch(r'\d{3}\.\d{3}\.\d{3}-\d{2}|\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}',key):
        key=re.sub(r'\D','',key)
    elif re.fullmatch(r'\+[\d ()-]+',key):
        key='+'+re.sub(r'\D','',key)
    if not key or not re.fullmatch(r'(?:\+?\d{10,15}|[A-Za-z0-9.!#$%&\x27*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12})',key) or len(key)>77:raise ValueError('Configure uma chave Pix válida na empresa')
    def clean(s,n):
        s=unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().upper()
        return re.sub(r'[^A-Z0-9 .-]','',s)[:n].strip()
    receiver=clean(config.get('pixName') or config.get('name',''),25);city=clean(config.get('pixCity') or config.get('city') or '',15)
    if not receiver or not city:raise ValueError('Configure nome do recebedor e cidade Pix')
    amt=cash(amount)
    if amt<=0:raise ValueError('Valor Pix deve ser positivo')
    # Unique deterministic reference across each OS / monthly installment, up to 25 alphanumeric chars.
    import hashlib
    txid='AC'+hashlib.sha256(str(reference).encode()).hexdigest()[:23].upper()
    p=field('00','01')+field('01','11')+field('26',field('00','br.gov.bcb.pix')+field('01',key))+field('52','0000')+field('53','986')+field('54',str(amt))+field('58','BR')+field('59',receiver)+field('60',city)+field('62',field('05',txid))+'6304'
    return p+crc16(p.encode())

def qr_render(payload):
    from reportlab.graphics.barcode.qr import QrCodeWidget
    from reportlab.graphics.shapes import Drawing
    from reportlab.graphics import renderSVG
    q=QrCodeWidget(payload);x1,y1,x2,y2=q.getBounds();drawing=Drawing(x2-x1,y2-y1);drawing.add(q)
    return renderSVG.drawToString(drawing).encode()
