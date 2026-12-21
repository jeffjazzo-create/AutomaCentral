"""Certificados TLS locais, usados pelo gerenciador de bandeja e CLI.
A autoridade de cada instalação é exclusiva. No Windows a chave da CA usa DPAPI
do usuário atual; só o certificado público pode ser exportado.
"""
import argparse
import ctypes
from datetime import datetime, timedelta, timezone
import ipaddress
import json
import os
from pathlib import Path
import re
import ssl
import sys
import uuid

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID


def write_private(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(data)


def key_bytes(key):
    return key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())


def dpapi(data, protect):
    from ctypes import wintypes
    class Blob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_ubyte))]
    backing = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
    inp, out = Blob(len(data), backing), Blob()
    crypt = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    ptr = ctypes.POINTER(Blob)
    if protect:
        func = crypt.CryptProtectData
        func.argtypes = [ptr, wintypes.LPCWSTR, ptr, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ptr]
        desc = "AutomaCentral - chave privada CA"
    else:
        func = crypt.CryptUnprotectData
        func.argtypes = [ptr, ctypes.POINTER(wintypes.LPWSTR), ptr, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ptr]
        desc = None
    func.restype = wintypes.BOOL
    if not func(ctypes.byref(inp), desc, None, None, None, 1, ctypes.byref(out)):
        raise OSError(ctypes.get_last_error(), "DPAPI não conseguiu proteger ou abrir a chave desta conta Windows.")
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        kernel.LocalFree(ctypes.cast(out.pbData, ctypes.c_void_p))


def under(base, rel):
    p = (base / rel).resolve()
    if not p.is_relative_to(base.resolve()):
        raise ValueError("Caminho de certificado fora da pasta HTTPS.")
    return p


def allocate(base, kind):
    path = base / kind / uuid.uuid4().hex
    path.mkdir(parents=True, mode=0o700)
    return path


def name(value):
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, value)])


def generate_ca(base):
    folder = allocate(base, "ca")
    now = datetime.now(timezone.utc)
    key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    subject = name("AutomaCentral - CA local " + folder.name[:8])
    cert = (x509.CertificateBuilder().subject_name(subject).issuer_name(subject)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=5)).not_valid_after(now + timedelta(days=1825))
            .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
            .add_extension(x509.KeyUsage(False, False, False, False, False, True, True, False, False), critical=True)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
            .sign(key, hashes.SHA256()))
    raw = key_bytes(key)
    if os.name == "nt":
        write_private(folder / "rootCA.dpapi", dpapi(raw, True))
    else:
        write_private(folder / "rootCA-key.pem", raw)
    (folder / "rootCA.cer").write_bytes(cert.public_bytes(serialization.Encoding.DER))
    (folder / "rootCA.pem").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return folder / "rootCA.cer", cert, key


def existing_ca(base, relative):
    cer = under(base, relative)
    ca = x509.load_der_x509_certificate(cer.read_bytes())
    keyfile = cer.parent / ("rootCA.dpapi" if os.name == "nt" else "rootCA-key.pem")
    try:
        raw = keyfile.read_bytes()
        if os.name == "nt":
            raw = dpapi(raw, False)
        key = serialization.load_pem_private_key(raw, password=None)
    except Exception as e:
        raise ValueError("Não foi possível abrir a autoridade anterior. Crie uma nova CA e volte a confiar nela nos aparelhos.") from e
    if key.public_key().public_numbers() != ca.public_key().public_numbers():
        raise ValueError("A chave da autoridade não corresponde ao certificado.")
    if not ca.extensions.get_extension_for_class(x509.BasicConstraints).value.ca:
        raise ValueError("O certificado selecionado não é uma autoridade local.")
    if ca.not_valid_after_utc <= datetime.now(timezone.utc) + timedelta(days=2):
        raise ValueError("A autoridade anterior expirou ou está prestes a expirar. Crie uma nova CA.")
    return cer, ca, key


def sans(items):
    result, seen = [], set()
    for value in ("localhost", "127.0.0.1", "::1", *items):
        value = value.strip().rstrip(".")
        if not value:
            continue
        try:
            ip = ipaddress.ip_address(value)
        except ValueError:
            # Names only, no URLs, wildcards, ports, paths or credentials.
            try:
                label = value.encode("idna").decode("ascii").lower()
            except UnicodeError as exc:
                raise ValueError(f"Nome inválido: {value}") from exc
            if len(label) > 253 or not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", p) for p in label.split(".")):
                raise ValueError(f"Nome/IP inválido: {value}. Informe apenas o IP ou nome, sem https:// nem porta.")
            item = x509.DNSName(label)
        else:
            if ip.is_unspecified or ip.is_multicast:
                raise ValueError(f"IP inválido para HTTPS: {value}")
            if ip.is_link_local and ip.version == 6:
                continue
            item, label = x509.IPAddress(ip), str(ip)
        if label not in seen:
            result.append(item)
            seen.add(label)
        if len(result) > 64:
            raise ValueError("Limite de 64 endereços no certificado.")
    return result


def validate(certfile, keyfile, host=""):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(str(certfile), str(keyfile), password=lambda: b"")
    cert = x509.load_pem_x509_certificate(Path(certfile).read_bytes())
    now = datetime.now(timezone.utc)
    if not cert.not_valid_before_utc <= now < cert.not_valid_after_utc:
        raise ValueError("Certificado fora do período de validade.")
    try:
        alt = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        labels = [str(i.value) for i in alt if isinstance(i, (x509.DNSName, x509.IPAddress))]
    except x509.ExtensionNotFound:
        alt, labels = [], []
    if host:
        try:
            ip = ipaddress.ip_address(host)
            match = any(isinstance(x, x509.IPAddress) and x.value == ip for x in alt)
        except ValueError:
            hostname = host.encode("idna").decode("ascii").lower().rstrip(".")
            def dns_match(pattern):
                pattern = pattern.lower().rstrip(".")
                return hostname == pattern or (pattern.startswith("*.") and hostname.endswith(pattern[1:]) and hostname.count(".") == pattern.count("."))
            match = any(isinstance(x, x509.DNSName) and dns_match(x.value) for x in alt)
        if not match:
            raise ValueError(f"O certificado não é válido para o endereço {host}. Escolha um nome presente no certificado ou gere outro.")
    return {"expires": cert.not_valid_after_utc.strftime("%Y-%m-%d"), "hosts": labels}


def generate(base, hosts, ca_rel=""):
    names = sans(hosts)
    cer, ca, cakey = existing_ca(base, ca_rel) if ca_rel else generate_ca(base)
    now = datetime.now(timezone.utc)
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    cert = (x509.CertificateBuilder().subject_name(name("AutomaCentral"))
            .issuer_name(ca.subject).public_key(private.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=5)).not_valid_after(min(now + timedelta(days=365), ca.not_valid_after_utc))
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(x509.KeyUsage(True, False, True, False, False, False, False, False, False), critical=True)
            .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
            .add_extension(x509.SubjectAlternativeName(names), critical=False)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(private.public_key()), critical=False)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(cakey.public_key()), critical=False)
            .sign(cakey, hashes.SHA256()))
    folder = allocate(base, "server")
    crt, key = folder / "cert.pem", folder / "key.pem"
    crt.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    write_private(key, key_bytes(private))
    return {"cert": crt.relative_to(base).as_posix(), "key": key.relative_to(base).as_posix(),
            "ca": cer.relative_to(base).as_posix(), **validate(crt, key)}


def import_pair(base, source_cert, source_key):
    # Read/validate the pair before its use, preserving chain PEM and never modifying source files.
    folder = allocate(base, "imported")
    crt, key = folder / "cert.pem", folder / "key.pem"
    try:
        crt.write_bytes(Path(source_cert).read_bytes())
        write_private(key, Path(source_key).read_bytes())
        info = validate(crt, key)
    except Exception:
        crt.unlink(missing_ok=True)
        key.unlink(missing_ok=True)
        folder.rmdir()
        raise
    return {"cert": crt.relative_to(base).as_posix(), "key": key.relative_to(base).as_posix(), "ca": "", **info}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    g = sub.add_parser("generate")
    g.add_argument("--hosts", default="")
    g.add_argument("--ca", default="")
    i = sub.add_parser("import")
    i.add_argument("--cert", required=True)
    i.add_argument("--key", required=True)
    v = sub.add_parser("validate")
    v.add_argument("--cert", required=True)
    v.add_argument("--key", required=True)
    v.add_argument("--host", default="")
    a = parser.parse_args()
    base = Path(a.base).resolve()
    try:
        if a.command == "generate":
            output = generate(base, re.split(r"[,;\s]+", a.hosts), a.ca)
        elif a.command == "import":
            output = import_pair(base, a.cert, a.key)
        else:
            output = validate(under(base, a.cert), under(base, a.key), a.host)
        print(json.dumps(output, ensure_ascii=True))
    except Exception as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=True))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
