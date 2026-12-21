/* Consolidacao de cadastros: clientes e terminais unicos, sem inferir quantidade de licencas. */
function installedPortfolio70(clients,machines,systems,houses,versions){
 const cmap=new Map(clients.map(x=>[x.id,x])), mmap=new Map(machines.map(x=>[x.id,x])), hmap=new Map(houses.map(x=>[x.id,x])), vmap=new Map(versions.map(x=>[x.id,x]));
 const groups=new Map(), allC=new Set(), allM=new Set(), explicit=new Map();
 function group(h){
  if(!groups.has(h))groups.set(h,{id:h,label:hmap.get(h)?.name||(h?'Software house não disponível':'Sem software house'),clients:new Set(),terminals:new Set(),systems:new Map()});
  return groups.get(h);
 }
 function product(h,v){
  let g=group(h);
  if(!g.systems.has(v))g.systems.set(v,{id:v,label:vmap.get(v)?.name||(v?'Sistema não disponível':'Sem sistema definido'),clients:new Set(),terminals:new Set()});
  return g.systems.get(v);
 }
 function mapping(h,v){
  const registered=vmap.get(v);
  h=h||registered?.house||'';
  if(registered?.house&&h!==registered.house)v='';
  return [h,v||''];
 }
 function add(cid,mid,h,v){
  if(!cmap.has(cid))return;
  const g=group(h),p=product(h,v);
  g.clients.add(cid);p.clients.add(cid);allC.add(cid);
  if(mid&&mmap.get(mid)?.client===cid){g.terminals.add(mid);p.terminals.add(mid);allM.add(mid)}
 }
 for(const h of houses)group(h.id);
 for(const v of versions){const [h,p]=mapping(v.house,v.id);product(h,p)}
 // Sistema cadastrado pode existir sem terminal. Um vinculo inconsistente nao conta como terminal.
 for(const s of systems){
  const linked=mmap.get(s.machine),m=linked&&linked.client===s.client?linked:null;
  const [h,v]=mapping(s.house||vmap.get(s.version)?.house||m?.house,s.version);
  add(s.client,m?.id,h,v);
  if(m&&cmap.has(s.client)){if(!explicit.has(m.id))explicit.set(m.id,[]);explicit.get(m.id).push({h,v})}
 }
 for(const m of machines){
  const [h,v]=mapping(m.house,m.versionId),known=explicit.get(m.id)||[];
  if(!h&&!v&&known.length)continue;
  if(!v&&known.some(s=>s.h===h&&s.v))continue;
  add(m.client,m.id,h,v);
 }
 const sorter=(a,b)=>b.clients.size-a.clients.size||b.terminals.size-a.terminals.size||a.label.localeCompare(b.label,'pt-BR');
 let list=[...groups.values()].sort(sorter);
 for(const g of list)g.children=[...g.systems.values()].sort(sorter);
 return {groups:list,clients:allC,terminals:allM,withoutSystem:clients.filter(c=>!list.some(g=>g.children.some(s=>s.id&&s.clients.has(c.id))))};
}
if(typeof module!=='undefined'&&module.exports)module.exports={installedPortfolio70};
