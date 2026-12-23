"""Deterministic routing/CEP tests without sending client data to external services."""
from unittest.mock import patch
import route_tools as r
from urllib.error import URLError

def fake(url,timeout=10):
 if 'brasilapi' in url:return {'location':{'coordinates':{'latitude':'-23.45','longitude':'-46.55'}}}
 assert '/route/v1/driving/-46.55,-23.45;-46.6,-23.5' in url
 return {'code':'Ok','routes':[{'geometry':{'type':'LineString','coordinates':[[-46.55,-23.45],[-46.6,-23.5]]},'distance':9000,'duration':1200}]}
with patch.object(r,'request_json',side_effect=fake):
 out=r.route({'cep':'07000-000'},{'lat':-23.5,'lon':-46.6})
 assert out['origin']==[-23.45,-46.55] and out['destination']==[-23.5,-46.6] and out['approximate'] and out['distance']==9000
with patch.object(r,'request_json',return_value={'code':'NoRoute'}):
 try:r.route({'lat':-23.45,'lon':-46.55},{'lat':-23.5,'lon':-46.6})
 except ValueError as e:assert 'Nenhuma rota' in str(e)
 else:raise AssertionError('NoRoute aceito')
with patch.object(r,'request_json',side_effect=URLError('offline')):
 try:r.route({'lat':-23.45,'lon':-46.55},{'lat':-23.5,'lon':-46.6})
 except ValueError as e:assert 'indisponível' in str(e)
 else:raise AssertionError('Serviço offline aceito')
try:r.route({}, {'lat':-23.5,'lon':-46.6})
except ValueError as e:assert 'sede' in str(e)
else:raise AssertionError('Sede inválida')
assert r.coords({'lat':'0','lon':'0'}) is None
print('OK: rota por CEP/coordenadas, distância/tempo, erro de serviço e ausência de rota.')
