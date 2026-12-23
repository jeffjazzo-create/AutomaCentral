"""Validation and backward-compatible storage for terminal peripherals."""
PROGRAMS=('MGV5','MGV6','MGV7','Smart Filizola','Urano','Balmak','UPX','Triunfo','Ramuza','SMAK','Elgin','Outros')
LEGACY={
 'printers':('printer','printerModel','printerSerial','printerConnection'),
 'pdvScales':('scale','scalePort','scaleConnection','scaleSpeed'),
}
LISTS={**{k:v+('ip',)+(('serial',) if k=='pdvScales' else ('printerName','printerShare')) for k,v in LEGACY.items()},'scalePrograms':('program','other','notes')}
SINGLE=('scannerModel','scannerPort','tefOperator','tefPinpad','tefPort','tefTerminal','tefServer','tefNotes','drawerModel')
def clean(value,limit=300):
 if not isinstance(value,str) or len(value)>limit:raise ValueError('Configuração de periférico inválida ou muito extensa')
 return value.strip()
def normalize(row,old=None):
 old=old or {}
 for k,fields in LISTS.items():
  legacy=LEGACY.get(k,())
  if k not in row:
   if not any(f in row for f in legacy):continue
   first={f:row.get(f,old.get(f,'')) or '' for f in legacy}
   previous=old.get(k)
   if isinstance(previous,list) and previous:
    raw=[{**previous[0],**first},*previous[1:]]
   else:raw=[first]
  else:raw=row[k]
  if not isinstance(raw,list) or len(raw)>50:raise ValueError('Informe até 50 periféricos por seção')
  result=[]
  for item in raw:
   if not isinstance(item,dict):raise ValueError('Periférico inválido')
   data={f:clean(item.get(f,''),2000 if f=='notes' else 300) for f in fields}
   if not any(data.values()):continue
   if k=='scalePrograms':
    if data['program'] not in PROGRAMS or (data['program']=='Outros' and not data['other']):raise ValueError('Programa de balança inválido; informe o nome em Outros')
    if data['program']!='Outros':data['other']=''
   result.append(data)
  row[k]=result
  for f in legacy:row[f]=result[0][f] if result else ''
 for f in SINGLE:
  if f in row:row[f]=clean(row[f],2000 if f=='tefNotes' else 300)
 for f,values in [('touchMonitor',('','Sim','Não')),('drawerConnection',('','Com conexão','Sem conexão'))]:
  if f in row and row[f] not in values:raise ValueError('Opção de periférico inválida')
 return row
