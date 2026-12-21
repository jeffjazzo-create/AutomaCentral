"""Validador de licença por chave pública. Emissão é um pacote separado."""
import argparse,base64,json,datetime,calendar
from pathlib import Path

from cryptography.hazmat.primitives import serialization
def b64(b):return base64.urlsafe_b64encode(b).decode().rstrip('=')
def decode(s):return base64.urlsafe_b64decode(s+'='*((-len(s))%4))
def expiry(months):
 d=datetime.date.today();n=d.month-1+months;y=d.year+n//12;m=n%12+1
 return datetime.date(y,m,min(d.day,calendar.monthrange(y,m)[1])).isoformat()
def verify(token,public,installation):
 from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
 p,s=token.split('.');raw=decode(p);Ed25519PublicKey.from_public_bytes(decode(public.strip())).verify(decode(s),raw);d=json.loads(raw)
 if d['installation']!=installation:raise ValueError('Licença de outra instalação')
 if d['expires'] and datetime.date.today().isoformat()>d['expires']:raise ValueError('Licença expirada')
 return d
