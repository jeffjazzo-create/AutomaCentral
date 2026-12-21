import base64,json,datetime,calendar,getpass
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
def b64(b):return base64.urlsafe_b64encode(b).decode().rstrip('=')
def keypath():
 return Path(input('Caminho da chave privada PEM (somente neste PC): ').strip().strip('"')).expanduser()
def expiry(months):
 d=datetime.date.today();n=d.month-1+months;y=d.year+n//12;m=n%12+1
 return datetime.date(y,m,min(d.day,calendar.monthrange(y,m)[1])).isoformat()
while True:
 print('\nCODEGRIS | LICENCIADOR AUTOFUNCIONAL OFFLINE\n1 - Criar par de chaves\n2 - Emitir licença\n3 - Exibir chave pública\n0 - Sair')
 try:
  op=input('Opção: ').strip()
  if op=='0':break
  if op=='1':
   path=keypath()
   if path.exists():raise ValueError('Arquivo já existe: nunca sobrescreva a chave anterior.')
   pw=getpass.getpass('Senha da chave (mín. 12 caracteres): ')
   if len(pw)<12 or getpass.getpass('Confirme a senha: ')!=pw:raise ValueError('Senha inválida')
   key=Ed25519PrivateKey.generate()
   with path.open('xb') as f:f.write(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.BestAvailableEncryption(pw.encode())))
   print('Preserve a chave privada somente no computador emissor.')
  elif op in ('2','3'):
   path=keypath();pw=getpass.getpass('Senha da chave (vazia apenas para chave antiga sem senha): ')
   key=serialization.load_pem_private_key(path.read_bytes(),password=pw.encode() if pw else None)
   if not isinstance(key,Ed25519PrivateKey):raise ValueError('Chave incompatível')
  else:continue
  pub=b64(key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw))
  print('Chave pública AC_LICENSE_PUBLIC:',pub)
  if op=='2':
   iid=input('Identificador da instalação: ').strip()
   if not iid or len(iid)>120:raise ValueError('Identificador inválido')
   period=input('Prazo (1, 3, 6, 12 ou vitalicio): ').strip()
   if period not in ('1','3','6','12','vitalicio'):raise ValueError('Prazo inválido')
   payload=json.dumps({'installation':iid,'expires':None if period=='vitalicio' else expiry(int(period)),'issued':datetime.date.today().isoformat()},separators=(',',':')).encode()
   print('\nCONTRACHAVE:\n'+b64(payload)+'.'+b64(key.sign(payload))+'\n')
 except (Exception,KeyboardInterrupt) as e:print('Operação não concluída:',e)
