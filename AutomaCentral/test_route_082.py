"""Regression updated: only verified coordinates may be sent for routing."""
from unittest.mock import patch
import route_tools as r
from urllib.error import URLError
def confirmed(lat,lon):return r.normalize_geo({'lat':lat,'lon':lon,'geoSource':'manual'})
origin=confirmed(-23.45,-46.55);dest=confirmed(-23.5,-46.6)
with patch.object(r,'request_json',return_value={'code':'NoRoute'}):
 try:r.route(origin,dest)
 except ValueError as e:assert 'Nenhuma rota' in str(e)
 else:raise AssertionError('NoRoute aceito')
with patch.object(r,'request_json',side_effect=URLError('offline')):
 try:r.route(origin,dest)
 except ValueError as e:assert 'indisponível' in str(e)
 else:raise AssertionError('Serviço offline aceito')
assert r.coords({'lat':'0','lon':'0'}) is None
print('OK: ausência de rota e serviço indisponível com coordenadas confirmadas.')
