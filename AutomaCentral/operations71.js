/* Central de licenciamento e ciclos do financeiro, sem cadastros duplicados. */
menus.find(g=>g[0]==='OPERAÇÃO')[1].push(['licensing71','Central de licenciamento','⚿']);
const allow71=allowed;allowed=k=>k==='licensing71'?perm('clients'):allow71(k);
schemas.monthly.fields.push(R('system','Sistema vinculado (licenciamento)','systems'));
schemas.monthly.fields.push(R('machine','Terminal vinculado (se não houver sistema)','machines'));
schemas.contracts.fields.push(R('machine','Terminal vinculado (se não houver sistema)','machines'));
const lc71={tab:'monitor',group:'',system:'*',groupChosen:false,period:'month',query:'',items:[],loading:false};
const day71=()=>new Intl.DateTimeFormat('sv-SE',{timeZone:'America/Sao_Paulo'}).format(new Date());
const date71=d=>d?String(d).slice(0,10).split('-').reverse().join('/'):'—';
function addMonth71(d,i,end=false){let [y,m,day]=d.split('-').map(Number),v=new Date(Date.UTC(y,m-1+i,1)),last=new Date(Date.UTC(v.getUTCFullYear(),v.getUTCMonth()+1,0)).getUTCDate();v.setUTCDate(end?last:Math.min(day,last));return v.toISOString().slice(0,10)}
function range71(){let d=day71(),m=d.slice(0,7),next=addMonth71(m+'-01',1).slice(0,7);return {d,m,next}}
function period71(r,p){let {d,m,next}=range71();return p==='expired'?r.expiry<d:p==='next'?r.expiry.slice(0,7)===next:r.expiry.slice(0,7)===m}
function filter71(r){let c=by('clients',r.client)||{};return !lc71.query||norm([c.name,c.trade,c.cnpj].join(' ')).includes(norm(lc71.query))||(/^[\d.\/\s-]+$/.test(lc71.query)&&digits70(c.cnpj).includes(digits70(lc71.query))&&digits70(lc71.query).length>0)}
function button71(t,attr,val='',cl=''){return '<button type="button" class="'+cl+'" '+attr+'="'+esc(val)+'">'+esc(t)+'</button>'}
function lcOpen71(id,t){if(t==='Financeiro'&&!perm('finance'))return toast('Sem permissão financeira');openClient(id);tab=t;clientPage();rememberTab()}
function licensingPage71(){
 let host=$('#main');if(!host)return;
 let items=lc71.items,month=items.filter(r=>period71(r,'month')).length,next=items.filter(r=>period71(r,'next')).length;
 host.innerHTML=head('Central de licenciamento','Renovações de licenças e certificados', '<span class="badge blue">Este mês: '+month+'</span> <span class="badge blue">Próximo mês: '+next+'</span> '+button71('Atualizar','data-reload71'))+
 '<section class="panel"><div class="tabs license-tabs71">'+[['monitor','Monitor de vencimentos'],['bi','BI e projeções'],['rules','Regras de renovação'],['txt','Importar lote TXT']].map(([k,t])=>button71(t,'data-lctab71',k,lc71.tab===k?'active':'')).join('')+'</div><div id="lccontent71"></div></section>';
 host.querySelectorAll('[data-lctab71]').forEach(b=>b.onclick=()=>{lc71.tab=b.dataset.lctab71;licensingPage71()});host.querySelector('[data-reload71]').onclick=loadLicensing71;
 if(lc71.tab==='monitor')monitorUI71();else if(lc71.tab==='bi')bi71();else if(lc71.tab==='rules')rules71();else $('#lccontent71').innerHTML='<div class="subcard"><h3>Sincronizador Mobility por lote</h3><label>Arquivo de renovação (.txt)<input type="file" accept=".txt" disabled></label><p class="notice">Importação pendente: será habilitada após a validação do formato real do TXT da Mobility. Nenhum arquivo será processado por enquanto.</p><button disabled>Carregar e atualizar</button></div>';
}
async function loadLicensing71(){try{lc71.items=await api('licensing-monitor');if(view==='licensing71'&&!current)licensingPage71()}catch(e){err(e)}}
function reportRows71(list,full=false){
 let headers=full?['Razão','CNPJ','Contato','Telefone','Celular','Terminal','Tipo','Mensal','Último boleto','Reajuste','Pedir','Pedido','Boleto feito','Vencimento','Conferido']:['Razão / cliente','CNPJ','Tipo','Terminal','Vencimento'];
 return {headers,groups:[...new Set(list.map(r=>r.houseName+(r.systemName?' / '+r.systemName:'')))].sort((a,b)=>a.localeCompare(b,'pt-BR')).map(h=>({h,rows:list.filter(r=>r.houseName+(r.systemName?' / '+r.systemName:'')===h).map(r=>{let c=by('clients',r.client)||{},m=by('terminaltypes',r.terminalType);return full?[c.name,c.cnpj,c.contact,c.phone,c.mobile||c.cellphone||'',r.terminal,r.type==='Licença'?'Licença por '+(r.licenseScope||'Terminal'):(m?.name||r.type),r.sharedContract?'Contrato compartilhado':r.monthly===''||r.monthly==null?'':fmt(r.monthly),r.lastBoleto?date71(r.lastBoleto):'','','','','',date71(r.expiry),'']:[c.name,c.cnpj,r.type==='Licença'?'Licença por '+(r.licenseScope||'Terminal'):r.type,r.terminal,date71(r.expiry)]})}))}
}
function exportLic71(list,pdf){
 let {headers,groups}=reportRows71(list,!pdf),period={month:'Mês atual',next:'Próximo mês',expired:'Vencidas'}[lc71.period];
 let html='<h1>Monitor de vencimentos</h1><p>Filtro: '+period+' · '+list.length+' registro(s) · '+date71(day71())+'</p>'+groups.map(g=>'<h3>'+esc(g.h)+' ('+g.rows.length+')</h3><table><thead><tr>'+headers.map(h=>'<th>'+esc(h)+'</th>').join('')+'</tr></thead><tbody>'+g.rows.map(r=>'<tr>'+r.map(v=>'<td style="mso-number-format:\\@">'+esc(String(v??'').replace(/^[=+@-]/,"'$&"))+'</td>').join('')+'</tr>').join('')+'</tbody></table>').join('');
 if(pdf)return printWindow('Relatório de Prospecção de Vencimentos',html,'h3{margin-top:12px}thead{display:table-header-group}tr{break-inside:avoid}');
 let blob=new Blob(['\ufeff<html><meta charset="utf-8"><body>'+html+'</body></html>'],{type:'application/vnd.ms-excel;charset=utf-8'}),u=URL.createObjectURL(blob),a=document.createElement('a');a.href=u;a.download='Monitor_Vencimentos_'+day71()+'.xls';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)
}
function monitorUI71(){
 let host=$('#lccontent71'),items=lc71.items.filter(r=>period71(r,lc71.period));
 let groups=new Map(rows('houses').map(h=>[h.id,h.name]));for(const r of lc71.items)groups.set(r.house,r.houseName);groups.set('certificates','Certificados');
 let groupList=[...groups].sort((a,b)=>(a[0]==='certificates')-(b[0]==='certificates')||a[1].localeCompare(b[1],'pt-BR'));
 if(!groups.has(lc71.group)||!lc71.groupChosen)lc71.group=groupList.find(([g])=>items.some(r=>r.house===g))?.[0]??groupList[0]?.[0]??'';
 let scoped=items.filter(r=>r.house===lc71.group);
 let systems=new Map(rows('versions').filter(v=>v.house===lc71.group).map(v=>[v.id,v.name]));for(const r of lc71.items.filter(r=>r.house===lc71.group))if(r.system||r.type==='Licença')systems.set(r.system||'',''+(r.systemName||'Sem sistema definido'));
 if(lc71.system!=='*'&&!systems.has(lc71.system))lc71.system='*';
 let tabs=groupList.map(([g,label])=>button71(label+' · '+items.filter(r=>r.house===g).length,'data-lcgroup71',g,g===lc71.group?'active':'')).join('');
 let subtabs=lc71.group==='certificates'||!systems.size?'':'<div class="license-systemtabs72" role="tablist">'+button71('Todos os sistemas · '+scoped.length,'data-lcsystem72','*',lc71.system==='*'?'active':'')+[...systems].sort((a,b)=>a[1].localeCompare(b[1],'pt-BR')).map(([id,label])=>button71(label+' · '+scoped.filter(r=>(r.system||'')===id).length,'data-lcsystem72',id,lc71.system===id?'active':'')).join('')+'</div>';
 host.innerHTML='<div class="filters license-filters71"><input id="lcsearch71" placeholder="Filtrar por cliente ou CNPJ" value="'+esc(lc71.query)+'"><div class="actions">'+button71('Excel','data-export71','xls')+button71('PDF','data-export71','pdf')+[['expired','Vencidas'],['month','Mês atual'],['next','Próximo mês']].map(([k,t])=>button71(t,'data-period71',k,lc71.period===k?'primary':'')).join('')+'</div></div><div class="license-groups71 tabs" role="tablist">'+tabs+'</div>'+subtabs+'<div id="lclist71"></div>';
 function list(){let all=items.filter(filter71),arr=all.filter(r=>r.house===lc71.group&&(lc71.system==='*'||(r.system||'')===lc71.system));
 $('#lclist71').innerHTML='<div class="tablewrap"><table><thead><tr><th>Cliente / CNPJ</th><th>Tipo / terminal</th><th>Vencimento</th><th>Ações</th></tr></thead><tbody>'+arr.map(r=>{let c=by('clients',r.client)||{},date=r.expiry<day71()?badge('Vencido'):esc(new Date(r.expiry+'T12:00:00').toLocaleDateString('pt-BR',{weekday:'long'}));return '<tr><td><b>'+esc(c.trade||c.name)+'</b><br><small>'+esc(c.cnpj)+'</small></td><td>'+badge(r.type)+' '+badge(r.mode)+'<br>'+esc(r.terminal)+(r.systemName?' · '+esc(r.systemName):'')+(r.type==='Licença'?'<br><small class="muted">Licença por '+esc(r.licenseScope||'Terminal')+'</small>':'')+(r.cnpjMissing?'<br><small class="muted">CNPJ não cadastrado</small>':'')+(r.groupConflict?'<br><small class="muted">Chaves ou vencimentos divergentes neste CNPJ.</small>':'')+(r.sharedContract?'<br><small class="muted">Contrato compartilhado · licença individual'+(!r.licenseExpiry?' · sem vencimento próprio; exibindo boleto':'')+'</small>':'')+(r.recordConflict?'<br><small class="muted">Mais de um sistema compatível no terminal; confira os vínculos.</small>':'')+(r.linkWarning?'<br><small class="muted">'+(r.linkConflict?'Mais de um contrato vinculado; confira no financeiro':'Sem último boleto vinculado; mostra data cadastrada')+'</small>':'')+'</td><td>'+date71(r.expiry)+'<br>'+date+'</td><td>'+button71(r.type==='Certificado'?'Arquivos':r.mode==='Boleto'?'Financeiro':'Chave','data-lcact71',r.id)+'</td></tr>'}).join('')+'</tbody></table></div>'+(!arr.length?'<p class="empty">Nenhum vencimento neste filtro.</p>':'');
 host.querySelectorAll('[data-lcact71]').forEach(b=>b.onclick=()=>{let r=arr.find(x=>x.id===b.dataset.lcact71);if(r.type==='Certificado')lcOpen71(r.client,'Arquivos');else if(r.mode==='Boleto')lcOpen71(r.financeClient||r.client,'Financeiro');else key71(r)});
 host.querySelectorAll('[data-export71]').forEach(b=>b.onclick=()=>exportLic71(all,b.dataset.export71==='pdf'))}
 list();$('#lcsearch71').oninput=e=>{lc71.query=e.target.value;list()};host.querySelectorAll('[data-period71]').forEach(b=>b.onclick=()=>{lc71.period=b.dataset.period71;monitorUI71()});host.querySelectorAll('[data-lcgroup71]').forEach(b=>b.onclick=()=>{lc71.group=b.dataset.lcgroup71;lc71.groupChosen=true;lc71.system='*';monitorUI71()});host.querySelectorAll('[data-lcsystem72]').forEach(b=>b.onclick=()=>{lc71.system=b.dataset.lcsystem72;monitorUI71()});
}
function key71(r){if(r.cnpjMissing)return toast('Cadastre o CNPJ do cliente antes de renovar');if(r.recordConflict)return toast('Confira os vínculos do terminal antes de renovar');let rec=by(r.kind,r.record)||{},rule=r.rule,base=rule.base==='Vencimento anterior'&&r.licenseExpiry?r.licenseExpiry:day71(),auto=rule.term==='Fixo'?addMonth71(base,Number(rule.months),rule.endMonth):'',html='<p><b>'+esc(name('clients',r.client))+'</b> · Terminal '+esc(r.terminal)+'</p><p>Vencimento atual: '+date71(r.licenseExpiry)+'</p>'+(r.licenseScope==='CNPJ'?'<p class="notice">A nova chave e o vencimento serão salvos uma única vez na licença compartilhada deste CNPJ.</p>'+ (r.groupConflict?'<label class="row"><input type="checkbox" name="confirmGroup" required> Confirmo a substituição das chaves e vencimentos divergentes.</label>':''):'')+(r.sharedContract?'<p class="notice">A renovação altera somente esta licença. Para alterar o boleto compartilhado, use o financeiro do contrato.</p>':'')+'<label>Chave da licença (software house)<textarea name="key" required></textarea></label><label>Data de vencimento<input type="date" name="expiry" value="'+esc(auto)+'" '+(auto?'readonly':'')+' required></label>';modal('Inserir chave de licença',html,perm('clients',true)?async f=>{await api('licensing-key',{id:r.id,expected:rec.updated,...f,groupToken:r.groupToken,confirmGroup:!!f.confirmGroup});await refresh();await loadLicensing71();toast('Licença registrada')}:null);let input=$('#modalform input[name=expiry]');if(!auto&&rule.endMonth&&input)input.onchange=()=>{if(input.value)input.value=addMonth71(input.value,0,true)}}
function bi71(){
 let future=lc71.items.filter(r=>r.expiry>=day71()),months=[...new Set(future.map(r=>r.expiry.slice(0,7)))].sort(),groups=[...new Set(lc71.items.map(r=>r.houseName+(r.systemName?' / '+r.systemName:'')))].sort(),counts=months.map(m=>future.filter(r=>r.expiry.startsWith(m)).length),gcounts=groups.map(m=>lc71.items.filter(r=>r.houseName+(r.systemName?' / '+r.systemName:'')===m).length),max=Math.max(1,...counts),sum=Math.max(1,lc71.items.length),colors=['#3377e8','#149d99','#e5a233','#8b6bcc','#c6657e','#597caa','#60a66e','#9d8471'];let at=0,stops=gcounts.map((n,i)=>{let a=at;at+=n/sum*100;return colors[i%colors.length]+' '+a+'% '+at+'%'}).join(',');
 $('#lccontent71').innerHTML='<div class="license-bi71"><div class="subcard"><h3>Renovações mensais (projeção)</h3><div class="chart71">'+months.map((m,i)=>'<div class="chartcol71"><b>'+counts[i]+'</b><i style="height:'+Math.max(3,counts[i]/max*180)+'px"></i><small>'+date71(m+'-01').slice(3)+'</small></div>').join('')+'</div>'+(!months.length?'<p class="empty">Sem vencimentos futuros.</p>':'')+'</div><div class="subcard"><h3>Distribuição por sistema / software house</h3>'+(groups.length?'<div class="donut71" style="background:conic-gradient('+stops+')"><b>'+lc71.items.length+'</b></div>':'')+groups.map((g,i)=>'<div class="listitem"><span><i class="dot71" style="background:'+colors[i%colors.length]+'"></i> '+esc(g)+'</span><b>'+gcounts[i]+'</b></div>').join('')+'</div></div>'
}
let ruleSelected72='';
function rules71(){
 let list=rows('licensingrules'),write=perm('clients',true)&&perm('catalog',true),r=by('licensingrules',ruleSelected72)||{},host=$('#lccontent71');
 const opt=(v,label,selected)=>'<option value="'+esc(v)+'" '+(selected?'selected':'')+'>'+esc(label)+'</option>';
 let form='<form id="ruleform72" class="rule-editor72"><div class="rule-heading72"><h3>Configurar regra</h3>'+(r.id?button71('Nova regra','data-newrule72'):'')+'</div><div class="rule-fields72"><label>Software house<select name="house" required>'+opt('','Selecione...',!r.house)+rows('houses').map(h=>opt(h.id,h.name,h.id===r.house)).join('')+'</select></label><label>Sistema específico<select name="system"></select></label><div class="rule-pair72"><label>Modo de prazo<select name="term">'+opt('Manual','Data manual',r.term==='Manual')+opt('Fixo','Meses fixos',r.term!=='Manual')+'</select></label><label>Meses<input type="number" name="months" min="1" max="120" step="1" value="'+esc(r.months||6)+'"></label></div><label>Cálculo base<select name="base">'+opt('Vencimento anterior','Vencimento anterior',!r.base||r.base==='Vencimento anterior')+opt('Data da Renovação','Data da Renovação',r.base==='Data atual'||r.base==='Data da Renovação')+'</select></label><label class="rule-switch72"><input name="endMonth" type="checkbox" '+(r.id?r.endMonth?'checked':'':'checked')+'><span>Forçar último dia do mês</span></label><label class="rule-switch72"><input name="syncBoleto" type="checkbox" '+(r.syncBoleto?'checked':'')+'><span>Sincronizar venc. do boleto</span></label><button type="submit" class="primary rule-save72">Salvar regra</button></div></form>';
 let tableHtml='<section class="rule-list72"><div class="rule-heading72"><h3>Regras de renovação ativas</h3></div><div class="tablewrap"><table><thead><tr><th>Software house / sistema</th><th>Configuração</th><th>Modo</th><th>Ações</th></tr></thead><tbody>'+list.slice().sort((a,b)=>name('houses',a.house).localeCompare(name('houses',b.house),'pt-BR')).map(x=>'<tr><td><b>'+esc(name('houses',x.house))+'</b><br><small class="muted">'+esc(x.system?name('versions',x.system):'Todos os sistemas')+'</small></td><td>'+badge(x.term==='Fixo'?'+'+x.months+' meses':'Data manual')+'<br><small class="muted">Base: '+esc(x.base==='Data atual'?'Data da Renovação':x.base)+'</small></td><td>'+esc(x.endMonth?'Fim do mês':'Data normal')+'<br><small class="muted">'+(x.syncBoleto?'Sincroniza boleto':'')+'</small></td><td><div class="actions">'+(write?button71('Editar','data-edrule72',x.id)+button71('Excluir','data-delrule72',x.id):'')+'</div></td></tr>').join('')+'</tbody></table></div>'+(!list.length?'<p class="empty">Nenhuma regra configurada.</p>':'')+'</section>';
 host.innerHTML='<p class="notice">Configure como será calculada a próxima data ao renovar a licença.</p><div class="rule-layout72 '+(write?'':'readonly72')+'">'+(write?form:'')+tableHtml+'</div>';
 if(write){let f=$('#ruleform72'),h=f.elements.house,sys=f.elements.system;function systems(selected=''){sys.innerHTML=opt('','Todos os sistemas',!selected)+rows('versions').filter(v=>v.house===h.value).map(v=>opt(v.id,v.name,v.id===selected)).join('');sys.value=selected;if(sys.selectedIndex<0)sys.value=''}systems(r.system||'');h.onchange=()=>systems();let toggle=()=>{f.elements.months.disabled=f.elements.term.value==='Manual'};f.elements.term.onchange=toggle;toggle();f.onsubmit=async e=>{e.preventDefault();let b=f.querySelector('[type=submit]');b.disabled=true;try{let d=Object.fromEntries(new FormData(f));await api('licensing-rule',{...d,id:r.id,months:d.months||r.months||6,endMonth:!!d.endMonth,syncBoleto:!!d.syncBoleto});ruleSelected72='';await refresh();await loadLicensing71();toast('Regra salva')}catch(e){err(e)}finally{b.disabled=false}};host.querySelector('[data-newrule72]')?.addEventListener('click',()=>{ruleSelected72='';rules71()})}
 host.querySelectorAll('[data-edrule72]').forEach(b=>b.onclick=()=>{ruleSelected72=b.dataset.edrule72;rules71()});host.querySelectorAll('[data-delrule72]').forEach(b=>b.onclick=async()=>{if(!confirm('Excluir regra? Os vencimentos cadastrados não serão alterados.'))return;try{await api('licensing-rule',{id:b.dataset.delrule72,action:'delete'});if(ruleSelected72===b.dataset.delrule72)ruleSelected72='';await refresh();await loadLicensing71();toast('Regra excluída')}catch(e){err(e)}})
}
const draw71=draw;draw=()=>{if(view==='licensing71'&&!current){licensingPage71();if(!lc71.loading){lc71.loading=true;loadLicensing71().finally(()=>lc71.loading=false)}return}draw71()};
function eligible71(r){return ['Pendente','Atrasado','Aberto'].includes(r.status)&&!Number(r.paid||0)&&!['sourceKind','source','recurringId','pixPayload','pixTxid','pixIdentified','pixId','pixCode','pixTransactionId','paymentId','transactionId','bankTransaction','bankTransactionId','boletoId','boletoBarcode','barcode','digitableLine','boletoLine','boletoNumber','bankReconciled','reconciled'].some(k=>r[k])&&r.boletoStatus!=='Emitido'&&r.boletoStatus!=='Baixado'}
function plans71(cid){return ['contracts','monthly'].flatMap(k=>rows(k).filter(p=>!cid||p.client===cid).map(p=>({k,p})))}
function nextDays71(d,days){let x=new Date(d+'T12:00:00Z');x.setUTCDate(x.getUTCDate()+Number(days));return x.toISOString().slice(0,10)}
function nextFixed71(last,base){let next=addMonth71(last.slice(0,7)+'-01',1);return addMonth71(next.slice(0,7)+'-'+base.slice(8,10),0)}
function cycleForm71(k,p,action){
 let all=rows('receivables').filter(r=>r.plan===p.id&&r.client===p.client),currentRows=all.filter(r=>(r.billingCycle||'')===(p.billingCycle||'')).sort((a,b)=>Number(a.cycleIndex||a.planIndex)-Number(b.cycleIndex||b.planIndex)),renew=action==='renew',last=all.map(r=>r.date||'').sort().at(-1),start=renew&&last?(p.billingInterval==='days'?nextDays71(last,p.billingDays||30):nextFixed71(last,p.billingDate||p.date||last)):p.billingDate||p.date||day71(),qty=p.billingQuantity||p.quantity||1;
 let html='<p class="notice">'+(renew?'As parcelas anteriores serão preservadas.':'A edição não recria parcelas. Marque somente os lançamentos que deseja atualizar.')+'</p><div class="formgrid">'+[F('document','Número do documento'),N('amount','Valor mensal (R$)'),N('quantity','Quantidade contratada'),D('date','Primeiro vencimento'),S('interval','Intervalo',['monthly','days']),N('days','Intervalo em dias'),T('notes','Observações')].map(f=>field(f,{document:p.billingDocument||p.name,amount:p.billingAmount||p.amount,quantity:qty,date:start,interval:p.billingInterval||'monthly',days:p.billingDays||30,notes:p.billingNotes||p.notes})).join('')+'</div><p id="cyclelast71" class="subcard"></p>';
 if(!renew)html+='<div class="row cyclechecks71"><label class="row"><input type="checkbox" id="cycleall71"> Selecionar elegíveis</label>'+[['applyNumber','Aplicar número'],['applyValue','Aplicar valor'],['applyDates','Aplicar vencimentos']].map(([k,t])=>'<label class="row"><input type="checkbox" name="'+k+'"> '+t+'</label>').join('')+'</div><div class="tablewrap"><table><thead><tr><th></th><th>Número</th><th>Vencimento</th><th>Valor</th><th>Situação</th></tr></thead><tbody>'+currentRows.map(r=>'<tr><td><input type="checkbox" data-cycleid71="'+esc(r.id)+'" '+(eligible71(r)?'':'disabled')+'></td><td>'+esc(r.name)+'</td><td>'+date71(r.date)+'</td><td>'+fmt(r.amount)+'</td><td>'+badge(situation(r))+'</td></tr>').join('')+'</tbody></table></div><p class="muted tiny">Pagos, cancelados, parcialmente recebidos, outras origens e cobranças identificadas ficam protegidos.</p>';
 modal(renew?(all.length?'Renovar mensalidades':'Gerar mensalidades'):'Gerenciar mensalidades',html,async f=>{let selected=[...document.querySelectorAll('[data-cycleid71]:checked')].map(b=>b.dataset.cycleid71);let r=await api('billing-cycle',{...f,kind:k,id:p.id,expected:p.updated,action,selected,applyNumber:!!f.applyNumber,applyValue:!!f.applyValue,applyDates:!!f.applyDates});await refresh();draw();toast(r.count+' lançamento(s) '+(renew?'gerado(s)':'atualizado(s)'))});
 let form=$('#modalform');form.elements.interval.options[1].text='Mensal (dia fixo)';form.elements.interval.options[2].text='Personalizado em dias';form.elements.interval.options[0].disabled=true;
 form.querySelector('button[type=submit]').textContent=renew?'Gerar novos boletos':'Salvar alterações';
 function calc(){let f=form.elements,d=f.date.value,q=Number(f.quantity.value),step=Number(f.days.value),fixed=f.interval.value==='monthly';f.days.disabled=fixed;let exp='';if(d&&Number.isInteger(q)&&q>=1&&q<=120&&(fixed||step>=1&&step<=365)){if(fixed)exp=addMonth71(d,q-1);else{let t=new Date(d+'T12:00:00Z');t.setUTCDate(t.getUTCDate()+step*(q-1));exp=t.toISOString().slice(0,10)}}$('#cyclelast71').textContent='Último vencimento: '+date71(exp)+(renew?'':' · '+currentRows.length+' mensalidades existentes')}
 // Disabled days is omitted by FormData, but backend uses a default.
 form.oninput=calc;calc();if($('#cycleall71'))$('#cycleall71').onchange=e=>form.querySelectorAll('[data-cycleid71]:not(:disabled)').forEach(x=>x.checked=e.target.checked);
}
let finSel71=new Set(),finCid71='',finDetail71=new Set(),finFilters71={q:'',status:'',month:''};
function clientFin71(c){
 if(finCid71!==c.id){finCid71=c.id;finSel71.clear();finDetail71.clear();finFilters71={q:'',status:'',month:''}}
 let rr=rows('receivables').filter(r=>r.client===c.id),active=rr.filter(r=>r.status!=='Cancelado'),total=(a,f)=>a.reduce((s,r)=>s+f(r),0),plans=plans71(c.id),write=perm('finance',true),ts=$('#main .tabs');if(!ts)return;
 // Only replace finance body, preserving client navigation and existing header.
 let node=ts.nextElementSibling;while(node&& !node.classList.contains('client-prevnext')){let n=node.nextElementSibling;node.remove();node=n}
 ts.insertAdjacentHTML('afterend','<section id="clientfin71"><div class="cards">'+metric('Faturado',fmt(total(active,r=>Number(r.amount||0)+Number(r.interest||0)-Number(r.discount||0))),'◫')+metric('Recebido',fmt(total(active,r=>Number(r.paid||0))),'✓')+metric('A vencer',fmt(total(active.filter(r=>r.status!=='Pago'&&r.date>=day71()),saldo)),'◷')+metric('Em atraso',fmt(total(active.filter(r=>r.status!=='Pago'&&r.date<day71()),saldo)),'!')+'</div>'+panel('Contratos e cobranças recorrentes',contractCards72(plans,c.id),perm('clients',true)?btn('+ Novo contrato','new:contracts','primary'):'')
 +panel('Financeiro do cliente','<div class="filters"><input id="finq71" placeholder="Descrição, número ou tipo" value="'+esc(finFilters71.q)+'"><select id="finstatus71"><option value="">Todas as situações</option>'+['Pendente','Parcial','Pago','Atrasado','Cancelado'].map(t=>'<option '+(finFilters71.status===t?'selected':'')+'>'+t+'</option>').join('')+'</select><input type="month" id="finmonth71" value="'+esc(finFilters71.month)+'">'+button71('Limpar filtros','data-clearfin71')+'</div><div class="row" id="finselect71"></div><div id="fintable71"></div>',(write?btn('+ Novo lançamento','new:receivables','primary'):'')+vbtn('Carnê Pix','carne:'+c.id))+'</section>');
 let host=$('#clientfin71');
 function batch(ids,action){let count=ids.length;if(!count)return;if(action==='receive'){let amount=ids.reduce((s,id)=>s+saldo(by('receivables',id)),0);modal('Receber selecionados','<p>'+count+' lançamento(s) · Total: <b>'+fmt(amount)+'</b></p>'+field(S('method','Forma de pagamento',rows('paymentmethods').filter(m=>m.status==='Ativo').map(m=>m.name)),{})+field(R('account','Conta bancária (opcional)','bankaccounts'),{}),async f=>{await api('billing-action',{client:c.id,ids,action,...f});finSel71.clear();await refresh();draw();toast('Recebimentos registrados')});return}if(!confirm(action==='delete'?'Excluir lançamento avulso?':'Cancelar lançamento?'))return;api('billing-action',{client:c.id,ids,action}).then(async()=>{ids.forEach(id=>finSel71.delete(id));await refresh();draw();toast('Operação concluída')}).catch(err)}
 function update(){
 let list=rr.filter(r=>(!finFilters71.q||norm([r.name,r.description,r.group].join(' ')).includes(norm(finFilters71.q)))&&(!finFilters71.status||situation(r)===finFilters71.status||r.status===finFilters71.status)&&(!finFilters71.month||r.date?.startsWith(finFilters71.month))).sort((a,b)=>String(a.date).localeCompare(String(b.date)));
 let allowed=r=>!['Pago','Cancelado'].includes(r.status)&&saldo(r)>0;
 let selected=list.filter(r=>finSel71.has(r.id)&&allowed(r));$('#finselect71').innerHTML='<span>'+selected.length+' selecionado(s) · Saldo: '+fmt(total(selected,saldo))+'</span>'+(write?button71('Receber selecionados','data-batch71','',selected.length?'primary':''): '')+button71('Limpar seleção','data-clearselect71');
 if(write){let b=host.querySelector('[data-batch71]');b.disabled=!selected.length;b.onclick=()=>batch(selected.map(r=>r.id),'receive')}host.querySelector('[data-clearselect71]').onclick=()=>{finSel71.clear();update()};
 $('#fintable71').innerHTML='<div class="tablewrap"><table><thead><tr><th>'+(write?'<input type="checkbox" id="finall71" '+(list.some(allowed)&&list.filter(allowed).every(r=>finSel71.has(r.id))?'checked':'')+'>':'')+'</th><th>Número / lançamento</th><th>Vencimento</th><th>Total</th><th>Saldo</th><th>Situação</th><th>Ações</th></tr></thead><tbody>'+list.map(r=>'<tr><td>'+(write&&allowed(r)?'<input type="checkbox" data-finid71="'+esc(r.id)+'" '+(finSel71.has(r.id)?'checked':'')+'>':'')+'</td><td><b>'+esc(r.name)+'</b><br><small>'+esc(r.description||r.group)+'</small></td><td>'+date71(r.date)+'</td><td>'+fmt(Number(r.amount||0)+Number(r.interest||0)-Number(r.discount||0))+'<br><small>Pago: '+fmt(r.paid)+'</small></td><td>'+fmt(r.status==='Pago'||r.status==='Cancelado'?0:saldo(r))+'</td><td>'+badge(situation(r))+'</td><td>'+button71('Detalhes','data-findetail71',r.id)+(write&&allowed(r)?btn('Receber','settle:receivables:'+r.id):'')+(write&&eligible71(r)?button71('Cancelar','data-fincancel71',r.id):'')+(write&&user.role==='Administrador'&&eligible71(r)&&!r.plan&&!r.seriesId&&!r.contract?button71('Excluir','data-findelete71',r.id):'')+'</td></tr>'+(finDetail71.has(r.id)?'<tr><td colspan="7"><div class="details">'+[['Valor original',fmt(r.amount)],['Juros',fmt(r.interest)],['Desconto',fmt(r.discount)],['Recebido',fmt(r.paid)],['Pagamento',r.method||'—']].map(([k,v])=>'<div class="detail"><small>'+esc(k)+'</small>'+esc(v)+'</div>').join('')+'</div>'+(write&&eligible71(r)?btn('Editar lançamento','edit:receivables:'+r.id):'')+'</td></tr>':'')).join('')+'</tbody></table></div>'+(!list.length?'<p class="empty">Nenhum lançamento.</p>':'');
 host.querySelectorAll('[data-finid71]').forEach(b=>b.onchange=()=>{if(b.checked)finSel71.add(b.dataset.finid71);else finSel71.delete(b.dataset.finid71);update()});if($('#finall71'))$('#finall71').onchange=e=>{list.filter(allowed).forEach(r=>e.target.checked?finSel71.add(r.id):finSel71.delete(r.id));update()};
 host.querySelectorAll('[data-findetail71]').forEach(b=>b.onclick=()=>{let id=b.dataset.findetail71;finDetail71.has(id)?finDetail71.delete(id):finDetail71.add(id);update()});host.querySelectorAll('[data-fincancel71]').forEach(b=>b.onclick=()=>batch([b.dataset.fincancel71],'cancel'));host.querySelectorAll('[data-findelete71]').forEach(b=>b.onclick=()=>batch([b.dataset.findelete71],'delete'));bind()
 }
 $('#finq71').oninput=e=>{finFilters71.q=e.target.value;update()};$('#finstatus71').onchange=e=>{finFilters71.status=e.target.value;update()};$('#finmonth71').onchange=e=>{finFilters71.month=e.target.value;update()};host.querySelector('[data-clearfin71]').onclick=()=>{finFilters71={q:'',status:'',month:''};clientFin71(c)};
 for(let [attr,action] of [['manage','manage'],['renew','renew']])host.querySelectorAll('[data-'+attr+'71]').forEach(b=>b.onclick=()=>{let [k,id]=b.dataset[attr+'71'].split(':');cycleForm71(k,by(k,id),action)});update();
}
const cp71=clientPage;clientPage=()=>{if(tab==='Contratos')tab='Financeiro';cp71();if(current&&tab==='Financeiro'){if(perm('finance'))clientFin71(by('clients',current));else limitedFinance72(by('clients',current))}};

/* 0.6.13: a single picker for explicit systems and legacy installations on terminals. */
function cnpjScope75(r,kind){
 if(!r)return '';
 if(kind==='cnpjlicenses')return by('versions',r.system)?.licenseScope==='CNPJ'?r.id:'';
 let m=kind==='systems'?by('machines',r.machine):r;if(m?.client!==r.client)m=null;
 let version=kind==='systems'?r.version:r.versionId,house=r.house||by('versions',version)?.house||m?.house||'';
 if(kind==='systems'&&!version&&m?.versionId&&(!m.house||m.house===house)&&by('versions',m.versionId)?.house===house)version=m.versionId;
 let v=by('versions',version);if(v?.licenseScope!=='CNPJ'||v.house!==house)return '';
 let doc=String(by('clients',r.client)?.cnpj||'').toUpperCase().replace(/[^A-Z0-9]/g,'');
 return 'c:'+house+':'+version+':'+(doc.length===14?doc:'cliente-'+r.client);
}
function contractLinks73(cid,keepMachine=''){
 if(!cid)return [];
 const machines=rows('machines').filter(m=>m.client===cid),systems=rows('systems').filter(s=>s.client===cid);
 const vname=id=>by('versions',id)?.name||'',hname=id=>by('houses',id)?.name||'';
 const terminal=m=>m?.terminal||m?.name||'';
 const mapping=(s,m)=>{let version=s?.version||'',house=s?.house||by('versions',version)?.house||m?.house||'';if(!version&&(!m?.house||!house||m.house===house))version=m?.versionId||'';return {version,house}};
 const label=(s,m)=>{let {version,house}=mapping(s,m);return [hname(house),vname(version)||s?.name||s?.build||m?.version,terminal(m)].filter(Boolean).join(' · ')||'Sistema sem identificação'};
 const explicit=systems.map(s=>({key:'s:'+s.id,kind:'systems',id:s.id,label:label(s,machines.find(m=>m.id===s.machine)),installed:true}));
 const fallback=machines.filter(m=>{
  if((Array.isArray(keepMachine)?keepMachine:[keepMachine]).includes(m.id))return true;
  let mh=mapping(null,m);
  return !systems.some(s=>{if(s.machine!==m.id)return false;let sh=mapping(s,m);return (!mh.house||mh.house===sh.house)&&(!mh.version||mh.version===sh.version)});
 }).map(m=>{let installed=!!(m.house||m.versionId||m.version||m.license||m.expiry);return {key:'m:'+m.id,kind:'machines',id:m.id,label:installed?label(null,m)+' (terminal)':(terminal(m)||'Terminal sem identificação')+' (sem sistema cadastrado)',installed}});
 const doc=String(by('clients',cid)?.cnpj||'').toUpperCase().replace(/[^A-Z0-9]/g,'');
 const central=rows('cnpjlicenses').filter(x=>doc.length===14&&x.cnpj===doc&&cnpjScope75(x,'cnpjlicenses')).map(x=>({key:'l:'+x.id,kind:'cnpjlicenses',id:x.id,label:[hname(x.house),vname(x.system)||x.name].filter(Boolean).join(' · '),installed:true}));
 return [...central,...explicit,...fallback].map(x=>{let scope=cnpjScope75(by(x.kind,x.id),x.kind);return scope?{...x,scope,label:x.label+' · licença por CNPJ'}:x}).sort((a,b)=>Number(b.installed)-Number(a.installed)||Number(b.kind==='cnpjlicenses')-Number(a.kind==='cnpjlicenses')||a.label.localeCompare(b.label,'pt-BR'));
}
function contractKeys74(p){return Array.isArray(p.links)?p.links:[p.system?'s:'+p.system:'',p.machine?'m:'+p.machine:''].filter(Boolean)}
function contractLinkLabel73(p){let keys=contractKeys74(p),links=contractLinks73(p.client,keys.filter(x=>x.startsWith('m:')).map(x=>x.slice(2)));return keys.map(k=>links.find(x=>x.key===k)?.label||'Vínculo indisponível').join(' / ')}
function contractScopes74(p){let scopes=new Set(contractKeys74(p));for(let key of [...scopes])if(key.startsWith('m:')){let m=by('machines',key.slice(2));if(m&&m.client===p.client)for(let s of rows('systems'))if(s.client===p.client&&s.machine===m.id&&(!m.house||!s.house||m.house===s.house)&&(!m.versionId||!s.version||m.versionId===s.version))scopes.add('s:'+s.id)}for(let key of [...scopes]){let kind=key.startsWith('l:')?'cnpjlicenses':key.startsWith('s:')?'systems':'machines',scope=cnpjScope75(by(kind,key.slice(2)),kind);if(scope)scopes.add(scope)}return scopes}
const edit71=edit;edit=(k,id)=>{
 edit71(k,id);if(!['contracts','monthly'].includes(k))return;
 let f=$('#modalform'),c=f?.elements.client,m=f?.elements.machine,s=f?.elements.system;if(!c||!m||!s)return;
 let original=id?by(k,id)||{}:{},label=s.closest('label'),oldMachine=m.closest('label');
 let wrap=document.createElement('div');wrap.className='wide contract-links74';
 wrap.innerHTML='<strong>Sistemas e terminais vinculados</strong><p class="tiny muted">Selecione todos os sistemas cobertos pelo contrato. A cobrança será única, no valor total informado abaixo.</p><input id="contractSearch74" type="search" placeholder="Buscar software house, sistema ou terminal" aria-label="Buscar sistemas do cliente"><div class="contract-linktoolbar74"><span id="contractCount74"></span><button type="button" id="contractAll74">Selecionar sistemas</button><button type="button" id="contractClear74">Limpar</button></div><div id="contractList74" class="contract-linklist74"></div><small class="muted" id="contractLinkHint74"></small>';
 label.replaceWith(wrap);oldMachine.remove();
 let h=document.createElement('input');h.type='hidden';h.name='links';f.append(h);
 let search=$('#contractSearch74'),host=$('#contractList74'),hint=$('#contractLinkHint74'),all=$('#contractAll74'),clear=$('#contractClear74'),choices=[],selected=new Set(),previousClient=c.value;
 function sync(){h.value=JSON.stringify([...selected]);$('#contractCount74').textContent=selected.size+' selecionado(s)';clear.disabled=!selected.size;contractPricing83(f,id,[...selected],choices)}
 function overlaps(key){let scope=contractScopes74({client:c.value,links:[key]});return [...selected].some(x=>x!==key&&[...contractScopes74({client:c.value,links:[x]})].some(y=>scope.has(y)))}
 function render(){
  let found=choices.filter(x=>norm(x.label).includes(norm(search.value)));
  host.innerHTML=found.map(x=>'<label class="contract-linkitem74"><input type="checkbox" data-link74="'+esc(x.key)+'" '+(selected.has(x.key)?'checked':'')+' '+(!selected.has(x.key)&&overlaps(x.key)?'disabled':'')+'><span>'+esc(x.label)+'</span></label>').join('')||'<p class="muted tiny">Nenhum resultado.</p>';
  host.querySelectorAll('input').forEach(b=>b.onchange=()=>{if(b.checked)selected.add(b.dataset.link74);else selected.delete(b.dataset.link74);render()});
  all.disabled=!found.some(x=>x.installed&&!selected.has(x.key)&&!overlaps(x.key));sync();
 }
 function update(first=false){
  if(first)selected=new Set(contractKeys74(original));else if(c.value!==previousClient)selected.clear();
  choices=contractLinks73(c.value,[...selected].filter(x=>x.startsWith('m:')).map(x=>x.slice(2)));
  const groups=new Map();for(let x of choices)if(x.scope){if(!groups.has(x.scope))groups.set(x.scope,[]);groups.get(x.scope).push(x)}
  choices=choices.filter(x=>!x.scope||selected.has(x.key)||(!groups.get(x.scope).some(y=>selected.has(y.key))&&groups.get(x.scope)[0]===x)).map(x=>x.scope?{...x,label:x.label+' · cobre todas as instalações deste CNPJ'}:x);

  // Keep missing legacy IDs visible; operator may remove explicitly, server validates ownership.
  if(first)for(let key of selected)if(!choices.some(x=>x.key===key))choices.push({key,label:'Vínculo indisponível — remova ou corrija o cadastro',installed:false});
  let installed=choices.filter(x=>x.installed);
  if(!id&&selected.size===0&&installed.length===1)selected.add(installed[0].key);
  hint.textContent=!c.value?'Selecione um cliente para consultar os sistemas.':!installed.length?'Nenhum sistema identificado. Confira as guias Sistemas e Máquinas do cliente.':'';
  previousClient=c.value;search.value='';render();
 }
 c.addEventListener('change',()=>update());search.oninput=render;all.onclick=()=>{for(let x of choices.filter(x=>x.installed&&norm(x.label).includes(norm(search.value))))if(!overlaps(x.key))selected.add(x.key);render()};clear.onclick=()=>{selected.clear();render()};update(true);
};


/* 0.6.12: um único ponto de criação e consulta de contratos, inclusive os planos legados. */
schemas.contracts.title='Contratos';schemas.monthly.title='Contratos legados';schemas.contracts.fields.find(f=>f.key==='contractType').label='Tipo de contrato';
for(let [,items] of menus)for(let item of items)if(item[0]==='contracts')item[1]='Contratos';
function contractCards72(plans,cid){
 if(!plans.length)return '<p class="empty">Nenhum contrato cadastrado.</p>';
 let finance=perm('finance'),write=perm('finance',true);
 return plans.map(({k,p})=>{
  let rr=finance?rows('receivables').filter(r=>r.client===cid&&r.plan===p.id):[],recurring=k==='monthly'||Number(p.billingAmount||p.amount||0)>0&&Number(p.billingQuantity||p.quantity||0)>0||rr.length>0;
  let editAllowed=k==='contracts'?perm('clients',true):write;
  let billingAllowed=write&&editAllowed&&recurring&&p.status==='Ativo';
  let scopes=contractScopes74(p);let conflict=p.status==='Ativo'&&plans.some(x=>x.p.id!==p.id&&x.p.status==='Ativo'&&((norm(x.p.name).trim()&&norm(x.p.name).trim()===norm(p.name).trim())||(p.method==='Boleto'&&x.p.method==='Boleto'&&[...contractScopes74(x.p)].some(v=>scopes.has(v)))));
  let link=contractLinkLabel73(p);
  return '<div class="listitem contractrow72"><div><b>'+esc(p.name||'Contrato')+'</b> '+badge(p.status)+'<p class="tiny muted">'+esc(k==='monthly'||p.contractType==='Mensalidade'?'Assinatura mensal':p.contractType||'Contrato')+(finance&&recurring?' · '+fmt(p.billingAmount||p.amount)+' · '+esc(p.billingQuantity||p.quantity||0)+' parcelas':'')+(link?' · '+contractKeys74(p).length+' vínculo(s): '+esc(link):'')+'</p>'+(conflict?'<small class="muted">Possível duplicidade: confira o vínculo antes de renovar.</small>':'')+'</div><div class="actions">'+(editAllowed?btn('Editar contrato','edit:'+k+':'+p.id):'')+(billingAllowed&&rr.length?button71('Gerenciar mensalidades','data-manage71',k+':'+p.id):'')+(billingAllowed?button71(rr.length?'Renovar mensalidades':'Gerar mensalidades','data-renew71',k+':'+p.id,'primary'):'')+(finance&&rr.length?vbtn('Carnê Pix','carne:'+cid+':'+p.id):'')+'</div></div>'
 }).join('')
}
function limitedFinance72(c){let ts=$('#main .tabs');if(!ts)return;let el=ts.nextElementSibling;while(el&&!el.classList.contains('client-prevnext')){let n=el.nextElementSibling;el.remove();el=n}ts.insertAdjacentHTML('afterend',panel('Contratos',contractCards72(plans71(c.id).filter(x=>x.k==='contracts'),c.id),perm('clients',true)?btn('+ Novo contrato','new:contracts','primary'):'')+'<p class="muted">Lançamentos, recebimentos e valores requerem acesso ao financeiro.</p>');bind()}
function contractsIndex72(){
 let list=plans71(),host=$('#main');host.innerHTML=head('Contratos','Consulta geral · gerencie cada contrato no financeiro do cliente')+panel('Contratos cadastrados','<div class="filters"><input id="contractsearch72" placeholder="Pesquisar cliente, contrato ou sistema"></div><div id="contractlist72"></div>');
 const update=()=>{let q=norm($('#contractsearch72').value),arr=list.filter(({k,p})=>!q||norm([name('clients',p.client),p.name,p.contractType,contractLinkLabel73(p)].join(' ')).includes(q));
 $('#contractlist72').innerHTML='<div class="tablewrap"><table><thead><tr><th>Cliente</th><th>Contrato</th><th>Sistemas / terminais</th><th>Tipo</th><th>Situação</th><th>Ações</th></tr></thead><tbody>'+arr.map(({k,p})=>'<tr><td>'+esc(name('clients',p.client))+'</td><td>'+esc(p.name)+'</td><td>'+esc(contractLinkLabel73(p)||'Sem vínculo')+'</td><td>'+esc(k==='monthly'||p.contractType==='Mensalidade'?'Assinatura mensal':p.contractType||'Contrato')+'</td><td>'+badge(p.status)+'</td><td>'+button71('Abrir financeiro','data-openfin72',p.client)+'</td></tr>').join('')+'</tbody></table></div>'+(!arr.length?'<p class="empty">Nenhum contrato cadastrado.</p>':'');host.querySelectorAll('[data-openfin72]').forEach(b=>b.onclick=()=>{openClient(b.dataset.openfin72);tab='Financeiro';clientPage();rememberTab()})};$('#contractsearch72').oninput=update;update()
}
const edit72=edit;edit=(k,id)=>{edit72(k==='monthly'&&!id?'contracts':k,id);if(k==='contracts'||(k==='monthly'&&!id)){let t=$('#modalform')?.elements.contractType;if(t)for(let o of t.options)if(o.value==='Mensalidade')o.text='Assinatura mensal';let hint=$('#modalform')?.querySelector('.form-section h3');if(hint&& !id)hint.closest('.form-section')?.insertAdjacentHTML('beforebegin','<p class="muted tiny">O contrato define o serviço e a cobrança. As mensalidades são os lançamentos gerados a partir dele.</p>')}};
addBilling40=()=>{}; // ações já existem na guia Financeiro; não inserir outro botão de mensalidades.
const draw72=draw;draw=()=>{if(!current&&['contracts','monthly'].includes(view))return contractsIndex72();draw72()};
const go72=go;go=k=>go72(k==='monthly'?'contracts':k);

/* 0.6.15: configuração no cadastro da software house e numeração do contrato. */
const edit75=edit;edit=(k,id)=>{
 edit75(k,id);let f=$('#modalform');if(!f)return;
 if(k==='contracts'||(k==='monthly'&&!id)){
  let n=f.elements.name;if(n){n.readOnly=true;n.required=false;if(!id){n.value='';n.placeholder='Gerado automaticamente ao salvar'}let label=n.closest('label');if(label?.firstChild?.nodeType===3)label.firstChild.textContent='Número do contrato'}
 }
 if(k==='versions'&&f.elements.licenseScope&&!f.elements.licenseScope.value)f.elements.licenseScope.value='Terminal';
 if(k==='houses'){
  const list=rows('versions').filter(v=>v.house===id),write=can('houses',true),section=document.createElement('section');section.className='form-section';
  section.innerHTML='<h3>Sistemas e licenciamento</h3><p class="tiny muted">Defina se cada sistema possui uma licença por terminal ou uma licença compartilhada pelo CNPJ.</p>'+ (list.length?'<div class="house-scope75">'+list.map(v=>'<label><span>'+esc(v.name)+'</span><select data-scope75="'+esc(v.id)+'" '+(!write?'disabled':'')+'><option value="Terminal" '+(v.licenseScope!=='CNPJ'?'selected':'')+'>Por terminal</option><option value="CNPJ" '+(v.licenseScope==='CNPJ'?'selected':'')+'>Por CNPJ</option></select></label>').join('')+'</div>':'<p class="muted">Nenhum sistema cadastrado. Cadastre os sistemas em Tipos de versão após salvar a software house.</p>');
  f.querySelector('.modalbody').append(section);
  if(write&&list.length){let h=document.createElement('input');h.type='hidden';h.name='licenseScopes';f.append(h);function update(){h.value=JSON.stringify(Object.fromEntries([...section.querySelectorAll('[data-scope75]')].map(el=>[el.dataset.scope75,el.value])))}section.querySelectorAll('select').forEach(el=>el.onchange=update);update()}
 }
};
const value75=value;value=(k,r,key)=>k==='versions'&&key==='licenseScope'?esc(r.licenseScope==='CNPJ'?'Por CNPJ':'Por terminal'):value75(k,r,key);

/* 0.6.16: licença única por CNPJ, na ficha do cliente. */
function doc76(c){return String(c?.cnpj||'').toUpperCase().replace(/[^A-Z0-9]/g,'')}
function licenseId76(c,v){return doc76(c).length===14&&v?.licenseScope==='CNPJ'?'c:'+v.house+':'+v.id+':'+doc76(c):''}
function legacy76(id){if(!id)return {key:'',expiry:'',conflict:false,count:0};let records=['systems','machines'].flatMap(k=>rows(k).filter(r=>cnpjScope75(r,k)===id));let keys=[...new Set(records.map(x=>x.license).filter(Boolean))],dates=[...new Set(records.map(x=>x.expiry).filter(Boolean))].sort();return {key:keys.length===1?keys[0]:'',expiry:dates.length===1?dates[0]:'',earliest:dates[0]||'',conflict:keys.length>1||dates.length>1,count:records.length}}
function clientCnpjOptions76(c){let doc=doc76(c);if(doc.length!==14)return [];return rows('versions').filter(v=>v.licenseScope==='CNPJ'&&(by('cnpjlicenses',licenseId76(c,v))||legacy76(licenseId76(c,v)).count))}
function editCnpj76(cid,vid=''){
 let c=by('clients',cid);if(doc76(c).length!==14)return toast('Cadastre o CNPJ do cliente antes de cadastrar a licença.');
 let versions=rows('versions').filter(v=>v.licenseScope==='CNPJ');if(!versions.length)return toast('Configure primeiro um sistema por CNPJ na software house.');
 modal('Licença por CNPJ','<p><b>'+esc(c.name)+'</b> · '+esc(c.cnpj)+'</p><label>Sistema<select name="system" required><option value="">Selecione</option>'+versions.map(v=>'<option value="'+esc(v.id)+'" '+(v.id===vid?'selected':'')+'>'+esc(name('houses',v.house)+' · '+v.name)+'</option>').join('')+'</select></label><label>Chave de licença<textarea name="key" required></textarea></label><label>Vencimento<input name="expiry" type="date" required></label><div id="cnpjWarn76"></div>',can('clients',true)?async f=>{let old=by('cnpjlicenses',licenseId76(c,by('versions',f.system)));await api('cnpj-license',{client:cid,system:f.system,key:f.key,expiry:f.expiry,expected:old?.updated||null,confirmGroup:!!f.confirmGroup});await refresh();clientPage();toast('Licença CNPJ salva')}:null);
 let f=$('#modalform');function load(){let id=licenseId76(c,by('versions',f.elements.system.value)),old=by('cnpjlicenses',id),legacy=legacy76(id);f.elements.key.value=old?.license||legacy.key||'';f.elements.expiry.value=old?.expiry||legacy.expiry||'';$('#cnpjWarn76').innerHTML=old?'<p class="muted tiny">A licença é compartilhada por todas as instalações do sistema neste CNPJ.</p>':legacy.conflict?'<label class="row"><input type="checkbox" name="confirmGroup" required> Confirmo a centralização de chaves ou vencimentos divergentes dos cadastros antigos.</label>':'<p class="muted tiny">Cadastre uma única vez. Não é necessário criar um terminal.</p>'}f.elements.system.onchange=load;load();
}
const cp76=clientPage;clientPage=()=>{
 cp76();if(!current||tab!=='Sistemas')return;let c=by('clients',current),tabs=$('#main .tabs');if(!c||!tabs)return;
 let list=clientCnpjOptions76(c),valid=doc76(c).length===14;
 let body=!valid?'<p class="muted">Preencha o CNPJ do cliente para cadastrar licenças compartilhadas.</p>':list.length?list.map(v=>{let id=licenseId76(c,v),r=by('cnpjlicenses',id),legacy=legacy76(id),expiry=r?.expiry||legacy.expiry;return '<div class="listitem"><div><b>'+esc(name('houses',v.house)+' · '+v.name)+'</b> '+badge('Por CNPJ')+'<p class="tiny muted">'+(expiry?'Vencimento: '+date71(expiry):'Vencimento não cadastrado')+' · '+(r?'Chave centralizada':legacy.conflict?'Dados antigos divergentes':'Pendente de centralização')+'</p></div>'+(can('clients',true)?'<button type="button" data-cnpj76="'+esc(v.id)+'">'+(r?'Editar licença':'Cadastrar / centralizar')+'</button>':'')+'</div>'}).join(''):'<p class="muted">Nenhuma licença por CNPJ cadastrada.</p>';
 tabs.insertAdjacentHTML('afterend',panel('Licenças por CNPJ',body,can('clients',true)&&valid?'<button type="button" class="primary" id="newCnpj76">+ Licença CNPJ</button>':''));
 if($('#newCnpj76'))$('#newCnpj76').onclick=()=>editCnpj76(c.id);document.querySelectorAll('[data-cnpj76]').forEach(b=>b.onclick=()=>editCnpj76(c.id,b.dataset.cnpj76));
};
/* 0.6.17: consulta da licença única diretamente na ficha de instalação. */
function sharedLicense77(k,r){
 let scope=cnpjScope75(r,k);
 // A terminal without its own registered version may have the system in its linked system record.
 if(!scope&&k==='machines'&&!r.versionId&&r.id){
  let linked=rows('systems').filter(s=>s.machine===r.id&&s.client===r.client&&(!r.house||!s.house||s.house===r.house));
  let candidates=[...new Set(linked.map(s=>cnpjScope75(s,'systems')))];
  if(candidates.length===1&&candidates[0])scope=candidates[0];
 }
 if(!scope)return null;
 let central=by('cnpjlicenses',scope);
 return {scope,registered:!!central,license:central?.license||'',expiry:central?.expiry||''};
}
// Read-only inputs remain selectable/copyable, but have no name and cannot be posted.
function licenseFields77(inputs,shared,draft){
 for(let field of ['license','expiry']){
  let input=inputs[field];if(!input)continue;
  if(shared){
   if(!input.readOnly)draft[field]=input.value;
   input.readOnly=true;input.disabled=false;input.removeAttribute('name');input.value=shared[field];
   input.placeholder=field==='license'&&!shared.registered?'Chave não cadastrada no cliente':'';
   input.setAttribute('aria-readonly','true');input.classList.add('shared-license77');
  }else{
   if(input.readOnly)input.value=draft[field]??'';
   input.readOnly=false;input.disabled=false;input.name=field;input.placeholder='';
   input.removeAttribute('aria-readonly');input.classList.remove('shared-license77');
  }
 }
}
const edit76=edit;edit=(k,id)=>{
 edit76(k,id);if(!['machines','systems'].includes(k))return;let f=$('#modalform');if(!f)return;
 const inputs={license:f.elements.license,expiry:f.elements.expiry},draft={};
 function update(){
  let v=Object.fromEntries(new FormData(f)),old=id?by(k,id)||{}:{},shared=sharedLicense77(k,{...old,...v});
  licenseFields77(inputs,shared,draft);
  let msg=$('#scopeHint76');if(!msg){msg=document.createElement('p');msg.id='scopeHint76';msg.className='notice';let host=inputs.license?.closest('.form-section');if(host)host.prepend(msg);else inputs.license?.closest('label')?.before(msg)}
  msg.hidden=!shared;msg.style.display=shared?'':'none';
  msg.textContent=shared?(shared.registered?'Licença por CNPJ · somente consulta. Para alterar, acesse Sistemas na ficha do cliente.':'Licença por CNPJ ainda não cadastrada. Acesse Sistemas na ficha do cliente.'):'';
 }
 f.addEventListener('change',update);update();
};
const terminal76=terminal;terminal=m=>{let shared=sharedLicense77('machines',m);if(!shared)return terminal76(m);return terminal76({...m,expiry:shared.expiry||'Licença por CNPJ pendente'}).replace('Licença <b>','Licença CNPJ <b>')};
const value76=value;value=(k,r,key)=>{if(['systems','machines'].includes(k)&&['license','expiry'].includes(key)){let shared=sharedLicense77(k,r);if(shared){return key==='expiry'?esc(shared.expiry||'Pendente · CNPJ'):esc(shared.license||'Não cadastrada · CNPJ')}}return value76(k,r,key)};
function licenseExpiries76(){
 let scopes=new Map(),out=[],central=rows('cnpjlicenses').filter(r=>cnpjScope75(r,'cnpjlicenses'));
 for(let r of central)scopes.set(r.id,r.expiry);
 for(let k of ['machines','systems'])for(let r of rows(k)){let scope=cnpjScope75(r,k);if(scope){if(!scopes.has(scope))scopes.set(scope,legacy76(scope).earliest)}else if(k==='machines'&&r.expiry)out.push({expiry:r.expiry})}
 return [...out,...[...scopes.values()].map(expiry=>({expiry}))];
}

// 0.6.21: venda comercial independente da frente de caixa, com o mesmo livro de vendas.
schemas.salesdesk={title:'Vendas',area:'commercial',fields:[],cols:[]};
const group81=menus.find(g=>g[0]==='COMERCIAL')[1];
group81.splice(group81.findIndex(x=>x[0]==='sales'),0,['salesdesk','Vendas','▤']);
group81.find(x=>x[0]==='sales')[1]='PDV / Frente de caixa';
function lotOptions81(product,selected='',warehouse=''){
 let list=rows('stocklots').filter(x=>x.product===product&&(!warehouse||(x.warehouse||'principal')===warehouse||x.id===selected)&&(Number(x.quantity)>0||x.id===selected)).sort((a,b)=>String(a.entryDate).localeCompare(String(b.entryDate)));
 return '<option value="">FIFO automático</option>'+list.map(l=>'<option value="'+esc(l.id)+'" '+(selected===l.id?'selected':'')+'>'+esc((l.serial?'Série '+l.serial:'Lote '+l.lot)+' · '+l.entryDate+' · '+l.quantity+(warehouse&&(l.warehouse||'principal')!==warehouse?' · outro depósito':''))+'</option>').join('')
}
async function importOrder81(id){let r=await api('convert-order',{id});await refresh();go('salesdesk');commercialEdit50('sales',r.id)}
function importSale81(){
 let list=rows('orders').filter(r=>!r.sale&&r.status!=='Cancelado'&&r.itemRows?.length);
 modal('Importar pedido de venda','<p>Os itens, cliente, desconto e observações serão copiados. O estoque será baixado somente na finalização.</p><input id="orderSearch81" placeholder="Buscar pedido ou cliente"><div id="orderList81"></div>',null);
 function show(){let q=norm($('#orderSearch81').value);$('#orderList81').innerHTML=list.filter(r=>norm(r.name+' '+name('clients',r.client)).includes(q)).map(r=>'<div class="listitem"><div><b>'+esc(r.name)+'</b><p>'+esc(name('clients',r.client))+' · '+fmt(r.amount)+'</p></div><button type="button" data-import81="'+esc(r.id)+'">Importar</button></div>').join('')||'<p class="muted">Nenhum pedido disponível.</p>';document.querySelectorAll('[data-import81]').forEach(b=>b.onclick=async()=>{b.disabled=true;try{await importOrder81(b.dataset.import81)}catch(e){err(e);b.disabled=false}})}
 $('#orderSearch81').oninput=show;show()
}
function salesPage81(){
 let writable=perm('commercial',true),canPost=writable&&perm('stock',true)&&perm('finance',true);
 $('#main').innerHTML=head('Vendas','Vendas comerciais e pedidos importados. A baixa de estoque e a cobrança ocorrem ao finalizar.',writable?'<button id="importSale81">Importar pedido</button><button id="newSale81" class="primary">+ Nova venda</button>':'')+panel('Filtros','<div class="formgrid"><label>Venda, pedido ou cliente<input id="searchSale81"></label><label>Situação<select id="statusSale81"><option value="">Todas</option><option>Pendente</option><option>Concluído</option><option>Cancelado</option></select></label></div>')+panel('Vendas registradas','<div id="salesList81"></div>');
 if(writable){$('#importSale81').onclick=importSale81;$('#newSale81').onclick=()=>commercialEdit50('sales')}
 function show(){
  let q=norm($('#searchSale81').value),status=$('#statusSale81').value;
  let list=rows('sales').filter(r=>(!status||(r.posted?'Concluído':r.status)===status)&&norm(r.name+' '+name('clients',r.client)+' '+(r.order?name('orders',r.order):'')).includes(q));
  $('#salesList81').innerHTML='<div class="tablewrap"><table><thead><tr><th>Venda</th><th>Cliente</th><th>Pedido vinculado</th><th>Data</th><th>Total</th><th>Situação</th><th>Ações</th></tr></thead><tbody>'+list.map(r=>'<tr><td>'+esc(r.number||r.name)+'</td><td>'+esc(r.client?name('clients',r.client):'Avulsa')+'</td><td>'+esc(r.order?name('orders',r.order):'—')+'</td><td>'+esc(r.date)+'</td><td>'+fmt(r.amount)+'</td><td>'+badge(r.posted?'Concluído':r.status)+'</td><td><button type="button" data-saleedit81="'+esc(r.id)+'">'+(r.posted?'Ver':'Editar')+'</button>'+(canPost&&!r.posted&&r.status!=='Cancelado'?'<button type="button" class="primary" data-salepost81="'+esc(r.id)+'">Finalizar</button>':'')+(r.posted?'<button type="button" data-saleprint81="'+esc(r.id)+'">Imprimir</button>':'')+'</td></tr>').join('')+'</tbody></table></div>'+(list.length?'':'<p class="muted">Nenhuma venda encontrada.</p>');
  document.querySelectorAll('[data-saleedit81]').forEach(b=>b.onclick=()=>commercialEdit50('sales',b.dataset.saleedit81));
  document.querySelectorAll('[data-salepost81]').forEach(b=>b.onclick=()=>pdvFinalize64(by('sales',b.dataset.salepost81)));
  document.querySelectorAll('[data-saleprint81]').forEach(b=>b.onclick=()=>receipt64(by('sales',b.dataset.saleprint81)))
 }
 $('#searchSale81').oninput=show;$('#statusSale81').onchange=show;show()
}
const draw81=draw;draw=()=>{if(!current&&view==='salesdesk')return salesPage81();draw81()};
function equipment81(r){return r.equipmentRows?.length?r.equipmentRows:r.equipment?[{name:r.equipment,serial:r.serial,defect:r.description}]:[]}
function equipmentLabels81(id){
 let r=by('os',id),eq=r?equipment81(r):[];if(!eq.length)return toast('Cadastre e salve os equipamentos primeiro.');
 modal('Etiquetas de equipamentos · '+(r.number||r.name),'<p>Uma etiqueta por página. Escolha as cópias por equipamento e imprima em tamanho real (100%).</p><div class="formgrid"><label>Tamanho<select name="size"><option value="60x40">60 × 40 mm</option><option value="80x50">80 × 50 mm</option></select></label><label>Endereço da Central para QR Code<input name="base" value="'+esc(location.origin)+'" required></label></div><p class="muted tiny">Para leitura em outro dispositivo, informe o endereço HTTPS/IP acessível pela rede; localhost não abre a Central no celular. O QR exige login e permissão de OS.</p><div class="tablewrap"><table><thead><tr><th>Equipamento</th><th>Série</th><th>Cópias</th></tr></thead><tbody>'+eq.map((x,i)=>'<tr><td>'+esc(x.name)+'</td><td>'+esc(x.serial||'—')+'</td><td><input type="number" name="copies'+i+'" min="0" max="50" step="1" value="1" required></td></tr>').join('')+'</tbody></table></div>',async f=>{
 let copies=eq.map((_,i)=>Number(f['copies'+i])),total=copies.reduce((a,b)=>a+b,0);if(total<1||total>200||copies.some(n=>!Number.isInteger(n)||n<0||n>50))throw Error('Informe de 1 a 200 etiquetas, até 50 por equipamento.');
 let base=new URL(f.base);if(!['http:','https:'].includes(base.protocol)||base.username||base.password||base.pathname!=='/'||base.search||base.hash)throw Error('Informe somente o endereço da Central.');
 let q=new URLSearchParams({id,size:f.size,base:base.origin,copies:JSON.stringify(copies)});let w=window.open('/api/os-equipment-labels?'+q,'_blank');if(!w)throw Error('Permita a abertura do PDF.')
 });$('#modalform button[type=submit]').textContent='Gerar PDF'
}
const table81=table;table=(k,list,extra=true)=>{let h=table81(k,list,extra);if(k==='os'&&extra)for(let r of list.filter(x=>equipment81(x).length)){let i=h.indexOf('data-action="edit:os:'+r.id+'"');if(i<0)continue;let end=h.indexOf('</button>',i)+9;h=h.slice(0,end)+'<button type="button" data-oslabel81="'+esc(r.id)+'">Etiquetas</button>'+h.slice(end)}return h};
const bind81=bind;bind=()=>{bind81();document.querySelectorAll('[data-oslabel81]').forEach(b=>b.onclick=()=>equipmentLabels81(b.dataset.oslabel81))};
const edit81=edit;edit=(k,id)=>{edit81(k,id);if(k==='os'&&id&&by('os',id)&&equipment81(by('os',id)).length&&$('#modalform .modalfooter')){let b=document.createElement('button');b.type='button';b.textContent='Etiquetas dos equipamentos';b.onclick=()=>{if(confirm('As etiquetas usam os dados já salvos. Se houver alterações não salvas, salve antes de gerar. Continuar?'))equipmentLabels81(id)};$('#modalform .modalfooter').prepend(b)}};
const render81=render;render=()=>{let id=new URLSearchParams(location.search).get('os');if(user&&id){if(perm('support')&&by('os',id)){view='os';current=null;render81();let u=new URL(location.href);u.searchParams.delete('os');history.replaceState(null,'',u);edit('os',id);return}let u=new URL(location.href);u.searchParams.delete('os');history.replaceState(null,'',u);render81();toast('OS não encontrada ou acesso não autorizado.');return}render81()};

// Version price calculator. Each selected license is billed once; CNPJ choices are already grouped.
function versionForPrice83(key){
 let kind=key.startsWith('l:')?'cnpjlicenses':key.startsWith('s:')?'systems':'machines',r=by(kind,key.slice(2));
 if(!r)return null;
 if(kind==='cnpjlicenses')return by('versions',r.system);
 if(kind==='machines')return by('versions',r.versionId);
 let m=by('machines',r.machine);if(m?.client!==r.client)m=null;let h=r.house||by('versions',r.version)?.house||m?.house||'',v=r.version||((!m?.house||m.house===h)&&by('versions',m?.versionId)?.house===h&&m?.versionId)||'';
 return by('versions',v);
}
function contractPricing83(f,id,keys,choices){
 let type=f.elements.contractType,amount=f.elements.amount;if(!type||!amount)return;
 let state=f._pricing83;
 if(!state){
  let host=document.createElement('section');host.className='form-section';host.id='contractPricing83';amount.closest('.form-section')?.before(host);
  let hidden=document.createElement('input');hidden.type='hidden';hidden.name='licensePrices';hidden.disabled=true;f.append(hidden);
  state=f._pricing83={host,hidden,active:!id,values:new Map(),original:amount.value,key:'',manual:amount.value};
  type.addEventListener('change',()=>contractPricing83(f,id,state.keys,state.choices));
 }
 state.keys=keys;state.choices=choices;
 let seen=new Set(),units=keys.filter(key=>{let x=choices.find(x=>x.key===key),scope=x?.scope||key;if(seen.has(scope))return false;seen.add(scope);return true}).map(key=>({key,version:versionForPrice83(key),label:choices.find(x=>x.key===key)?.label||key}));
 let configured=units.some(u=>['Fixo','Alterável'].includes(u.version?.priceMode)),enabled=type.value==='Licença'&&units.length>0&&(configured||!!by('contracts',id)?.licensePrices?.length||state.active&&!!id);
 state.host.hidden=!enabled;state.hidden.disabled=true;
 if(!enabled){if(amount.readOnly){amount.readOnly=false;amount.value=state.manual}return}
 if(id&&!state.active){state.host.innerHTML='<h3>Valor das licenças</h3><p class="muted">O valor existente será mantido até você recalcular. Parcelas já lançadas não serão alteradas automaticamente.</p><button type="button" id="priceRecalc83">Calcular pelos valores atuais</button>';state.host.querySelector('button').onclick=()=>{state.active=true;contractPricing83(f,id,state.keys,state.choices)};return}
 if(!amount.readOnly)state.manual=amount.value;
 amount.readOnly=true;state.hidden.disabled=false;
 state.host.innerHTML='<h3>Composição do valor mensal</h3>'+units.map(u=>{
  let fixed=u.version?.priceMode==='Fixo',v=fixed?u.version.licensePrice:state.values.get(u.key)??u.version?.licensePrice??'';
  return '<label class="license-price83"><span>'+esc(u.label)+' <small class="muted">· '+(fixed?'Fixo':'Alterável')+'</small></span><input data-price83="'+esc(u.key)+'" type="number" step="0.01" min="0" required value="'+esc(v)+'" '+(fixed?'readonly':'')+'></label>';
 }).join('')+'<p id="priceSum83" class="muted"></p>';
 function total(){
  let prices={},sum=0,complete=true;
  state.host.querySelectorAll('[data-price83]').forEach(el=>{let v=el.value;state.values.set(el.dataset.price83,v);prices[el.dataset.price83]=v;if(v===''||!Number.isFinite(Number(v))||Number(v)<0)complete=false;else sum+=Math.round(Number(v)*100)});
  state.hidden.value=JSON.stringify(prices);amount.value=complete?(sum/100).toFixed(2):'';state.host.querySelector('#priceSum83').textContent=complete?'Valor mensal total: '+fmt(sum/100):'Informe o valor de todas as licenças.';
 }
 state.host.querySelectorAll('[data-price83]').forEach(el=>el.oninput=total);total();
}

// 0.6.25 — operações explícitas de cancelamento/exclusão e impressão da OS.
function serviceButtons85(k,r){if(!r||!can(k,true))return '';let canceled=r.status===(k==='os'?'Cancelado':'Cancelada');if(k==='os'&&(r.posted||r.signature))return '';return (!canceled?'<button type="button" class="danger" data-service85="cancel:'+k+':'+esc(r.id)+'">Cancelar '+(k==='os'?'OS':'visita')+'</button>':'')+(user?.role==='Administrador'?'<button type="button" class="danger" data-service85="delete:'+k+':'+esc(r.id)+'">Excluir</button>':'')}
const serviceTable85=table;table=(k,list,extra=true)=>{let h=serviceTable85(k,list,extra);if(extra&&['os','visits'].includes(k))for(let r of list){let i=h.indexOf('data-action="edit:'+k+':'+r.id+'"');if(i<0)continue;let end=h.indexOf('</button>',i)+9;h=h.slice(0,end)+serviceButtons85(k,r)+h.slice(end)}return h};
const serviceEdit85=edit;edit=(k,id)=>{let r=id&&by(k,id);if(['os','visits'].includes(k)&&r?.status===(k==='os'?'Cancelado':'Cancelada'))modal('Registro cancelado',details(k,r)+(k==='os'?lineTable50(r.itemRows||[]):''),null);else serviceEdit85(k,id);if(!['os','visits'].includes(k))return;let f=$('#modalform'),footer=f?.querySelector('.modalfooter');if(!footer)return;if(r){footer.insertAdjacentHTML('afterbegin',serviceButtons85(k,r)+(k==='os'?'<button type="button" id="printSaved85">Imprimir OS</button>':''));if(k==='os')$('#printSaved85').onclick=()=>{if(!f.querySelector('[type=submit]')||confirm('Imprimir os dados salvos? Para incluir alterações, use Salvar e imprimir.'))printOS(id)}}if(k==='os'){if(r&&!$('#osChecks87'))f.querySelector('.modalbody').insertAdjacentHTML('beforeend',osChecklistSection87(id,false));f.querySelectorAll('[data-opencheck87]').forEach(b=>{b.disabled=false;b.onclick=()=>{if(!f.querySelector('[type=submit]')||confirm('Abrir checklist? Salve antes as alterações da OS que deseja manter.'))edit('fieldruns',b.dataset.opencheck87)}})}let status=f.elements.status;if(status)for(let o of [...status.options])if(['Cancelado','Cancelada'].includes(o.value))o.remove();bind()};
const serviceBind85=bind;bind=()=>{serviceBind85();document.querySelectorAll('[data-service85]').forEach(b=>b.onclick=async()=>{let [action,k,id]=b.dataset.service85.split(':'),label=k==='os'?'a OS':'a visita';if(!confirm(action==='delete'?'Excluir '+label+' definitivamente? Esta ação não pode ser desfeita.':'Cancelar '+label+'? O registro será preservado no histórico.'))return;try{b.disabled=true;await api('service-action',{kind:k,id,action});await refresh();close();draw();toast(action==='delete'?'Registro excluído':'Registro cancelado')}catch(e){err(e)}finally{b.disabled=false}})};

// 0.6.28 — grade agrupada, extração fiscal e Kanban de clientes.
const clientStages88=['A fazer','Em andamento','Aguardando revisão','Concluído','Parado'];
schemas.tasks.title='Pendências softwarehouses';
menus.flatMap(g=>g[1]).find(x=>x[0]==='tasks')[1]='Pendências softwarehouses';
schemas.clienttasks={title:'Pendências clientes',one:'pendência do cliente',area:'support',cols:['name','client','status','deadline'],fields:[]};
schemas.xmlproducts={title:'Produtos dos XMLs fiscais',one:'importação XML',area:'stock',cols:[],fields:[]};
menus.find(g=>g[0]==='OPERAÇÃO')[1].push(['clienttasks','Pendências clientes','☷']);
menus.find(g=>g[0]==='ESTOQUE')[1].push(['xmlproducts','Extrair produtos XML','▧']);

function productGroups88(list){let groups=new Map();for(let r of list){let dept=String(r.department||'Sem departamento'),cat=String(r.category||'Sem grupo'),key=JSON.stringify([dept,cat]);if(!groups.has(key))groups.set(key,{dept,cat,items:[]});groups.get(key).items.push(r)}return [...groups.values()].sort((a,b)=>a.dept.localeCompare(b.dept,'pt-BR')||a.cat.localeCompare(b.cat,'pt-BR')).map(g=>({...g,items:g.items.sort((a,b)=>String(a.name||'').localeCompare(String(b.name||''),'pt-BR'))}))}
function stockBlock88(r){return r.serialControl==='Sim'||rows('stocklots').some(x=>x.product===r.id&&Number(x.quantity)>0)||rows('warehousebalances').some(x=>x.product===r.id&&Number(x.quantity)!==0)}
function stockCell88(r){let qty=String(r.quantity||0);if(!can('products',true))return esc(qty);if(stockBlock88(r))return '<span>'+esc(qty)+'</span><div class="muted tiny">Ajuste por lote/série ou depósito</div>';return '<div class="row" style="flex-wrap:nowrap"><input type="number" min="0" max="10000000" step="any" value="'+esc(qty)+'" data-qty88="'+esc(r.id)+'" data-expected="'+esc(qty)+'" aria-label="Quantidade de '+esc(r.name)+'" style="width:110px"><button type="button" data-saveqty88="'+esc(r.id)+'" disabled>Salvar</button></div>'}
function groupedProducts88(){let opts=(kind,v)=>'<option value="">Todos</option>'+[...new Set([...rows(kind).map(x=>x.name),...rows('products').map(x=>x[kind==='productcategories'?'category':'department']).filter(Boolean)])].sort((a,b)=>a.localeCompare(b,'pt-BR')).map(x=>'<option '+(x===v?'selected':'')+'>'+esc(x)+'</option>').join('');$('#main').innerHTML=head('Produtos','Cadastro e consulta por departamento e grupo',can('products',true)?btn('+ Novo produto','new:products','primary'):'')+panel('Filtros','<div class="formgrid"><label>Departamento<select id="pdep65">'+opts('productdepartments',pf65.department)+'</select></label><label>Grupo / categoria<select id="pcat65">'+opts('productcategories',pf65.category)+'</select></label><label>Produto<input id="pname65" value="'+esc(pf65.name)+'"></label><label>Código interno / EAN<input id="psku65" value="'+esc(pf65.sku)+'"></label><label>Referência<input id="pref65" value="'+esc(pf65.reference)+'"></label></div>')+panel('Produtos','<div id="plist65"></div>',btn('Exportar CSV','csv:products'));
 function run(){pf65={department:$('#pdep65').value,category:$('#pcat65').value,name:$('#pname65').value,sku:$('#psku65').value,reference:$('#pref65').value};let rs=rows('products').filter(x=>x.type!=='Serviço'&&(!pf65.department||x.department===pf65.department)&&(!pf65.category||x.category===pf65.category)&&norm(x.name).includes(norm(pf65.name))&&norm(x.sku+' '+x.barcode).includes(norm(pf65.sku))&&norm(x.reference).includes(norm(pf65.reference))),groups=productGroups88(rs);$('#plist65').innerHTML='<p class="muted">'+rs.length+' produto(s) · '+groups.length+' grupo(s)</p>'+(rs.length?'<div class="tablewrap"><table><thead><tr><th>Produto</th><th>Código / SKU</th><th>Preço</th><th>Quantidade</th><th>Mínimo</th><th>Ações</th></tr></thead><tbody>'+groups.map(g=>'<tr><th colspan="6" style="text-align:left;background:var(--bg);color:var(--text)">'+esc(g.dept)+' / '+esc(g.cat)+' · '+g.items.length+'</th></tr>'+g.items.map(r=>'<tr><td>'+esc(r.name)+'</td><td>'+esc(r.sku||'')+'</td><td>'+fmt(r.price)+'</td><td>'+stockCell88(r)+'</td><td>'+esc(r.minimum||0)+'</td><td>'+btn('Editar','edit:products:'+r.id)+'</td></tr>').join('')).join('')+'</tbody></table></div>':'<p>Nenhum produto encontrado.</p>');bind();$('#plist65').querySelectorAll('[data-saveqty88]').forEach(b=>{let id=b.dataset.saveqty88,input=b.parentElement.querySelector('[data-qty88]');input.oninput=()=>b.disabled=input.value===''||!input.checkValidity()||Number(input.value)===Number(input.dataset.expected);input.onkeydown=e=>{if(e.key==='Enter'&&!b.disabled){e.preventDefault();b.click()}};b.onclick=async()=>{if(!input.reportValidity()||input.value==='')return;if(!confirm('Alterar o saldo de '+input.dataset.expected+' para '+input.value+'? Será registrada uma movimentação de ajuste.'))return;b.disabled=true;input.disabled=true;try{let r=await api('grid-stock',{id,expected:input.dataset.expected,quantity:input.value});input.dataset.expected=String(r.quantity);input.value=String(r.quantity);await refresh();toast('Quantidade ajustada')}catch(e){err(e)}finally{input.disabled=false;input.oninput()}}})}
 $('#main .formgrid').oninput=run;run()
}

function xmlProducts88(){let payload=null;$('#main').innerHTML=head('Extrair produtos dos XMLs','NF-e e NFC-e · exportação para Excel sem movimentar o estoque')+panel('Selecionar arquivos','<label>Arquivos XML (até 200)<input id="xmlFiles88" type="file" accept=".xml,text/xml,application/xml" multiple></label><p class="muted">Limite de 5 MB por arquivo e 20 MB no conjunto. Itens idênticos do mesmo emitente são agrupados; divergências são preservadas.</p><div class="row"><button type="button" id="xmlPreview88" class="primary">Importar e visualizar</button><button type="button" id="xmlExport88" disabled>Exportar Excel (.xlsx)</button></div><p id="xmlStatus88" role="status"></p>')+panel('Prévia dos produtos','<div id="xmlTable88" class="tablewrap"><p class="muted">Selecione os XMLs para extrair os dados.</p></div>');let files=$('#xmlFiles88'),load=$('#xmlPreview88'),exp=$('#xmlExport88'),status=$('#xmlStatus88'),grid=$('#xmlTable88');
 files.onchange=()=>{payload=null;exp.disabled=true;grid.innerHTML='<p class="muted">Clique em Importar e visualizar.</p>';status.textContent=''};
 load.onclick=async()=>{try{let fs=[...files.files];if(!fs.length||fs.length>200||fs.some(f=>f.size>5e6)||fs.reduce((n,f)=>n+f.size,0)>20e6)throw Error('Selecione de 1 a 200 XMLs; máximo de 5 MB por arquivo e 20 MB no total.');load.disabled=files.disabled=true;exp.disabled=true;status.textContent='Lendo XMLs...';let p=await Promise.all(fs.map(async f=>({name:f.name,data:await file64_60(f)})));let r=await api('xml-products',{action:'preview',files:p});payload=p;status.textContent=r.files+' XML(s) · '+r.total+' itens · '+r.unique+' registros exportáveis'+(r.conflicts?' · '+r.conflicts+' código(s) com divergências':'');grid.innerHTML='<table><thead><tr>'+r.headers.map(h=>'<th>'+esc(h)+'</th>').join('')+'</tr></thead><tbody>'+r.rows.map(x=>'<tr>'+x.map(v=>'<td>'+esc(v??'')+'</td>').join('')+'</tr>').join('')+'</tbody></table>'+(r.unique>100?'<p>Prévia dos primeiros 100; Excel contém todos os registros.</p>':'');exp.disabled=false}catch(e){payload=null;err(e);status.textContent=e.message}finally{load.disabled=files.disabled=false}};
 exp.onclick=async()=>{if(!payload)return;exp.disabled=load.disabled=files.disabled=true;try{let r=await fetch('/api/xml-products',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'export',files:payload})});if(!r.ok){let e=await r.json();throw Error(e.error||'Não foi possível exportar')}let url=URL.createObjectURL(await r.blob()),a=document.createElement('a');a.href=url;a.download='produtos-xml.xlsx';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);toast('Planilha exportada')}catch(e){err(e)}finally{exp.disabled=load.disabled=files.disabled=false}}
}
function clientTaskName88(r){return r.client?name('clients',r.client):r.clientName||'Cliente avulso'}
function clientTaskCard88(r){let ls=r.checklistRows||[],done=ls.filter(x=>x.done).length,latest=(r.updates||[]).at(-1);return '<article class="task" draggable="'+can('clienttasks',true)+'" data-clienttask88="'+esc(r.id)+'"><b>'+esc(r.name)+'</b><p>'+esc(clientTaskName88(r))+'</p><p class="muted tiny">Início: '+esc(date71(r.startDate))+' · Entrega: '+esc(date71(r.deadline))+'</p>'+(ls.length?'<p class="tiny">Checklist: '+done+'/'+ls.length+'</p>':'')+(latest?'<p class="muted tiny">'+esc(latest.text.slice(0,150))+'</p>':'')+'</article>'}
function clientKanban88(){let list=rows('clienttasks');$('#main').innerHTML=head('Pendências clientes','Acompanhe as tarefas e prazos de cada cliente',can('clienttasks',true)?btn('+ Nova pendência','new:clienttasks','primary'):'')+'<div class="filters"><input id="clientPendingSearch88" placeholder="Buscar pelo cliente ou descrição"></div><div id="clientKanban88"></div>';function show(){let q=norm($('#clientPendingSearch88').value),rs=list.filter(r=>norm([r.name,clientTaskName88(r),r.description].join(' ')).includes(q));$('#clientKanban88').innerHTML='<div class="kanban">'+clientStages88.map(s=>{let lane=rs.filter(r=>r.status===s);return '<div class="lane" data-clientlane88="'+esc(s)+'"><h3>'+esc(s)+' · '+lane.length+'</h3>'+lane.map(clientTaskCard88).join('')+'</div>'}).join('')+'</div>';document.querySelectorAll('[data-clienttask88]').forEach(e=>{e.onclick=()=>edit('clienttasks',e.dataset.clienttask88);e.ondragstart=ev=>ev.dataTransfer.setData('text/plain',e.dataset.clienttask88)});if(can('clienttasks',true))document.querySelectorAll('[data-clientlane88]').forEach(el=>{el.ondragover=e=>e.preventDefault();el.ondrop=async e=>{e.preventDefault();let r=by('clienttasks',e.dataTransfer.getData('text/plain'));if(!r||r.status===el.dataset.clientlane88)return;try{await api('record',{kind:'clienttasks',row:{id:r.id,status:el.dataset.clientlane88}});await refresh();draw()}catch(x){err(x)}}})}$('#clientPendingSearch88').oninput=show;show();bind()}
function editClientTask88(id){let old=id?by('clienttasks',id):null,r={name:'',client:current||'',clientName:'',status:'A fazer',startDate:day71(),deadline:day71(),...old},w=can('clienttasks',true),items=(r.checklistRows||[]).map(x=>({...x}));let models=[...rows('fieldtemplates').map(x=>({id:'new:'+x.id,name:x.name,steps:(x.sections||[]).flatMap(s=>(s.items||[]).map(i=>s.name+' · '+i.name))})),...rows('checklists').map(x=>({id:'old:'+x.id,name:x.name,steps:String(x.steps||'').split('\n').map(x=>x.trim()).filter(Boolean)}))];modal(id?'Editar pendência do cliente':'Nova pendência do cliente','<div class="formgrid">'+field(F('name','Título da pendência'),r)+field(client,r)+field(F('clientName','Cliente avulso (se não cadastrado)'),r)+field(person,r)+field(S('status','Etapa',clientStages88),r)+field(D('startDate','Data de início'),r)+field(D('deadline','Data de entrega'),r)+field(T('description','Descrição'),r)+'</div><section class="ossection"><h3>Checklist</h3>'+(w?'<div class="row"><select id="pendingModel88"><option value="">Selecionar modelo de checklist</option>'+models.map(m=>'<option value="'+esc(m.id)+'">'+esc(m.name)+'</option>').join('')+'</select><button type="button" id="pendingLoad88">Adicionar modelo</button><button type="button" id="pendingAdd88">+ Item</button></div>':'')+'<div id="pendingItems88"></div></section><section class="ossection"><h3>Atualizações</h3>'+((r.updates||[]).length?(r.updates||[]).map(x=>'<div class="listitem"><div><b>'+esc(x.operator)+' · '+esc(new Date(x.date).toLocaleString('pt-BR'))+'</b><p style="white-space:pre-wrap">'+esc(x.text)+'</p></div></div>').join(''):'<p class="muted">Nenhuma atualização registrada.</p>')+(w?field(T('newUpdate','Registrar nova atualização'),{}):'')+'</section>',w?async f=>{await api('record',{kind:'clienttasks',row:{...f,id:id||undefined,checklistRows:items}});await refresh();draw();toast('Pendência salva')}:null);
 let form=$('#modalform');function show(){let host=$('#pendingItems88');host.innerHTML=items.map((x,i)=>'<div class="row" style="margin:6px 0;align-items:center"><input style="width:auto" type="checkbox" data-done88="'+i+'" '+(x.done?'checked':'')+(!w?' disabled':'')+' aria-label="Concluído"><input style="flex:1" data-text88="'+i+'" value="'+esc(x.text)+'" placeholder="Descrição do item" '+(w?'required':'readonly')+'>'+(w?'<button type="button" data-remove88="'+i+'">×</button>':'')+'</div>').join('')||'<p class="muted">Nenhum item de checklist.</p>';host.querySelectorAll('[data-done88]').forEach(x=>x.onchange=()=>items[+x.dataset.done88].done=x.checked);host.querySelectorAll('[data-text88]').forEach(x=>x.oninput=()=>items[+x.dataset.text88].text=x.value);host.querySelectorAll('[data-remove88]').forEach(x=>x.onclick=()=>{items.splice(+x.dataset.remove88,1);show()})}show();if(w){let sync=()=>{form.elements.clientName.disabled=!!form.elements.client.value;if(form.elements.client.value)form.elements.clientName.value=''};form.elements.client.addEventListener('change',sync);sync();$('#pendingAdd88').onclick=()=>{items.push({text:'',done:false});show()};$('#pendingLoad88').onclick=()=>{let model=models.find(x=>x.id===$('#pendingModel88').value);if(!model)return toast('Selecione um modelo');for(let text of model.steps)if(!items.some(x=>x.text===text))items.push({text,done:false});show()}}else form.querySelectorAll('input,select,textarea,button:not(#cancel)').forEach(x=>x.disabled=true)
}
const draw88=draw;draw=()=>{if(!current&&view==='products')return groupedProducts88();if(!current&&view==='xmlproducts')return xmlProducts88();if(!current&&view==='clienttasks')return clientKanban88();draw88()};
const edit88=edit;edit=(k,id)=>k==='clienttasks'?editClientTask88(id):edit88(k,id);
