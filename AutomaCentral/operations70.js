/* 0.6.10: atendimento encaminhado, RMA automático e carteira instalada. */
const CLOSED70=['Resolvido','Cancelado','Finalizado em OS'];
schemas.tickets.fields.find(f=>f.key==='status').options.push('Finalizado em OS');
const badge70=badge;badge=x=>x==='Finalizado em OS'?'<span class="badge green">Finalizado em OS</span>':badge70(x);
schemas.rmas.fields.find(f=>f.key==='name').label='Protocolo interno';
schemas.rmas.fields.splice(1,0,F('reference','Referência interna'),F('supplierReference','Protocolo externo do fornecedor (opcional)'));
schemas.rmas.cols.splice(1,0,'reference');
const value70=value;
value=(k,r,key)=>k==='rmas'&&key==='reference'?esc(r.reference||r.name||'—'):value70(k,r,key);
const edit70=edit;
edit=(k,id)=>{
 let r=id?by(k,id):null;
 if(k==='tickets'&&r&&(r.status==='Finalizado em OS'||r.os)){
  let o=by('os',r.os);
  modal('Atendimento encaminhado à OS', '<p class="notice">A etapa de atendimento está encerrada. O serviço segue pela ordem vinculada.</p>'+details('tickets',r)+'<div class="row"><b>OS: '+esc(o?.number||o?.name||'Vinculada')+'</b>'+ (o?badge(o.status):'')+(o&&can('os')?'<button type="button" id="gotoOS70">Abrir ordem de serviço</button>':'')+'</div>',null);
  if($('#gotoOS70'))$('#gotoOS70').onclick=()=>{close();edit('os',o.id)};return;
 }
 if(k==='rmas'){
  if(!id&&!can(k,true))return toast('Sem permissão');
  let record=r||{date:today(),status:'Solicitado'};
  let html='<div class="formgrid"><label>Protocolo interno<input readonly value="'+esc(r?.name||'Gerado ao salvar')+'"></label><label>Referência interna<input readonly value="'+esc(r?.reference||r?.name||'Gerada ao salvar')+'"></label></div><div class="formgrid">'+schemas.rmas.fields.filter(f=>!['name','reference'].includes(f.key)).map(f=>field(f,record)).join('')+'</div>';
  modal(id?'Garantia / RMA':'Novo RMA',html,can(k,true)?async f=>{let result=await api('record',{kind:k,row:{...f,...(id?{id}: {})}});await refresh();draw();toast(result.name+' salvo')}:null);return;
 }
 edit70(k,id);
 if(k==='tickets'){let f=$('#modalform');let s=f?.elements.status;if(s)for(let o of [...s.options])if(o.value==='Finalizado em OS')o.remove()}
};
function portfolio70(){return installedPortfolio70(rows('clients'),rows('machines'),rows('systems'),rows('houses'),rows('versions'))}
function countRows70(p,limit=Infinity,detail=false){
 let gs=p.groups.slice(0,limit),n=Math.max(1,...gs.map(g=>g.clients.size));
 return '<div class="tablewrap"><table class="portfolio-table70"><thead><tr><th>Software house / sistema</th><th>Clientes únicos</th><th>Terminais únicos</th><th></th></tr></thead><tbody>'+
 gs.map(g=>'<tr class="house-row70"><td><b>'+esc(g.label)+'</b><span class="portfolio-bar70"><i style="width:'+Math.round(g.clients.size/n*100)+'%"></i></span></td><td>'+g.clients.size+'</td><td>'+g.terminals.size+'</td><td><button type="button" data-house70="'+esc(g.id)+'" data-system70="*">Clientes</button> <button type="button" data-detail70="'+esc(g.id)+'" data-detail-system70="*">Detalhar</button></td></tr>'+
 (detail?g.children.map(s=>'<tr class="system-row70"><td>'+esc(s.label)+'</td><td>'+s.clients.size+'</td><td>'+s.terminals.size+'</td><td><button type="button" data-house70="'+esc(g.id)+'" data-system70="'+esc(s.id)+'">Clientes</button> <button type="button" data-detail70="'+esc(g.id)+'" data-detail-system70="'+esc(s.id)+'">Detalhar</button></td></tr>').join(''):'')).join('')+'</tbody></table></div>';
}
let clientFilter70={name:'',cnpj:'',house:'*',system:'*'};
function toClients70(h,s){clientFilter70={name:'',cnpj:'',house:h,system:s};close();go('clients')}
function bindPortfolio70(root){root?.querySelectorAll('[data-house70]').forEach(b=>b.onclick=()=>toClients70(b.dataset.house70,b.dataset.system70));root?.querySelectorAll('[data-detail70]').forEach(b=>b.onclick=()=>portfolioDetail70(b.dataset.detail70,b.dataset.detailSystem70))}
function portfolioDetail70(h,v){
 let g=portfolio70().groups.find(x=>x.id===h),r=v==='*'?g:g?.children.find(x=>x.id===v);if(!r)return;
 let list=[...r.clients].map(id=>({c:by('clients',id),terminals:[...r.terminals].map(t=>by('machines',t)).filter(m=>m?.client===id)})).filter(x=>x.c).sort((a,b)=>String(a.c.name).localeCompare(String(b.c.name),'pt-BR'));
 modal('Carteira · '+r.label,'<p>'+r.clients.size+' cliente(s) · '+r.terminals.size+' terminal(is)</p><div class="tablewrap"><table><thead><tr><th>Cliente</th><th>CNPJ</th><th>Qtd. terminais</th><th>Terminais</th><th></th></tr></thead><tbody>'+list.map(x=>'<tr><td>'+esc(x.c.trade||x.c.name)+'</td><td>'+esc(x.c.cnpj||'—')+'</td><td>'+x.terminals.length+'</td><td>'+esc(x.terminals.map(m=>m.name||m.terminal||m.id).join(', ')||'Sem terminal vinculado')+'</td><td><button type="button" data-client70="'+esc(x.c.id)+'">Abrir</button></td></tr>').join('')+'</tbody></table></div><button type="button" id="backPortfolio70">Voltar à carteira</button>',null);
 $('#backPortfolio70').onclick=reportPortfolio70;document.querySelectorAll('[data-client70]').forEach(b=>b.onclick=()=>{close();openClient(b.dataset.client70)});
}
function reportPortfolio70(){
 let p=portfolio70();
 modal('Carteira instalada por software house e sistema','<div class="cards">'+metric('Clientes na base',rows('clients').length,'♙')+metric('Terminais cadastrados',rows('machines').length,'▣')+metric('Clientes sem sistema definido',p.withoutSystem.length,'!')+'</div><p class="muted">Clientes e terminais são contados uma vez por linha. Um mesmo cliente pode usar mais de um sistema; por isso os subtotais não são somáveis. Sistemas sem terminal contam apenas como cliente.</p>'+countRows70(p,Infinity,true),null);
 bindPortfolio70($('#modalform'));
}
function portfolioButton70(){return '<button type="button" id="portfolio70">Carteira por sistema</button>'}
function digits70(s){return String(s||'').replace(/\D/g,'')}
function customerMatches70(c,q,p,status){
 if(status&&c.status!==status&&c.access!==status)return false;
 if(q.name&&!norm([c.name,c.trade].join(' ')).includes(norm(q.name)))return false;
 if(q.cnpj&&(!digits70(q.cnpj)||!digits70(c.cnpj).includes(digits70(q.cnpj))))return false;
 if(q.system==='!')return p.withoutSystem.some(x=>x.id===c.id)&&(q.house==='*'||p.groups.some(g=>g.id===q.house&&g.clients.has(c.id)));
 if(q.house==='*'&&q.system==='*')return true;
 return p.groups.some(g=>(q.house==='*'||g.id===q.house)&&(q.system==='*'?g.clients.has(c.id):g.children.some(s=>s.id===q.system&&s.clients.has(c.id))));
}
function clientCSV70(list){let keys=['name','trade','cnpj','city','access','stage'];let q=v=>'"'+String(v??'').replace(/^[=+@-]/,"'$&").replaceAll('"','""')+'"';let blob=new Blob(['\ufeff', ['Razão social;Nome fantasia;CNPJ;Cidade;Acesso;Etapa',...list.map(c=>keys.map(k=>q(c[k])).join(';'))].join('\n')],{type:'text/csv;charset=utf-8'});let url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='clientes-filtrados.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
function clientFilters70(){
 let old=$('#search'),s=$('#filter'),listing=$('#listing');if(!old||!s||!listing)return;
 let p=portfolio70(),q=clientFilter70,host=old.closest('.filters');
 old.placeholder='Razão social ou nome fantasia';old.value=q.name;
 old.insertAdjacentHTML('afterend','<input id="cnpj70" inputmode="numeric" placeholder="CNPJ" value="'+esc(q.cnpj)+'"><select id="house70" aria-label="Software house"><option value="*">Todas as software houses</option>'+p.groups.map(g=>'<option value="'+esc(g.id)+'">'+esc(g.label)+'</option>').join('')+'</select><select id="system70" aria-label="Sistema"></select>');
 host.classList.add('client-filters70');
 let h=$('#house70'),sy=$('#system70'),cnpj=$('#cnpj70');h.value=q.house;if(h.selectedIndex<0){h.value='*';q.house='*'}
 function options(){let gs=p.groups.filter(g=>q.house==='*'||g.id===q.house);sy.innerHTML='<option value="*">Todos os sistemas</option><option value="!">Sem sistema definido</option>'+gs.flatMap(g=>g.children.filter(x=>x.id).map(x=>'<option value="'+esc(x.id)+'">'+esc(q.house==='*'?g.label+' · '+x.label:x.label)+'</option>')).join('');if(q.system===''){sy.insertAdjacentHTML('beforeend','<option value="">Sem sistema nesta software house</option>')}sy.value=q.system;if(sy.selectedIndex<0){q.system='*';sy.value='*'}}
 options();
 let exporter=host.querySelector('[data-action="csv:clients"]');if(exporter)exporter.removeAttribute('data-action');
 function run(){let list=rows('clients').filter(c=>customerMatches70(c,q,p,s.value));listing.innerHTML=table('clients',list);$('#count').textContent=list.length+' de '+rows('clients').length+' cliente(s)';bind();if(exporter)exporter.onclick=()=>clientCSV70(list)}
 old.oninput=e=>{q.name=e.target.value;run()};cnpj.oninput=e=>{q.cnpj=e.target.value;run()};h.onchange=e=>{q.house=e.target.value;q.system='*';options();run()};sy.onchange=e=>{q.system=e.target.value;run()};s.onchange=e=>{filter=e.target.value;run()};
 let clear=document.createElement('button');clear.type='button';clear.textContent='Limpar filtros';clear.onclick=()=>{Object.assign(q,{name:'',cnpj:'',house:'*',system:'*'});old.value=cnpj.value='';h.value='*';s.value='';filter='';options();run()};host.append(clear);
 $('#main .titleline .actions')?.insertAdjacentHTML('beforeend',portfolioButton70());$('#portfolio70').onclick=reportPortfolio70;
 run();
}
function overdueTicket70(t){if(CLOSED70.includes(t.status))return false;let sla=Date.parse(t.slaUntil||'');if(Number.isFinite(sla))return sla<=Date.now();return !!t.deadline&&t.deadline<new Intl.DateTimeFormat('sv-SE',{timeZone:'America/Sao_Paulo'}).format(new Date())}
const metricAgent70=agentMetrics66;
agentMetrics66=()=>{let html=metricAgent70();if(!perm('support'))return html;let count=rows('tickets').filter(overdueTicket70).length;return html.replace(/<\/div>$/,'<div class="card"><span class="metricicon">!</span><div class="label">Atendimentos com SLA vencido</div><div class="metric">'+count+'</div><div class="tiny muted">Sem resolução ou encaminhamento</div></div></div>')};
const dashboard70=dashboard;
dashboard=()=>{dashboard70();if(!perm('clients'))return;let old=[...document.querySelectorAll('#main .panel')].find(s=>s.querySelector('h2')?.textContent==='Sistemas por software house');if(!old)return;let p=portfolio70();old.outerHTML=panel('Carteira instalada', '<p class="muted">Base por software house · clientes e terminais únicos</p>'+countRows70(p,5)+'<p class="tiny muted">'+p.withoutSystem.length+' cliente(s) sem sistema definido. Totais por software house não devem ser somados.</p>',portfolioButton70());$('#portfolio70').onclick=reportPortfolio70;bindPortfolio70($('#main'))};
const draw70=draw;
draw=()=>{draw70();if(current)return;if(view==='clients')clientFilters70();if(view==='systems'||view==='houses'||view==='versions'){$('#main .titleline .actions')?.insertAdjacentHTML('beforeend',portfolioButton70());if($('#portfolio70'))$('#portfolio70').onclick=reportPortfolio70}};
