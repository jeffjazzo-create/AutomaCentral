import os,tempfile,threading,json,urllib.request,http.cookiejar
with tempfile.TemporaryDirectory() as data:
 os.environ['AC_DATA']=data
 import server as s
 s.init()
 nodes=[{'id':'a','name':'PDV','type':'Computador','x':25,'y':40},{'id':'b','name':'Wi-Fi','type':'Roteador','x':250,'y':40,'ssid':'Rede teste','ip':'192.168.1.1','wifiPassword':'senha-teste-!'}]
 links=[{'from':'a','to':'b','type':'Ethernet'},{'from':'a','to':'b','type':'USB'}]
 with s.db() as db:s.save(db,'clients',{'id':'client','name':'Cliente teste'})
 srv=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
 threading.Thread(target=srv.serve_forever,daemon=True).start()
 try:
  opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
  def api(path,data=None):
   req=urllib.request.Request(f'http://127.0.0.1:{srv.server_port}/api/{path}',data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
   with opener.open(req) as r:return json.load(r)
  api('login',{'login':'central','password':'12345678'})
  def update(nodes,links):return api('network-map',{'client':'client','nodes':nodes,'links':links})
  r=update(nodes,links);assert r['nodes'][1]['wifiPassword']=='senha-teste-!'
  assert 'wifiPasswordEnc' not in r['nodes'][1]
  with s.db() as db:
   saved=s.get(db,'networkmaps','client')
   assert 'wifiPassword' not in saved['nodes'][1]
   assert s.cipher().decrypt(saved['nodes'][1]['wifiPasswordEnc'].encode()).decode()=='senha-teste-!'
   assert saved['nodes'][1]['ssid']=='Rede teste'
   assert saved['nodes'][1]['ip']=='192.168.1.1'
  # Saving the diagram without a password field preserves the existing encrypted value.
  nodes[1].pop('wifiPassword')
  new_links=[{'from':'a','to':'b','type':'Wi-Fi'}]
  r=update(nodes,new_links);assert r['nodes'][1]['wifiPassword']=='senha-teste-!'
  state=api('state');mapping=next(x for x in state['data']['networkmaps'] if x['client']=='client')
  assert mapping['links']==new_links and len(mapping['nodes'])==2
  assert mapping['nodes'][1]['wifiPassword']=='senha-teste-!' and 'wifiPasswordEnc' not in mapping['nodes'][1]
  nodes[1]['wifiPassword']=''
  assert 'wifiPassword' not in update(nodes,new_links)['nodes'][1]
  with s.db() as db:assert 'wifiPasswordEnc' not in s.get(db,'networkmaps','client')['nodes'][1]
 finally:
  srv.shutdown();srv.server_close()
print('OK: persistência de IP e SSID, senha criptografada, consulta autorizada, preservação e remoção explícita, edição de linha.')
