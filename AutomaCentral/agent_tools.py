"""Explicit, private-network targets and maintenance windows for permitted terminals."""
from datetime import datetime,timezone,timedelta
import ipaddress
def configure(d):
    targets=d.get('targets') or []
    if not isinstance(targets,list) or len(targets)>20:raise ValueError('Até 20 destinos por terminal')
    out=[]
    for x in targets:
        try:ip=ipaddress.ip_address(str(x.get('ip','')))
        except ValueError:raise ValueError('Informe endereço IPv4 privado')
        if ip.version!=4 or not any(ip in ipaddress.ip_network(net) for net in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):raise ValueError('Somente IPv4 de rede local privada')
        port=int(x.get('port') or 0)
        if not 0<=port<=65535:raise ValueError('Porta inválida')
        name=str(x.get('name','')).strip()[:100]
        out.append({'name':name or str(ip),'ip':str(ip),'port':port})
    hours=int(d.get('maintenanceHours') or 0)
    if not 0<=hours<=168:raise ValueError('Manutenção até 168 horas')
    return {'targets':out,'inventory':d.get('inventory') is True,'maintenanceUntil':(datetime.now(timezone.utc)+timedelta(hours=hours)).isoformat() if hours else ''}
def maintenance(r,now=None):
    try:return datetime.fromisoformat(r.get('agentConfig',{}).get('maintenanceUntil',''))>(now or datetime.now(timezone.utc))
    except (ValueError,TypeError):return False
