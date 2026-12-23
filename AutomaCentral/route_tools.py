"""Route service: use stored coordinates, otherwise resolve CEP for this calculation."""
import json,math,os,re,urllib.request
from urllib.error import HTTPError,URLError

def coords(record):
 try:
  lat,lon=float(record.get('lat')),float(record.get('lon'))
  if not math.isfinite(lat) or not math.isfinite(lon) or not (-90<=lat<=90 and -180<=lon<=180) or (lat==0 and lon==0):return None
  return [lat,lon]
 except (ValueError,TypeError):return None

def request_json(url,timeout=10):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'AutomaCentral/0.6.22','Accept':'application/json'}),timeout=timeout) as response:
  return json.loads(response.read(4000000))

def locate(record,label):
 result=coords(record)
 if result:return result,record.get('geoSource')=='cep'
 cep=re.sub(r'\D','',str(record.get('cep','')))
 if len(cep)!=8:raise ValueError('Informe o CEP ou as coordenadas de '+label+' para calcular a rota.')
 try:
  data=request_json('https://brasilapi.com.br/api/cep/v2/'+cep)
  xy=data['location']['coordinates']
  result=coords({'lat':xy['latitude'],'lon':xy['longitude']})
  if not result:raise ValueError()
 except (OSError,ValueError,KeyError,TypeError):
  raise ValueError('Não foi possível localizar '+label+' pelo CEP. Confira o endereço e informe as coordenadas, ou abra a rota pelo endereço.')
 return result,True

def route(company,customer):
 origin,oa=locate(company,'sede')
 dest,da=locate(customer,'cliente')
 lat,lon=origin;clat,clon=dest
 # Allow deployment with a dedicated/authorized OSRM instance instead of demo service.
 base=os.getenv('AC_ROUTE_URL','https://router.project-osrm.org').rstrip('/')
 url=f'{base}/route/v1/driving/{lon},{lat};{clon},{clat}?overview=full&geometries=geojson'
 try:
  raw=request_json(url,timeout=12)
 except (OSError,ValueError) as e:
  raise ValueError('Serviço de rotas indisponível ou sem conexão. Abra a rota no Google Maps ou Waze.') from e
 if raw.get('code')!='Ok' or not raw.get('routes'):
  raise ValueError('Nenhuma rota de carro encontrada. Confira as coordenadas ou abra a rota pelo endereço.')
 try:
  r=raw['routes'][0];geometry=r['geometry'];distance=float(r['distance']);duration=float(r['duration'])
  if geometry['type']!='LineString' or len(geometry['coordinates'])<2 or not math.isfinite(distance) or not math.isfinite(duration) or min(distance,duration)<0:raise ValueError()
 except (TypeError,KeyError,ValueError):raise ValueError('O serviço de rotas retornou dados inválidos.')
 return {'geometry':geometry,'distance':distance,'duration':duration,'origin':origin,'destination':dest,'approximate':oa or da}
