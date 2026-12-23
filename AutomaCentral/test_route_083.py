from unittest.mock import patch
import route_tools as r
from urllib.error import URLError
def confirmed(lat,lon,**address):
 row=dict(lat=lat,lon=lon,geoSource='manual',**address)
 return r.normalize_geo(row)
origin=confirmed(-23.45,-46.55,address='Rua A, 1',city='Guarulhos',state='SP')
dest=confirmed(-23.5,-46.6,address='Rua B, 2',city='São Paulo',state='SP')
def fake(url,timeout=10):
 assert '/route/v1/driving/-46.55,-23.45;-46.6,-23.5' in url
 return {'code':'Ok','routes':[{'geometry':{'type':'LineString','coordinates':[[-46.55,-23.45],[-46.6,-23.5]]},'distance':9000,'duration':1200}]}
with patch.object(r,'request_json',side_effect=fake):
 out=r.route(origin,dest);assert out['distance']==9000 and not out['approximate']
for src,dt in [({'cep':'07000-000','lat':-23.55,'lon':-46.63},dest),(origin,origin),({**origin,'address':'Rua C'},dest)]:
 with patch.object(r,'request_json') as req:
  try:r.route(src,dt)
  except ValueError:pass
  else:raise AssertionError('Rota incorreta aceita')
  assert not req.called
with patch.object(r,'request_json',return_value={'code':'Ok','routes':[{'geometry':{'type':'LineString','coordinates':[[-46.63,-23.55],[-46.63,-23.55]]},'distance':0,'duration':0}]}):
 try:r.route(origin,dest)
 except ValueError:pass
 else:raise AssertionError('Rota de 0 km aceita')
with patch.dict(r.os.environ,{'AC_GEOCODE_URL':'https://geocoder.example'}),patch.object(r,'request_json',return_value=[{'lat':'-23.55','lon':'-46.63','address':{'road':'Praça do Patriarca','city':'São Paulo','country_code':'br','ISO3166-2-lvl4':'BR-SP'}}]):
 try:r.locate({'address':'Avenida Tucuruvi','city':'São Paulo','state':'SP'},'cliente')
 except ValueError:pass
 else:raise AssertionError('Praça do Patriarca aceita')
print('OK: coordenadas antigas descartadas, endereços atualizados, rota zero rejeitada e resultado incompatível rejeitado.')
