"""Temporary LAN-only CA download. Never serves files from disk by URL."""
import argparse
import hashlib
import html
import ipaddress
import json
import plistlib
import secrets
import struct
import time
import uuid
import zlib
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import serialization
from qrencoder_local import QRCode, QR8bitByte, QRErrorCorrectLevel

NETWORKS = tuple(ipaddress.ip_network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))
TTL=600

def private_ipv4(value):
    ip=ipaddress.IPv4Address(value)
    if not any(ip in network for network in NETWORKS):
        raise ValueError('Selecione um IP IPv4 de rede privada.')
    return str(ip)

def png_qr(text):
    qr=QRCode(None,QRErrorCorrectLevel.M)
    qr.addData(QR8bitByte(text)); qr.make()
    n=qr.getModuleCount(); scale=8; size=(n+8)*scale
    rows=[]
    for y in range(-4,n+4):
        pixels=bytes(0 if 0<=x<n and 0<=y<n and qr.isDark(y,x) else 255 for x in range(-4,n+4))
        line=b'\x00'+b''.join(bytes([p])*scale for p in pixels)
        rows.extend([line]*scale)
    def chunk(kind,data):
        return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',size,size,8,0,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(rows)))+chunk(b'IEND',b'')

def public_ca(path):
    cert=x509.load_der_x509_certificate(path.read_bytes())
    if not cert.extensions.get_extension_for_class(x509.BasicConstraints).value.ca:
        raise ValueError('O certificado selecionado não é uma CA.')
    if cert.subject!=cert.issuer or not cert.not_valid_before_utc<=datetime.now(timezone.utc)<cert.not_valid_after_utc:
        raise ValueError('CA local inválida ou expirada.')
    return cert.public_bytes(serialization.Encoding.DER)

def ios_profile(der):
    uid=str(uuid.uuid4())
    common={'PayloadVersion':1,'PayloadOrganization':'AutomaCentral'}
    return plistlib.dumps({**common,'PayloadType':'Configuration','PayloadUUID':uid,
        'PayloadIdentifier':'br.codegris.automacentral.ca.'+uid,'PayloadDisplayName':'AutomaCentral — CA local',
        'PayloadDescription':'Instala apenas a autoridade pública do servidor local.',
        'PayloadContent':[{**common,'PayloadType':'com.apple.security.root',
            'PayloadUUID':str(uuid.uuid4()),'PayloadIdentifier':'br.codegris.automacentral.ca.'+uid+'.root',
            'PayloadDisplayName':'AutomaCentral — CA local','PayloadContent':der}]})

def run(args):
    ip=private_ipv4(args.ip)
    base=Path(args.base).resolve(); path=(base/args.ca).resolve()
    if not path.is_relative_to(base) or path.name!='rootCA.cer':
        raise ValueError('Selecione a CA pública gerada pelo sistema.')
    der=public_ca(path); profile=ios_profile(der)
    fingerprint=hashlib.sha256(der).hexdigest().upper()
    fingerprint=' '.join(fingerprint[i:i+2] for i in range(0,64,2))
    token='/'+secrets.token_urlsafe(24)
    expires=time.monotonic()+TTL
    panel=f'https://{ip}:{args.panel_port}/'
    page=f"""<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AutomaCentral | Certificado local</title>
<style>body{{margin:0;background:#f5f4f9;color:#20213a;font:16px system-ui,sans-serif}}main{{max-width:490px;margin:28px auto;padding:24px}}h1{{font-size:27px}}a.button{{display:block;background:#433884;color:white;border-radius:10px;padding:16px;margin:12px 0;text-decoration:none;font-weight:650}}small{{display:block;overflow-wrap:anywhere}}section{{background:white;padding:18px;border-radius:12px;margin:18px 0}}p{{line-height:1.5}}</style>
<main><h1>AutomaCentral</h1><h2>Certificado do servidor local</h2><p>Escolha o seu aparelho. Este link temporário contém apenas a CA pública.</p>
<a class="button" href="{token}/AutomaCentral-CA-local.cer">Android · baixar certificado (.cer)</a>
<a class="button" href="{token}/AutomaCentral-CA-local.mobileconfig">iPhone · baixar perfil (.mobileconfig)</a>
<section><strong>Antes de confiar</strong><p>Use apenas sua própria rede privada. Compare a impressão digital SHA-256 do certificado com a exibida no computador. Se não puder verificá-la, transfira o arquivo exportado pelo menu da bandeja por um meio confiável.</p><small>{fingerprint}</small></section>
<p><strong>Android:</strong> instale como Certificado de CA nas configurações de segurança.</p><p><strong>iPhone:</strong> instale o perfil baixado e habilite confiança total em Ajustes → Geral → Sobre → Certificados Confiáveis.</p>
<a href="{html.escape(panel,quote=True)}">Abrir o sistema após instalar e confiar</a></main></html>""".encode()
    class Handler(BaseHTTPRequestHandler):
        timeout=4
        def log_message(self,*a): pass
        def do_GET(self):
            if time.monotonic() >= expires or Path(args.stop).exists():
                self.send_error(410);return
            choices={token:(page,'text/html; charset=utf-8',None),
                token+'/AutomaCentral-CA-local.cer':(der,'application/x-x509-ca-cert','AutomaCentral-CA-local.cer'),
                token+'/AutomaCentral-CA-local.mobileconfig':(profile,'application/x-apple-aspen-config','AutomaCentral-CA-local.mobileconfig')}
            if self.path not in choices:
                self.send_error(404);return
            payload,ct,filename=choices[self.path]
            self.send_response(200);self.send_header('Content-Type',ct)
            self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'")
            if filename:self.send_header('Content-Disposition',f'attachment; filename="{filename}"')
            self.send_header('Content-Length',str(len(payload)));self.end_headers()
            self.wfile.write(payload)
    with ThreadingHTTPServer((ip,0),Handler) as server:
        server.daemon_threads=True;server.timeout=.4
        url=f'http://{ip}:{server.server_port}{token}'
        Path(args.qr).write_bytes(png_qr(url))
        Path(args.ready).write_text(json.dumps({'url':url,'panel':panel,'sha256':fingerprint,'ttl':TTL}),encoding='utf-8')
        while time.monotonic()<expires and not Path(args.stop).exists():
            server.handle_request()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for arg in ('base','ca','ip','qr','ready','stop'):p.add_argument('--'+arg,required=True)
    p.add_argument('--panel-port',required=True,type=int)
    args=p.parse_args()
    try:run(args)
    except Exception as e:
        Path(args.ready).write_text(json.dumps({'error':str(e)},ensure_ascii=True),encoding='utf-8')
        raise SystemExit(1)
