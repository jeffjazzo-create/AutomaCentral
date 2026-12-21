import os,tempfile,threading,json,urllib.request,http.cookiejar
with tempfile.TemporaryDirectory() as data:
 os.environ['AC_DATA']=data
 import server as s
 s.init()
 nodes=[{'id':i,'name':name,'type':'Computador','x':x,'y':40,'ip':'','connection':'','notes':'','zone':''} for i,name,x in [('a','PDV 1',30),('b','PDV 2',260),('c','Servidor',490)]]
 links=[{'from':'a','to':'b','type':'Ethernet'},{'from':'b','to':'c','type':'Wi-Fi'},{'from':'a','to':'b','type':'USB'}]
 with s.db() as db:
  s.save(db,'clients',{'id':'client','name':'Cliente teste'})
 srv=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
 threading.Thread(target=srv.serve_forever,daemon=True).start()
 try:
  opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
  def api(path,data):
   req=urllib.request.Request(f'http://127.0.0.1:{srv.server_port}/api/{path}',data=json.dumps(data).encode(),headers={'Content-Type':'application/json'})
   with opener.open(req) as r:return json.load(r)
  api('login',{'login':'central','password':'12345678'})
  api('network-map',{'client':'client','nodes':nodes,'links':links})
  api('network-map',{'client':'client','nodes':nodes,'links':[links[1]]})
  with s.db() as db:
   saved=s.get(db,'networkmaps','client')
   assert saved['nodes']==nodes
   assert saved['links']==[links[1]]
 finally:
  srv.shutdown();srv.server_close()
print('OK: API persistiu conexões restantes e preservou todos os equipamentos.')
