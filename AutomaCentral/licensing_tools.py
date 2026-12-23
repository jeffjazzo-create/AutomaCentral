"""Read-only consolidated monitor plus transactional renewals on existing records."""
from datetime import date,timedelta
import calendar,re,unicodedata
from finance_tools import monthadd, cents, balance
from os_tools import cash

def norm(x):return ''.join(c for c in unicodedata.normalize('NFD',str(x or '').lower()) if not unicodedata.combining(c))
def valid_date(x):
 try:return date.fromisoformat(str(x)).isoformat()
 except (ValueError,TypeError):return ''
def plan_rows(c,records,plan):return [r for r in records(c,'receivables') if r.get('plan')==plan['id'] and r.get('client')==plan.get('client')]
def eligible(r):
 return r.get('status') in ('Pendente','Atrasado','Aberto') and not cents(r.get('paid')) and not any(r.get(f) for f in ('sourceKind','source','recurringId','pixPayload','pixTxid','pixIdentified','pixId','pixCode','pixTransactionId','paymentId','transactionId','bankTransaction','bankTransactionId','boletoId','boletoBarcode','barcode','digitableLine','boletoLine')) and not any(r.get(f) for f in ('bankReconciled','reconciled','boletoNumber')) and r.get('boletoStatus') not in ('Emitido','Baixado')
def rule_for(rules,h,v,label):
 return next((r for r in rules if r['house']==h and v and r.get('system')==v),None) or next((r for r in rules if r['house']==h and not r.get('system')),None) or {'house':h,'system':'','mode':'Data' if any(x in norm(label) for x in ('mobility','nova era','novaera')) else 'Boleto','term':'Manual','months':6,'base':'Vencimento anterior','endMonth':False,'syncBoleto':False}
def contract_links(p):
 # Read old records without changing their IDs or financial history.
 if isinstance(p.get('links'),list):return p['links']
 return [prefix+str(p[key]) for prefix,key in (('s:','system'),('m:','machine')) if p.get(key)]
def document_key(client):
 return re.sub(r'[^A-Z0-9]','',str((client or {}).get('cnpj') or '').upper())
def installation_mapping(r,k,machines,versions):
 if k=='cnpjlicenses':return r.get('house',''),r.get('system','')
 m=machines.get(r.get('machine')) if k=='systems' else r
 if m and m.get('client')!=r.get('client'):m=None
 v=r.get('version' if k=='systems' else 'versionId') or ''
 h=r.get('house') or versions.get(v,{}).get('house') or (m or {}).get('house') or ''
 if k=='systems' and not v and m and m.get('versionId') and (not m.get('house') or m.get('house')==h) and versions.get(m['versionId'],{}).get('house')==h:v=m['versionId']
 return h,v
def cnpj_scope(r,k,clients,machines,versions):
 h,v=installation_mapping(r,k,machines,versions)
 if not v or versions.get(v,{}).get('licenseScope')!='CNPJ' or versions.get(v,{}).get('house')!=h:return ''
 doc=document_key(clients.get(r.get('client')))
 return 'c:'+h+':'+v+':'+(doc if len(doc)==14 else 'cliente-'+str(r.get('client')))
def canonical_license_id(client,version):
 doc=document_key(client)
 if len(doc)!=14:raise ValueError('Cadastre o CNPJ completo do cliente')
 if not version or version.get('licenseScope')!='CNPJ' or not version.get('house'):raise ValueError('Sistema não configurado para licença por CNPJ')
 return 'c:'+version['house']+':'+version['id']+':'+doc
def save_cnpj_license(c,get,save,client,version,key,expiry,expected):
 cl=get(c,'clients',client);ver=get(c,'versions',version)
 if not cl:raise ValueError('Cliente inválido')
 lid=canonical_license_id(cl,ver)
 old=get(c,'cnpjlicenses',lid)
 if (old or {}).get('updated')!=expected:raise ValueError('Licença alterada; atualize a tela')
 key=str(key or '').strip();expiry=valid_date(expiry)
 if not key or len(key)>10000 or not expiry:raise ValueError('Informe chave e vencimento válidos')
 return save(c,'cnpjlicenses',{'id':lid,'client':(old or {}).get('client') or client,'cnpj':document_key(cl),'house':ver['house'],'system':version,'name':ver.get('name','Licença CNPJ'),'license':key,'expiry':expiry})
def validate_links(c,records,get,p,raw,old=None):
 import json
 if isinstance(raw,str):
  try:raw=json.loads(raw)
  except (ValueError,TypeError):raise ValueError('Vínculos de sistemas inválidos')
 if not isinstance(raw,list) or len(raw)>500 or any(not isinstance(x,str) or len(x)<3 or x[:2] not in ('s:','m:','l:') for x in raw):raise ValueError('Vínculos de sistemas inválidos')
 if len(set(raw))!=len(raw):raise ValueError('Sistema ou terminal selecionado em duplicidade')
 cid=p.get('client')
 for link in raw:
  if link.startswith('l:'):
   lic=get(c,'cnpjlicenses',link[2:]);cl=get(c,'clients',cid)
   if not lic or canonical_license_id(cl,get(c,'versions',lic.get('system')))!=lic['id']:raise ValueError('Licença deve pertencer ao CNPJ do cliente')
  else:
   kind='systems' if link.startswith('s:') else 'machines'
   if (get(c,kind,link[2:]) or {}).get('client')!=cid:raise ValueError('Sistema ou terminal deve pertencer ao cliente')
 seen=set()
 for link in raw:
  scopes=link_scopes(c,records,p,[link])
  if seen&scopes and not (old and set(raw)==set(contract_links(old))):raise ValueError('Os vínculos representam a mesma licença; selecione apenas um vínculo por instalação ou CNPJ')
  seen.update(scopes)
 return raw
def link_scopes(c,records,p,links=None):
 scopes=set(links if links is not None else contract_links(p))
 for link in list(scopes):
  if link.startswith('m:'):
   m=next((m for m in records(c,'machines') if m['id']==link[2:] and m.get('client')==p.get('client')),None)
   if m:
    candidates=[x for x in records(c,'systems') if x.get('client')==p.get('client') and x.get('machine')==m['id'] and (not m.get('house') or not x.get('house') or m['house']==x['house']) and (not m.get('versionId') or not x.get('version') or m['versionId']==x['version'])]
    scopes.update('s:'+x['id'] for x in candidates)
 clients={r['id']:r for r in records(c,'clients')};machines={r['id']:r for r in records(c,'machines')};versions={r['id']:r for r in records(c,'versions')};systems={r['id']:r for r in records(c,'systems')}
 for link in list(scopes):
  if link.startswith('l:'):
   lic=next((r for r in records(c,'cnpjlicenses') if r['id']==link[2:]),None)
   if lic and document_key(clients.get(p.get('client')))==lic.get('cnpj') and versions.get(lic.get('system'),{}).get('licenseScope')=='CNPJ':scopes.add(lic['id'])
   continue
  kind='systems' if link.startswith('s:') else 'machines'
  rec=(systems if kind=='systems' else machines).get(link[2:])
  if rec and rec.get('client')==p.get('client'):
   scope=cnpj_scope(rec,kind,clients,machines,versions)
   if scope:scopes.add(scope)
 return scopes
def monitor(c,records,finance=True):
 clients={r['id']:r for r in records(c,'clients')};houses={r['id']:r for r in records(c,'houses')};versions={r['id']:r for r in records(c,'versions')};machines=records(c,'machines');systems=records(c,'systems');rules=records(c,'licensingrules');mmap={m['id']:m for m in machines}
 plans=[(k,p) for k in ('contracts','monthly') for p in records(c,k) if p.get('status')=='Ativo' and p.get('method')=='Boleto'] if finance else []
 rr=records(c,'receivables') if finance else []; result=[]
 plan_scopes={(k,p['id']):link_scopes(c,records,p) for k,p in plans}
 def mapping(r,k):return installation_mapping(r,k,mmap,versions)
 units={}
 canonical={r['id']:r for r in records(c,'cnpjlicenses') if versions.get(r.get('system'),{}).get('licenseScope')=='CNPJ' and versions.get(r.get('system'),{}).get('house')==r.get('house')}
 def add(k,r,m,mirror=None,conflict=False):
  cid=r.get('client')
  if cid not in clients:return
  scope=cnpj_scope(r,k,clients,mmap,versions)
  key=scope or k+':'+r['id']
  units.setdefault(key,[]).append((k,r,m,mirror,conflict))
 def emit(key,members):
  import hashlib,json
  shared_cnpj=key.startswith('c:')
  # Keep every physical record for renewal; prefer an explicit system with a date.
  members=sorted(members,key=lambda x:(not bool(valid_date(x[1].get('expiry')) or valid_date((x[3] or {}).get('expiry'))),x[0]!='systems',x[1]['id']))
  k,r,m,mirror,conflict=members[0];cid=r['client'];cl=clients[cid];h,v=mapping(r,k);label=houses.get(h,{}).get('name') or 'Não informado';rule=rule_for(rules,h,v,label)
  refs={}
  for rk,rec,rm,mir,cf in members:
   refs[(rk,rec['id'])]=rec
   if mir:refs[('machines',mir['id'])]=mir
  central=canonical.get(key) if shared_cnpj else None
  if central:
   k='cnpjlicenses';r=central;mirror=None
  dates=sorted({valid_date(rec.get('expiry')) for rec in refs.values() if valid_date(rec.get('expiry'))})
  keys={str(rec.get('license')) for rec in refs.values() if rec.get('license')}
  own=valid_date(central.get('expiry')) if central else (dates[0] if dates else '') if shared_cnpj else valid_date(r.get('expiry')) or valid_date((mirror or {}).get('expiry'))
  if shared_cnpj:
   matches=[(pk,p) for pk,p in plans if key in plan_scopes[(pk,p['id'])]]
  else:
   matches=[(pk,p) for pk,p in plans if p.get('client')==cid and ((('s:' if k=='systems' else 'm:')+r['id'] in contract_links(p)) or (mirror and 'm:'+mirror['id'] in contract_links(p)))]
  pk,p=matches[0] if len(matches)==1 else ('',{})
  titles=[t for t in rr if t.get('plan')==p.get('id') and t.get('client')==p.get('client') and t.get('status')!='Cancelado' and valid_date(t.get('date'))] if p else []
  last=max(titles,key=lambda t:t['date']) if titles else {}
  shared=len({x for x in link_scopes(c,records,p) if x.startswith('c:')})>1 or len(contract_links(p))>1
  exp=own if central else (own or last.get('date')) if shared and rule['mode']=='Boleto' else last.get('date') if rule['mode']=='Boleto' and last else own
  if not exp:return
  reference_ids=[{'kind':rk,'id':rid,'updated':rec.get('updated')} for (rk,rid),rec in sorted(refs.items()) if rk!='cnpjlicenses']
  if central:reference_ids.append({'kind':'cnpjlicenses','id':central['id'],'updated':central.get('updated')})
  token=hashlib.sha256(json.dumps(reference_ids,sort_keys=True).encode()).hexdigest()
  terminals={rm['id'] for _,_,rm,_,_ in members if rm}
  result.append(dict(id=key,kind=k,record=r['id'],client=cid,financeClient=p.get('client') or cid,house=h,houseName=label,system=v,systemName=versions.get(v,{}).get('name',''),terminal=('CNPJ · '+str(len(terminals))+' terminal(is)') if shared_cnpj else (m or {}).get('terminal') or (m or {}).get('name') or '—',expiry=exp,licenseExpiry=own,mode=rule['mode'],type='Licença',rule=rule,mirror=(mirror or {}).get('id',''),plan=p.get('id',''),planKind=pk,bill=last.get('id',''),lastBoleto=last.get('date',''),monthly='' if shared else p.get('billingAmount',p.get('amount','')),sharedContract=shared,linkWarning=rule['mode']=='Boleto' and (not last or len(matches)>1),linkConflict=len(matches)>1,recordConflict=not central and any(x[4] for x in members),terminalType=(m or {}).get('type',''),licenseScope='CNPJ' if shared_cnpj else 'Terminal',cnpjMissing=shared_cnpj and len(document_key(cl))!=14,groupConflict=shared_cnpj and not central and (len(dates)>1 or len(keys)>1),centralized=bool(central),licenseRecords=reference_ids if shared_cnpj else [],groupToken=token if shared_cnpj else ''))
 # Prefer explicit system record over matching legacy terminal representation; distinct systems stay distinct.
 used=set()
 for s in systems:
  m=mmap.get(s.get('machine'))
  if m and m.get('client')!=s.get('client'):m=None
  mirror=None;conflict=False
  if m:
   h,v=mapping(s,'systems');mh,mv=mapping(m,'machines')
   same=[x for x in systems if x.get('machine')==m['id'] and x.get('client')==s.get('client') and mapping(x,'systems')[0]==h]
   matching=[x for x in same if not mv or not mapping(x,'systems')[1] or mv==mapping(x,'systems')[1]]
   if (not mh or mh==h) and s in matching:
    used.add(m['id'])
    if len(matching)==1 or (cnpj_scope(s,'systems',clients,mmap,versions) and cnpj_scope(s,'systems',clients,mmap,versions)==cnpj_scope(m,'machines',clients,mmap,versions)):mirror=m
    else:
     conflict=True
     if not any(valid_date(x.get('expiry')) for x in matching):used.discard(m['id'])
  add('systems',s,m,mirror,conflict)
 for m in machines:
  if m['id'] not in used:add('machines',m,m)
 for key,lic in canonical.items():
  if key not in units:
   cl=next((x for x in clients.values() if document_key(x)==lic.get('cnpj')),None)
   if cl:units[key]=[('cnpjlicenses',{**lic,'client':cl['id']},None,None,False)]
 for key,members in units.items():emit(key,members)
 seen=set()
 for r in records(c,'certissued'):
  exp=valid_date(r.get('expiry'));cid=r.get('client')
  if cid not in clients or not exp or r.get('status') in ('Cancelado','Revogado','Renovado'):continue
  seen.add((cid,exp));result.append(dict(id='certissued:'+r['id'],kind='certissued',record=r['id'],client=cid,house='certificates',houseName='Certificados',systemName='',terminal='CLIENTE',expiry=exp,mode='Data',type='Certificado'))
 for cid,cl in clients.items():
  exp=valid_date((cl.get('certificate') or {}).get('expires'))
  if exp and (cid,exp) not in seen:result.append(dict(id='clients:'+cid,kind='clients',record=cid,client=cid,house='certificates',houseName='Certificados',systemName='',terminal='CLIENTE',expiry=exp,mode='Data',type='Certificado'))
 return sorted(result,key=lambda r:(r['expiry'],r['houseName'],clients[r['client']].get('name',''),r['id']))
def due_date(rule,previous,today):
 if rule.get('term')!='Fixo':return ''
 base=date.fromisoformat(previous if rule.get('base')=='Vencimento anterior' and previous else today)
 d=monthadd(base,int(rule['months']))
 if rule.get('endMonth'):d=d.replace(day=calendar.monthrange(d.year,d.month)[1])
 return d.isoformat()
def save_rule(c,records,get,save,d):
 h=d.get('house');v=d.get('system') or ''
 if not get(c,'houses',h) or (v and (get(c,'versions',v) or {}).get('house')!=h):raise ValueError('Software house/sistema inválido')
 old=get(c,'licensingrules',d.get('id')) if d.get('id') else None
 if d.get('id') and not old:raise ValueError('Regra não localizada')
 base='Data da Renovação' if d.get('base')=='Data atual' else d.get('base')
 mode=d.get('mode') or ((old or {}).get('mode') if (old or {}).get('house')==h else None) or rule_for([],h,v,get(c,'houses',h).get('name'))['mode']
 if mode not in ('Data','Boleto') or d.get('term') not in ('Manual','Fixo') or base not in ('Vencimento anterior','Data da Renovação'):raise ValueError('Regra inválida')
 n=int(d.get('months') or 6)
 if not 1<=n<=120:raise ValueError('Prazo de 1 a 120 meses')
 if any(r['house']==h and r.get('system','')==v and r['id']!=(old or {}).get('id') for r in records(c,'licensingrules')):raise ValueError('Já existe regra para esta combinação')
 return save(c,'licensingrules',{**({'id':old['id']} if old else {}),'house':h,'system':v,'mode':mode,'term':d['term'],'months':n,'base':base,'endMonth':d.get('endMonth') is True,'syncBoleto':d.get('syncBoleto') is True})
def cycle_data(plan,d):
 doc=str(d.get('document') or '').strip()[:100];amt=cash(d.get('amount'));qty=int(d.get('quantity') or 0);start=valid_date(d.get('date'));mode=d.get('interval','monthly');days=int(d.get('days') or 30)
 if not doc or amt<=0 or not 1<=qty<=120 or not start or mode not in ('monthly','days') or not 1<=days<=365:raise ValueError('Informe documento, valor, datas e quantidade válidos')
 start=date.fromisoformat(start)
 dates=[(monthadd(start,i) if mode=='monthly' else start+timedelta(days=i*days)).isoformat() for i in range(qty)]
 return doc,amt,qty,dates,mode,days
def cycle_current(rr,plan):
 cycle=plan.get('billingCycle') or ''
 return [r for r in rr if (r.get('billingCycle') or '')==cycle]
def renew(c,records,get,save,kind,plan,d):
 if plan.get('status')!='Ativo':raise ValueError('Plano não ativo')
 rr=plan_rows(c,records,plan);doc,amt,qty,dates,mode,days=cycle_data(plan,d)
 if d.get('expected')!=plan.get('updated'):raise ValueError('Plano mudou; atualize a tela')
 last=max((r['date'] for r in rr if valid_date(r.get('date'))),default='')
 if last and dates[0]<=last:raise ValueError('Primeiro vencimento deve ser posterior às parcelas existentes')
 offset=max([int(r.get('planIndex') or 0) for r in rr]+[0]);cycle=__import__('uuid').uuid4().hex
 allr=records(c,'receivables');names={str(r.get('name')) for r in allr if r.get('client')==plan['client']}
 for i,due in enumerate(dates,1):
  number=doc+'.'+str(offset+i)
  if number in names:raise ValueError('Número de cobrança já existente: '+number)
  r={'client':plan['client'],'name':number,'description':f'Mensalidade ({i}/{qty})','group':'Contrato' if kind=='contracts' else 'Mensalidade','date':due,'amount':str(amt),'paid':0,'status':'Pendente','method':plan.get('method') or 'Pix','boletoStatus':'A emitir' if plan.get('method')=='Boleto' else '', 'plan':plan['id'],'planIndex':offset+i,'billingCycle':cycle,'cycleIndex':i,'notes':str(d.get('notes') or '')[:2000]}
  if kind=='contracts':r['contract']=plan['id']
  save(c,'receivables',r)
 # Preserve all prior titles; update the same plan rather than create a duplicate.
 plan.update(billingCycle=cycle,billingDocument=doc,billingDate=dates[0],billingQuantity=qty,billingAmount=str(amt),billingInterval=mode,billingDays=days,billingNotes=str(d.get('notes') or '')[:2000]);save(c,kind,plan)
 return qty
def manage(c,records,get,save,kind,plan,d):
 if d.get('expected')!=plan.get('updated'):raise ValueError('Plano alterado; atualize')
 doc,amt,qty,dates,mode,days=cycle_data(plan,d)
 rr=cycle_current(plan_rows(c,records,plan),plan);ids=d.get('selected') or []
 if not isinstance(ids,list) or len(ids)!=len(set(ids)):raise ValueError('Seleção inválida')
 chosen=[r for r in rr if r['id'] in ids]
 if len(chosen)!=len(ids) or any(not eligible(r) for r in chosen):raise ValueError('Há títulos protegidos ou fora do ciclo')
 if chosen and not any(d.get(k) is True for k in ('applyNumber','applyValue','applyDates')):raise ValueError('Selecione os campos a aplicar')
 # Validate against every title, including protected rows, before replacing.
 other=[r for r in records(c,'receivables') if r.get('client')==plan['client'] and r['id'] not in ids]
 names={str(r.get('name')) for r in other};occupied={r.get('date') for r in other if r.get('plan')==plan['id'] and r.get('status')!='Cancelado'}
 for r in chosen:
  i=int(r.get('cycleIndex') or r.get('planIndex') or 0)
  if not 1<=i<=qty:raise ValueError('Quantidade deve comportar as parcelas selecionadas')
  if d.get('applyNumber') is True:
   n=doc+'.'+str(r.get('planIndex') or i)
   if n in names:raise ValueError('Número em uso: '+n)
   names.add(n);r['name']=n
  if d.get('applyValue') is True:
   if cents(r.get('discount'))>int(amt*100)+cents(r.get('interest')):raise ValueError('Desconto superior ao novo valor')
   r['amount']=str(amt)
  if d.get('applyDates') is True:
   dt=dates[i-1]
   if dt in occupied:raise ValueError('Vencimento já utilizado no plano: '+dt)
   occupied.add(dt);r['date']=dt
  save(c,'receivables',r)
 plan.update(billingDocument=doc,billingDate=dates[0],billingQuantity=qty,billingAmount=str(amt),billingInterval=mode,billingDays=days,billingNotes=str(d.get('notes') or '')[:2000]);save(c,kind,plan)
 return len(chosen)

def version_price(row,old=None):
 old=old or {};mode=row.get('priceMode',old.get('priceMode','')) or ''
 if mode not in ('','Fixo','Alterável'):raise ValueError('Tipo de valor inválido')
 if mode=='Fixo' and row.get('licensePrice',old.get('licensePrice')) in ('',None):raise ValueError('Informe o valor fixo da licença')
 row['priceMode']=mode
 value=row.get('licensePrice',old.get('licensePrice',''))
 row['licensePrice']=str(cash(value)) if mode and value not in ('',None) else ''
 return row

def price_units(c,records,get,p,links):
 machines={r['id']:r for r in records(c,'machines')};versions={r['id']:r for r in records(c,'versions')};clients={r['id']:r for r in records(c,'clients')}
 seen=set();result=[]
 for key in links:
  kind={'s:':'systems','m:':'machines','l:':'cnpjlicenses'}[key[:2]]
  r=get(c,kind,key[2:]) or {};h,v=installation_mapping(r,kind,machines,versions)
  scope=(r.get('id') if kind=='cnpjlicenses' else cnpj_scope(r,kind,clients,machines,versions)) or key
  if scope in seen:continue
  seen.add(scope);ver=versions.get(v,{})
  result.append((key,ver))
 return result

def contract_prices(c,records,get,row,old,links):
 import json
 combined={**(old or {}),**row}
 if combined.get('contractType')!='Licença':
  row.pop('licensePrices',None)
  if old and old.get('licensePrices') and row.get('contractType') and row['contractType']!='Licença':row['licensePrices']=[]
  return
 units=price_units(c,records,get,combined,links)
 configured=any(v.get('priceMode') in ('Fixo','Alterável') for _,v in units)
 if 'licensePrices' not in row:
  if configured and not old:raise ValueError('Calcule os valores das licenças no contrato')
  if old and old.get('licensePrices') and (set(links)!=set(contract_links(old)) or cash(combined.get('amount'))!=cash(old.get('amount'))):raise ValueError('Recalcule os valores das licenças antes de alterar o contrato')
  return
 raw=row['licensePrices']
 if isinstance(raw,str):
  try:raw=json.loads(raw)
  except ValueError:raise ValueError('Valores das licenças inválidos')
 if not isinstance(raw,dict) or set(raw)!=set(k for k,_ in units):raise ValueError('Informe o valor de cada licença selecionada')
 result=[];total=cash(0)
 for key,v in units:
  mode=v.get('priceMode') or 'Alterável'
  if raw[key] in ('',None):raise ValueError('Informe o valor de cada licença')
  val=cash(raw[key])
  if mode=='Fixo' and val!=cash(v.get('licensePrice')):raise ValueError('O valor fixo da versão não pode ser alterado')
  total+=val
  result.append({'key':key,'version':v.get('id',''),'mode':mode,'amount':str(val)})
 row['amount']=str(cash(total));row['licensePrices']=result
