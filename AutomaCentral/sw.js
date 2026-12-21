// Never cache sessions, API, documents, or credentials. App requires server connectivity.
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('fetch',e=>{if(e.request.method==='GET'&&e.request.mode==='navigate')e.respondWith(fetch(e.request).catch(()=>new Response('<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>AutomaCentral</title><h1>Servidor indisponível</h1><p>Conecte-se à rede da empresa e tente novamente.</p><button onclick="location.reload()">Tentar novamente</button>',{headers:{'Content-Type':'text/html; charset=utf-8'}})))});

self.addEventListener('notificationclick',e=>{e.notification.close();e.waitUntil(self.clients.matchAll({type:'window',includeUncontrolled:true}).then(async list=>{for(const c of list){if('focus'in c){await c.navigate('/?ponto=1');return c.focus()}}return self.clients.openWindow('/?ponto=1')}))});
