"""Address-safe routes: legacy CEP coordinates are never assumed accurate."""
import json,math,os,re,urllib.request,unicodedata,hashlib
from urllib.parse import urlencode
from urllib.error import HTTPError,URLError

ADDRESS_FIELDS=('address','district','city','state','cep')
def norm(x):
 return ' '.join(re.sub(r'[^a-z0-9 ]',' ',''.join(c for c in unicodedata.normalize('NFD',str(x or '').lower()) if not unicodedata.combining(c))).split())
def address_key(record):
 return hashlib.sha256(json.dumps([norm(record.get(f)) if f!='cep' else re.sub(r'\D','',str(record.get(f,''))) for f in ADDRESS_FIELDS],ensure_ascii=False).encode()).hexdigest()
def coords(record):
 try:
  lat,lon=float(record.get('lat')),float(record.get('lon'))
  if not math.isfinite(lat) or not math.isfinite(lon) or not (-90<=lat<=90 and -180<=lon<=180) or (lat==0 and lon==0):return None
  return [lat,lon]
 except (ValueError,TypeError):return None
def trusted(record):
 return coords(record) if record.get('geoSource')=='manual' and record.get('geoAddressKey')==address_key(record) else None
def normalize_geo(row,old=None):
 old=old or {};candidate={**old,**row};row.pop('geoAddressKey',None)
 if row.get('geoSource')=='manual':
  if not coords(candidate):raise ValueError('Informe latitude e longitude válidas')
  if not all(f in row for f in ('lat','lon')):raise ValueError('Confirme as duas coordenadas')
  row['geoAddressKey']=address_key(candidate)
 elif any(f in row for f in (*ADDRESS_FIELDS,'lat','lon','geoSource')):
  if address_key(old)!=address_key(candidate) or coords(old)!=coords(candidate) or row.get('geoSource') not in (None,'manual'):
   row['geoSource']='';row['geoAddressKey']=''
 return row

def request_json(url,timeout=10):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'AutomaCentral/0.6.23','Accept':'application/json'}),timeout=timeout) as response:
  return json.loads(response.read(4000000))

def street_key(text):
 val=norm(text)
 return re.sub(r'^(av|avenida|r|rua|estr|estrada|al|alameda|trav|travessa) +','',val)
def matches_address(record,item):
 addr=item.get('address') or {};road=addr.get('road') or addr.get('pedestrian') or addr.get('residential')
 if not road or not record.get('address') or not record.get('city'):return False
 street=str(record['address']).strip();m=re.search(r'(?:,\s*|\s+)(\d+[A-Za-z]?)\s*$',street)
 if m:
  if norm(addr.get('house_number'))!=norm(m.group(1)):return False
  street=street[:m.start()]
 if street_key(street)!=street_key(road):return False
 if str(addr.get('country_code','')).lower()!='br':return False
 if norm(record.get('city')) not in [norm(addr.get(k)) for k in ('city','town','village','municipality','city_district')]:return False
 uf=norm(record.get('state'))
 if uf and uf not in (norm(addr.get('state')),norm(str(addr.get('ISO3166-2-lvl4','')).replace('BR-',''))):return False
 expected=re.sub(r'\D','',str(record.get('cep','')));actual=re.sub(r'\D','',str(addr.get('postcode','')))
 if expected and actual and expected!=actual:return False
 return True
def locate(record,label):
 result=trusted(record)
 if result:return result,False
 endpoint=os.getenv('AC_GEOCODE_URL','').strip().rstrip('/')
 if not endpoint:
  raise ValueError('Localização de '+label+' ainda não confirmada. Use Corrigir localização ou abra a rota pelo endereço. As coordenadas antigas obtidas por CEP não são consideradas confiáveis.')
 if not record.get('address') or not record.get('city'):
  raise ValueError('Preencha logradouro e cidade de '+label+'.')
 query=', '.join(str(record[f]) for f in ADDRESS_FIELDS if record.get(f))+', Brasil'
 try:
  raw=request_json(endpoint+'/search?'+urlencode({'q':query,'format':'jsonv2','addressdetails':1,'countrycodes':'br','limit':5}),timeout=10)
  valid=[(coords(x),x) for x in raw if isinstance(x,dict) and matches_address(record,x) and coords(x)]
  # Do not pick arbitrarily between geographically different matches.
  if not valid or any(math.dist(valid[0][0],xy)>0.001 for xy,_ in valid[1:]):raise ValueError()
 except (OSError,ValueError,KeyError,TypeError):
  raise ValueError('O endereço de '+label+' não foi localizado com segurança. Confira o número e confirme a localização no mapa externo.')
 return valid[0][0],not bool(valid[0][1].get('address',{}).get('house_number'))

def route(company,customer):
 origin,oa=locate(company,'sede')
 dest,da=locate(customer,'cliente')
 if math.dist(origin,dest)<0.00001:
  raise ValueError('Sede e cliente têm coordenadas iguais. Confira as duas localizações antes de calcular.')
 lat,lon=origin;clat,clon=dest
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
  if geometry['type']!='LineString' or len(geometry['coordinates'])<2 or not math.isfinite(distance) or not math.isfinite(duration) or min(distance,duration)<=0:raise ValueError()
  # Reject route engine snapping both sides to the same remote place.
  start,end=geometry['coordinates'][0],geometry['coordinates'][-1]
  if math.dist([start[1],start[0]],origin)>0.02 or math.dist([end[1],end[0]],dest)>0.02:raise ValueError()
 except (TypeError,KeyError,ValueError,IndexError):raise ValueError('A rota não corresponde às localizações informadas. Confira o endereço e tente novamente.')
 return {'geometry':geometry,'distance':distance,'duration':duration,'origin':origin,'destination':dest,'approximate':oa or da}
