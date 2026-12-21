"""Reviewed purchase orders and incoming invoices, atomic stock and payable posting."""
import re,xml.etree.ElementTree as ET
from decimal import Decimal
from datetime import date
from os_tools import cash,dec
import finance_tools as fin, stock_tools as stock
from commercial_tools import today

def xml_invoice(raw):
    if not isinstance(raw,str) or len(raw)>1_500_000 or re.search(r'<!DOCTYPE|<!ENTITY',raw,re.I):raise ValueError('XML inválido ou grande demais')
    try:root=ET.fromstring(raw)
    except ET.ParseError:raise ValueError('XML NF-e inválido')
    for el in root.iter():el.tag=el.tag.split('}')[-1]
    inf=root.find('.//infNFe')
    if inf is None:raise ValueError('Não é XML de NF-e')
    key=inf.get('Id','').removeprefix('NFe')
    if not re.fullmatch(r'\d{44}',key):raise ValueError('Chave NF-e inválida')
    proto=root.find('.//infProt')
    if proto is None or proto.findtext('chNFe')!=key or proto.findtext('cStat') not in ('100','150'):raise ValueError('Importe XML processado com protocolo de autorização (sem validação online)')
    def t(path):return inf.findtext(path,'')
    items=[]
    for d in inf.findall('det'):
        p=d.find('prod')
        if p is None:raise ValueError('Item NF-e inválido')
        lots=[{'lot':x.findtext('nLote',''),'quantity':x.findtext('qLote',''),'expiry':x.findtext('dVal','')} for x in p.findall('rastro')]
        items.append({'supplierCode':p.findtext('cProd',''),'description':p.findtext('xProd',''),'barcode':p.findtext('cEAN',''),'quantity':p.findtext('qCom',''),'unit':p.findtext('vUnCom',''),'unitName':p.findtext('uCom',''),'xmlLots':lots})
    if not items or len(items)>200:raise ValueError('NF-e sem itens ou acima de 200 itens')
    return {'key':key,'number':t('ide/nNF'),'series':t('ide/serie'),'issued':(t('ide/dhEmi') or t('ide/dEmi'))[:10],'supplierName':t('emit/xNome'),'supplierDoc':t('emit/CNPJ') or t('emit/CPF'),'recipientDoc':t('dest/CNPJ') or t('dest/CPF'),'total':str(cash(t('total/ICMSTot/vNF'))),'items':items,'dues':[{'number':x.findtext('nDup',''),'date':x.findtext('dVenc',''),'amount':x.findtext('vDup','')} for x in inf.findall('cobr/dup')]}

def save_draft(c,records,get,save,a,d):
    old=get(c,'purchases',d.get('id')) if d.get('id') else None
    if d.get('id') and not old:raise ValueError('Compra inexistente')
    if old and old.get('status') in ('Recebida','Cancelada'):raise ValueError('Compra encerrada')
    typ=d.get('type')
    if typ not in ('Pedido','Nota de entrada'):raise ValueError('Tipo de compra inválido')
    supplier=get(c,'suppliers',d.get('supplier'))
    if not supplier:raise ValueError('Selecione fornecedor')
    raw=d.get('xml') or ''
    source=get(c,'purchase_xml',old['id']) if old else None
    if not raw and source:raw=source['xml']
    x=xml_invoice(raw) if raw else None
    if x and typ!='Nota de entrada':raise ValueError('XML exige nota de entrada')
    key=x['key'] if x else re.sub(r'\D','',str(d.get('key') or ''))
    if key and not re.fullmatch(r'\d{44}',key):raise ValueError('Chave de acesso deve ter 44 dígitos')
    number=str(x['number'] if x else d.get('number') or '').strip()[:50];series=str(x['series'] if x else d.get('series') or '').strip()[:20]
    if x:
        if re.sub(r'\D','',str(supplier.get('cnpj','')))!=x['supplierDoc']:raise ValueError('Documento do fornecedor não corresponde ao XML')
        company=get(c,'company','company') or {};doc=re.sub(r'\D','',str(company.get('cnpj','')))
        if doc and x['recipientDoc']!=doc:raise ValueError('Destinatário do XML não corresponde à empresa')
    issued=x['issued'] if x else d.get('issued') or today();date.fromisoformat(issued)
    if issued>today():raise ValueError('Data de emissão futura')
    if typ=='Nota de entrada' and not number:raise ValueError('Informe número da nota')
    for r in records(c,'purchases'):
        if r['id']==(old or {}).get('id') or r.get('status')=='Cancelada' or typ!='Nota de entrada' or r.get('type')!=typ:continue
        if (key and r.get('key')==key) or (r.get('supplier')==supplier['id'] and r.get('number')==number and r.get('series','')==series):raise ValueError('Nota já cadastrada')
    lines=d.get('items')
    if not isinstance(lines,list) or not 1<=len(lines)<=200:raise ValueError('Informe de 1 a 200 itens')
    if x and len(lines)!=len(x['items']):raise ValueError('Todos os itens do XML devem ser mapeados')
    out=[];subtotal=Decimal(0)
    for i,l in enumerate(lines):
        p=get(c,'products',l.get('product'))
        if not p or p.get('type')=='Serviço':raise ValueError('Selecione produto de estoque em cada linha')
        q=stock.qty(l.get('quantity'));u=dec(l.get('unit'),'Custo unitário')
        if x and (q!=stock.qty(x['items'][i]['quantity']) or u!=dec(x['items'][i]['unit'])):raise ValueError('Quantidade e custo do XML devem ser preservados')
        lot=str(l.get('lot') or '').strip()[:100];serials=l.get('serials') or []
        if not isinstance(serials,list) or len(serials)>500 or any(not isinstance(v,str) or not v.strip() or len(v)>150 for v in serials):raise ValueError('Séries inválidas')
        serials=[v.strip() for v in serials]
        if serials and (len(serials)!=q or len(set(v.casefold() for v in serials))!=len(serials)):raise ValueError('Quantidade de séries deve corresponder à quantidade de unidades')
        expiry=l.get('expiry') or ''
        if expiry:date.fromisoformat(expiry)
        xml_lots=x['items'][i]['xmlLots'] if x else []
        if xml_lots:
            if sum(stock.qty(z['quantity']) for z in xml_lots)!=q:raise ValueError('Quantidade dos lotes do XML difere da quantidade do item')
            for z in xml_lots:
                if not z['lot']:raise ValueError('Lote do XML sem identificação')
                if z['expiry']:date.fromisoformat(z['expiry'])
            if serials and any(stock.qty(z['quantity'])!=stock.qty(z['quantity']).to_integral_value() for z in xml_lots):raise ValueError('Lote com série exige unidade inteira')
        subtotal+=cash(q*u);out.append({'xmlLots':xml_lots,'product':p['id'],'name':p['name'],'quantity':str(q),'unit':str(u),'lot':lot,'serials':serials,'expiry':expiry,'supplierCode':x['items'][i]['supplierCode'] if x else ''})
    total=cash(x['total'] if x else d.get('total') if d.get('total') not in ('',None) else subtotal)
    if total<=0:raise ValueError('Valor da compra deve ser positivo')
    dues=d.get('dues') or []
    if not isinstance(dues,list) or len(dues)>120:raise ValueError('Parcelas inválidas')
    dueout=[]
    for item in dues:
        dt=str(item.get('date',''));date.fromisoformat(dt);amt=cash(item.get('amount'))
        if amt<=0:raise ValueError('Parcela deve ser positiva')
        dueout.append({'date':dt,'amount':str(amt)})
    if dueout and sum(Decimal(x['amount']) for x in dueout)!=total:raise ValueError('Total das parcelas deve ser igual ao total da nota')
    row=save(c,'purchases',{'id':old['id'] if old else None,'name':('Pedido de compra' if typ=='Pedido' else 'NF '+number)+' · '+supplier['name'],'type':typ,'number':number,'series':series,'key':key,'supplier':supplier['id'],'issued':issued,'date':today(),'total':str(total),'subtotal':str(subtotal),'items':out,'dues':dueout,'status':'Pedido' if typ=='Pedido' else 'A conferir','hasXml':bool(raw),'notes':str(d.get('notes',''))[:2000],'operator':a['login']})
    if raw:save(c,'purchase_xml',{'id':row['id'],'xml':raw})
    return row

def receive(c,records,get,save,move,a,d):
    r=get(c,'purchases',d.get('id'))
    if not r or r['status']!='A conferir' or r['type']!='Nota de entrada':raise ValueError('Somente nota em conferência pode ser recebida')
    if d.get('expected')!=r['updated']:raise ValueError('Nota alterada; confira novamente')
    if not r['dues']:raise ValueError('Informe vencimentos antes de receber a nota')
    import warehouse_tools as wh
    warehouse=wh.valid(c,get,d.get('warehouse'))
    for l in r['items']:
        p=get(c,'products',l['product'])
        if not p or p.get('type')=='Serviço':raise ValueError('Produto indisponível')
        q=Decimal(l['quantity']);serials=l['serials']
        if p.get('serialControl')=='Sim' and len(serials)!=q:raise ValueError('Informe todas as séries: '+p['name'])
        groups=l.get('xmlLots') or [{'lot':l['lot'] or 'NF-'+r['number']+'-'+r['id'][:8],'quantity':str(q),'expiry':l.get('expiry','')}]
        idx=0
        for g in groups:
            if serials:
                for sn in serials[idx:idx+int(Decimal(g['quantity']))]:
                    lot=stock.add_lot(c,records,get,save,move,a,{**l,**g,'serial':sn,'quantity':1,'supplier':r['supplier'],'warehouse':warehouse})
                    lot['purchase']=r['id'];save(c,'stocklots',lot)
                idx+=int(Decimal(g['quantity']))
            else:
                lot=stock.add_lot(c,records,get,save,move,a,{**l,**g,'supplier':r['supplier'],'warehouse':warehouse})
                lot['purchase']=r['id'];save(c,'stocklots',lot)
        # Weighted average acquisition cost based on merchandise price, not a fiscal tax calculation.
        current=get(c,'products',p['id']);prior=max(Decimal(str(p.get('quantity') or 0)),Decimal(0));newcost=(prior*cash(p.get('cost'))+q*Decimal(l['unit']))/(prior+q)
        current['cost']=str(cash(newcost));save(c,'products',current)
    cat=next((x['id'] for x in records(c,'financialcategories') if x['name']=='Aquisição de estoque'),None)
    if not cat:cat=save(c,'financialcategories',{'name':'Aquisição de estoque','nature':'Investimento / estoque','status':'Ativo'})['id']
    bills=[]
    for i,x in enumerate(r['dues']):
        bill=save(c,'payables',{'name':r['name']+f' ({i+1}/{len(r["dues"])})','supplier':r['supplier'],'group':'Compra','amount':x['amount'],'date':x['date'],'competence':r['issued'],'paid':0,'status':'Pendente','sourceKind':'purchase','source':r['id'],'category':cat,'installment':i+1,'installments':len(r['dues'])})
        bills.append(bill['id'])
    r.update(warehouse=warehouse,status='Recebida',received=today(),payables=bills,receivedBy=a['login']);return save(c,'purchases',r)

def suggestions(c,records):
    return [{'product':p['id'],'name':p['name'],'sku':p.get('sku'),'quantity':str(max(Decimal(1),Decimal(str(p.get('minimum') or 0))*2-Decimal(str(p.get('quantity') or 0)))),'available':p.get('quantity',0),'minimum':p.get('minimum',0)} for p in records(c,'products') if p.get('type')!='Serviço' and Decimal(str(p.get('minimum') or 0))>0 and Decimal(str(p.get('quantity') or 0))<=Decimal(str(p.get('minimum') or 0))]
