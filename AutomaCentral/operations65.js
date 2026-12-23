/* 0.6.5 • dedicated checkout and product classifications */
function reportLogo65(){let u=brand.logo&&String(brand.logo).startsWith('/company-image/logo')?brand.logo:logo();return u&&u!='/logo.svg'?'<div style="text-align:center;margin:3mm 0"><img alt="Logo" src="'+esc(u)+'" style="max-width:45mm;max-height:23mm;object-fit:contain"></div>':''}
schemas.company.fields.push(S('blockNegativeStock','Bloquear venda/OS sem saldo suficiente',['Sim','Não']));
defaults.blockNegativeStock='Sim';
schemas.productcategories={title:'Categorias de estoque',one:'categoria',area:'stock',cols:['name'],fields:[F('name','Nome')]};
schemas.productdepartments={title:'Departamentos de estoque',one:'departamento',area:'stock',cols:['name'],fields:[F('name','Nome')]};
schemas.paymentmethods.fields.push(S('shortcut','Atalho na finalização',['','F1','F2','F3','F4','F5','F6','F7','F8','F9','F10','F11','F12']));
schemas.paymentmethods.cols.push('shortcut');
const salesgroup65=menus.findIndex(g=>g[0]==='COMERCIAL E ESTOQUE');
let comm65=menus[salesgroup65][1].filter(x=>['quotes','orders','sales'].includes(x[0])),stk65=menus[salesgroup65][1].filter(x=>!['quotes','orders','sales'].includes(x[0]));
for(let group of menus)group[1]=group[1].filter(x=>!['certissued','paymentmethods'].includes(x[0]));
comm65.push(['certissued','Certificados emitidos','▣'],['paymentmethods','Finalizadoras do PDV','◈']);
stk65.push(['productcategories','Categorias de estoque','▤'],['productdepartments','Departamentos de estoque','▦']);
menus.splice(salesgroup65,1,['COMERCIAL',comm65],['ESTOQUE',stk65]);
const menus65=getMenus;getMenus=()=>{let m=menus65();for(let g of m)g[1]=g[1].filter(k=>!comm65.some(x=>x[0]===k)&&!stk65.some(x=>x[0]===k));for(let [title,items] of [['COMERCIAL',comm65],['ESTOQUE',stk65]]){let g=m.find(x=>x[0]===title);if(!g){g=[title,[]];m.push(g)}g[1]=items.map(x=>x[0])}return m.filter(g=>g[0]!=='COMERCIAL E ESTOQUE')};
for(let [g] of menus)closedGroups.add(g);
const beforeField65=field;field=(f,r)=>{if(f.key==='category'&&schemas.products.fields.includes(f)||f.key==='department'&&schemas.products.fields.includes(f)){let k=f.key==='category'?'productcategories':'productdepartments',options=rows(k).map(x=>x.name);if(r?.[f.key]&&!options.includes(r[f.key]))options.push(r[f.key]);return beforeField65(S(f.key,f.label,options),r)}return beforeField65(f,r)};
const beforeEdit65=edit;edit=(k,id)=>{beforeEdit65(k,id);if(k==='products'&&id&&$('#modalform')){let host=$('#modalform .modalbody');if(host){host.insertAdjacentHTML('beforeend','<section class="form-section"><h3>Foto do produto</h3>'+ownLogo('products',by(k,id))+'<input type="file" id="productphoto65" accept="image/png,image/jpeg,image/webp"><button type="button" id="sendphoto65">Salvar foto</button></section>');$('#sendphoto65').onclick=async()=>{try{let f=$('#productphoto65').files[0];if(!f)throw Error('Selecione a imagem');await api('logo',{kind:'products',id,data:await readLogo21(f)});await refresh();toast('Foto salva')}catch(e){err(e)}}}}};
let pf65={department:'',category:'',name:'',sku:'',reference:''};
function products65(){let options=(k,v)=>'<option value="">Todos</option>'+rows(k).map(x=>'<option '+(x.name===v?'selected':'')+'>'+esc(x.name)+'</option>').join('');$('#main').innerHTML=head('Produtos','Cadastro e consulta do estoque',can('products',true)?btn('+ Novo produto','new:products','primary'):'')+panel('Filtros','<div class="formgrid"><label>Departamento<select id="pdep65">'+options('productdepartments',pf65.department)+'</select></label><label>Categoria<select id="pcat65">'+options('productcategories',pf65.category)+'</select></label><label>Produto<input id="pname65" value="'+esc(pf65.name)+'"></label><label>Código interno / EAN<input id="psku65" value="'+esc(pf65.sku)+'"></label><label>Referência<input id="pref65" value="'+esc(pf65.reference)+'"></label></div>')+panel('Produtos','<div id="plist65"></div>',btn('Exportar CSV','csv:products'));function run(){pf65={department:$('#pdep65').value,category:$('#pcat65').value,name:$('#pname65').value,sku:$('#psku65').value,reference:$('#pref65').value};let rs=rows('products').filter(x=>x.type!=='Serviço'&&(!pf65.department||x.department===pf65.department)&&(!pf65.category||x.category===pf65.category)&&norm(x.name).includes(norm(pf65.name))&&norm(x.sku+' '+x.barcode).includes(norm(pf65.sku))&&norm(x.reference).includes(norm(pf65.reference)));$('#plist65').innerHTML='<p class="muted">'+rs.length+' registro(s) • '+rs.filter(x=>x.type!=='Serviço'&&Number(x.quantity)<=Number(x.minimum||0)).length+' no mínimo ou abaixo</p>'+table('products',rs);bind()}$('#main .formgrid').oninput=run;run()}
const draw65=draw;draw=()=>{if(!current&&view==='products')return products65();draw65();if(!current&&view==='sales'&&!pdvHistory64)decoratePDV65()};
const dedicated65=new URLSearchParams(location.search).get('pdv')==='1';let dedicatedOpened65=false;
const render65=render;render=()=>{if(user&&dedicated65&&!dedicatedOpened65){dedicatedOpened65=true;view='sales';current=null;pdvHistory64=false}render65();document.body.classList.toggle('pdv-window65',dedicated65&&!!user);if(user&&!dedicated65)document.querySelectorAll('[data-nav="sales"]').forEach(b=>b.onclick=()=>{let w=window.open('/?pdv=1','automa-pdv','width=1450,height=920');if(!w)go('sales')})};
function decoratePDV65(){
 let host=$('.pdv64');if(!host||host.dataset.new65)return;host.dataset.new65='1';
 let left=host.querySelector('section'),right=host.querySelector('aside'),cart=$('#cart64');
 right.prepend(cart);$('#cust64')?.closest('.row')?.classList.add('pdv-client67');let keys=left.querySelector('.pdvkeys64'),history=$('#h64'),cash=$('#cash64');
 const key=(id,k,label)=>'<button type="button" id="'+id+'"><kbd>'+k+'</kbd><span>'+label+'</span></button>';
 keys.insertAdjacentHTML('afterbegin',key('pg65','PgUp','Produtos')+key('f365','F3','Cliente')+key('ins65','Insert','Quantidade'));
 for(let [id,k,label] of [['disc64','Home','Desconto'],['remove64','Del','Excluir item'],['cancel64','F6','Cancelar']])$('#'+id).innerHTML='<kbd>'+k+'</kbd><span>'+label+'</span>';
 let extra=document.createElement('div');extra.className='pdvkeys64 actions65';extra.innerHTML=(cash?key('f1065','F10','Funções')+key('f465','F4','Suprimento / sangria')+key('f265','F2','Fechamento'):'')+key('history65','F8','Histórico de vendas');keys.after(extra);
 let mark=document.createElement('div');mark.className='pdv-watermark66';mark.innerHTML='<img alt="" src="'+esc(String(brand.logo||'').startsWith('/company-image/logo')?brand.logo:logo())+'">';keys.before(mark);
 $('#pg65').onclick=()=>$('#pick64').click();$('#f365').onclick=()=>$('#customer64').click();$('#ins65').onclick=()=>$('#qty64').focus();
 if(cash){$('#f1065').onclick=()=>cash.click();$('#f465').onclick=()=>cashModal50('entry');$('#f265').onclick=()=>cashModal50('close');cash.hidden=true}
 $('#history65').onclick=()=>history.click();history.hidden=true;
 if(!dedicated65){extra.insertAdjacentHTML('beforeend',key('open65','↗','Abrir em janela'));$('#open65').onclick=openPDV66;}
}
function openPDV66(){let w=window.open('/?pdv=1','automa-pdv','popup=yes,left=0,top=0,width='+screen.availWidth+',height='+screen.availHeight);if(w){try{w.moveTo(0,0);w.resizeTo(screen.availWidth,screen.availHeight);w.focus()}catch{}}else go('sales')}
const render66=render;render=()=>{render66();if(user&&!dedicated65)document.querySelectorAll('[data-nav="sales"]').forEach(b=>b.onclick=openPDV66)};
if(dedicated65){try{window.moveTo(0,0);window.resizeTo(screen.availWidth,screen.availHeight)}catch{}}
const oldPDV65=pdv64Page;pdv64Page=()=>{oldPDV65();decoratePDV65()};
function isBoleto66(m){return norm(m?.name||'').includes('boleto')}
pdvFinalize64=r=>{
 if(r.posted)return receipt64(r);
 let payments=[],methods=rows('paymentmethods').filter(x=>x.status==='Ativo').map(x=>({...x})),total=Math.round(Number(r.amount)*100);
 // Keep configured shortcuts; allocate unused keys locally for finalizadoras without one.
 let usedKeys=new Set(methods.map(x=>x.shortcut).filter(Boolean));let freeKeys=['F1','F2','F3','F4','F6','F7','F8','F11','F12'].filter(k=>!usedKeys.has(k));for(let m of methods)if(!m.shortcut)m.shortcut=freeKeys.shift()||'';
 let opts=methods.map(x=>'<option value="'+esc(x.name)+'">'+esc((x.shortcut?x.shortcut+' · ':'')+x.name)+'</option>').join('');
 modal('Finalizar '+(r.number||r.name),'<div class="pay66hero"><span>Total da venda</span><strong>'+fmt(r.amount)+'</strong></div><div class="formgrid">'+field(R('seller','Vendedor (Alt+V)','employees'),{seller:r.seller||user.employee})+field(S('print','Impressão (Alt+I)',['Cupom 80 mm','Recibo A4',...(brand.printer80?['Direta 80 mm']:[]),...(brand.printerA4?['Direta A4']:[]),'Não imprimir']),{print:brand.printer80?'Direta 80 mm':'Cupom 80 mm'})+'</div><div class="pay66entry"><label>Finalizadora <button type="button" id="choosepay67" class="paychoose67"><kbd>Alt+P</kbd> Escolher</button><select id="paymethod65">'+opts+'</select></label><label>Valor R$<input id="payamount65" inputmode="decimal" autocomplete="off"></label><button type="button" id="payadd65"><kbd>Enter</kbd> Adicionar</button></div><div class="pay66shortcuts" id="paykeys66"></div><div id="defer65" hidden class="formgrid"><label id="inst66">Parcelas<input type="number" name="installments" min="1" max="120" value="1"></label><label>Primeiro vencimento<input type="date" name="dueDate" value="'+today()+'"></label></div><div id="paylist65"></div><div class="pdvsum64 pay66summary"><span>Recebido</span><b id="paid65"></b><span>Restante</span><b id="rest65"></b><span>A receber</span><b id="due66"></b><span>Troco</span><b id="change65"></b></div>',async f=>{
  let m=selected(),deferred=isDeferred(),sum=paid(); if(!m)throw Error('Cadastre finalizadoras no Comercial');
  if(deferred&&payments.length)throw Error('Remova pagamentos à vista antes de escolher uma finalizadora a prazo');
  if(!deferred&&sum<total)throw Error('Adicione as finalizadoras até completar o valor');
  if(deferred&&!r.client)throw Error('Identifique o cliente para venda a receber');
  let printPopup=(f.print==='Não imprimir'||f.print.startsWith('Direta'))?null:window.open('','_blank','popup=yes,width=700,height=800');if(printPopup){printPopup.document.title='Preparando impressão';printPopup.document.body.textContent='Finalizando venda…'}
  let result;try{result=await api('post-document',{kind:'sales',id:r.id,paymentMethod:deferred?m.name:payments[0]?.method||m.name,paymentMode:deferred?'A receber':'Recebido agora',paymentLines:deferred?[]:payments,installments:deferred?f.installments:1,dueDate:deferred?f.dueDate:today(),seller:f.seller});}catch(e){printPopup?.close();throw e}
  await refresh();if(view==='sales')blank64();draw();if(Number(result.change)>0)alert('Troco a devolver: '+fmt(result.change));if(f.print.startsWith('Direta')){direct69(result,f.print==='Direta A4'?'A4':'80',false)}else if(f.print!=='Não imprimir'){if(printPopup&&!printPopup.closed)receipt64(result,f.print,printPopup);else toast('Venda finalizada. Permita pop-ups e reimprima pelo histórico.')}else toast('Venda finalizada')
 });
 let form=$('#modalform');form.noValidate=true;
 const selected=()=>methods.find(x=>x.name===$('#paymethod65').value),isDeferred=()=>selected()?.condition==='A prazo'||isBoleto66(selected()),paid=()=>payments.reduce((a,x)=>a+Math.round(x.amount*100),0);
 const amount=$('#payamount65'),submit=form.querySelector('[type=submit]');
 // End confirms the sale; function keys remain available for payment methods.
 let confirmKey='End';
 submit.innerHTML='<kbd>'+confirmKey+'</kbd> Confirmar venda';$('#cancel').innerHTML='<kbd>Esc</kbd> Voltar';
 const focusAmount=()=>{if(!amount.disabled){amount.focus();amount.select()}};
 function update(reset=true){
  let sum=paid(),remaining=Math.max(0,total-sum),deferred=isDeferred();
  $('#paid65').textContent=fmt(sum/100);$('#rest65').textContent=fmt((deferred&&!payments.length?0:remaining)/100);$('#due66').textContent=fmt((deferred&&!payments.length?total:0)/100);$('#change65').textContent=fmt(Math.max(0,sum-total)/100);
  $('#paylist65').innerHTML=payments.map((x,i)=>'<div class="listitem"><b>'+esc(x.method)+'</b><span>'+fmt(x.amount)+'</span><button type="button" data-remove-pay65="'+i+'" aria-label="Remover pagamento">×</button></div>').join('');
  document.querySelectorAll('[data-remove-pay65]').forEach(b=>b.onclick=()=>{payments.splice(+b.dataset.removePay65,1);update();focusAmount()});
  $('#defer65').hidden=!deferred;$('#inst66').hidden=!deferred;amount.disabled=deferred;$('#payadd65').disabled=deferred||remaining===0; if(reset)amount.value=(remaining/100).toFixed(2).replace('.',',');
  $('#paykeys66').innerHTML=methods.filter(m=>m.shortcut).map(m=>'<button type="button" data-method66="'+esc(m.name)+'"><kbd>'+esc(m.shortcut)+'</kbd> '+esc(m.name)+'</button>').join('');
  document.querySelectorAll('[data-method66]').forEach(b=>b.onclick=()=>{ $('#paymethod65').value=b.dataset.method66;changeMethod();focusAmount()});
 }
 function changeMethod(){if(isDeferred()&&payments.length){toast('Remova os pagamentos à vista antes de selecionar a prazo');$('#paymethod65').value=payments[0].method}form.elements.installments.value=isDeferred()?selected()?.installments||1:1;update()}
 function add(){let m=selected(),v=amount.value.trim(),amt=Math.round(Number(v.includes(',')?v.replaceAll('.','').replace(',','.'):v)*100);if(isDeferred())return;if(!m||!Number.isFinite(amt)||amt<=0)return toast('Informe valor maior que zero para adicionar');let sum=paid();if(sum+amt>total&&m.physical!=='Sim')return toast('Troco somente em dinheiro');payments.push({method:m.name,amount:amt/100});update();if(paid()>=total)submit.focus();else focusAmount()}
 $('#payadd65').onclick=add;$('#paymethod65').onchange=changeMethod;const choosePay=()=>{let el=$('#paymethod65');el.focus();try{el.showPicker?.()}catch{}};$('#choosepay67').onclick=choosePay;
 form.addEventListener('keydown',e=>{if(e.altKey&&['v','i'].includes(e.key.toLowerCase())){e.preventDefault();e.stopImmediatePropagation();let el=form.elements[e.key.toLowerCase()==='v'?'seller':'print'];el?.focus();try{el?.showPicker?.()}catch{}return}if(e.altKey&&e.key.toLowerCase()==='p'||e.key==='F9'&&!methods.some(m=>m.shortcut==='F9')){e.preventDefault();e.stopImmediatePropagation();choosePay();return}if(e.key==='Escape'){e.preventDefault();e.stopImmediatePropagation();close();return}if(e.key===confirmKey){e.preventDefault();e.stopImmediatePropagation();form.requestSubmit();return}let m=methods.find(x=>x.shortcut===e.key);if(m){e.preventDefault();e.stopImmediatePropagation();$('#paymethod65').value=m.name;changeMethod();focusAmount();return}if(e.key==='F3'){e.preventDefault();e.stopImmediatePropagation();form.elements.seller?.focus();return}if(e.key==='Enter'&&(e.target===amount||e.target===$('#paymethod65'))){e.preventDefault();e.stopImmediatePropagation();if(paid()>=total||isDeferred())submit.focus();else add()}},true);
 if(methods.some(m=>m.name==='Dinheiro'))$('#paymethod65').value='Dinheiro';else if(methods.some(m=>m.condition!=='A prazo'&&!isBoleto66(m)))$('#paymethod65').value=methods.find(m=>m.condition!=='A prazo'&&!isBoleto66(m)).name;changeMethod();focusAmount()
};
document.addEventListener('keydown',e=>{if($('#payamount65'))return;if(view==='sales'&&!current&&!pdvHistory64&&!$('#modalform')&&!$('#picker')&&['F2','F4','F8'].includes(e.key)){e.preventDefault();e.stopImmediatePropagation();$('#'+({F2:'f265',F4:'f465',F8:'history65'}[e.key]))?.click()}},true);
const oldReceipt65=receipt64;receipt64=(r,format,reserved)=>{if(!format||!r?.posted)return oldReceipt65(r,format);let thermal=format==='Cupom 80 mm',cust=by('clients',r.client),lines=r.itemRows||[];let body='<header><div><h2>'+esc(brand.trade||brand.name)+'</h2><p>CNPJ '+esc(brand.cnpj||'')+' · '+esc(brand.phone||'')+'</p><p>'+esc([brand.address,brand.city,brand.state].filter(Boolean).join(' · '))+'</p></div></header><hr><h3>'+esc(r.number||r.name)+' · '+esc(r.postedDate||r.date)+'</h3><p>COMPROVANTE NÃO FISCAL</p><table><thead><tr><th>Cód.</th><th>Descrição</th><th>Qtd.</th><th>Unit.</th><th>Total</th></tr></thead><tbody>'+lines.map(x=>'<tr><td>'+esc(by('products',x.product)?.sku||'')+'</td><td>'+esc(x.name)+'</td><td>'+esc(x.qty)+'</td><td>'+fmt(x.unit)+'</td><td>'+fmt(x.subtotal||Number(x.qty)*Number(x.unit))+'</td></tr>').join('')+'</tbody></table><hr><p>Subtotal '+fmt(r.subtotal||r.amount)+'</p><p>Desconto '+fmt(r.saleDiscount)+'</p><h2>Total '+fmt(r.amount)+'</h2>'+((r.paymentBreakdown||[]).length?r.paymentBreakdown.map(x=>'<p>'+esc(x.method)+' · '+fmt(x.amount)+'</p>').join(''):'<p>'+esc(r.paymentMethod)+' · '+esc(r.paymentMode)+'</p>')+(Number(r.change)>0?'<h3>Troco '+fmt(r.change)+'</h3>':'')+'<p>Cliente: '+esc(cust?.trade||cust?.name||'Consumidor')+'</p>';
let w=printWindow(r.name,body,thermal?'@page{size:auto;margin:3mm}body{width:74mm;font-size:10px}table{font-size:8px}td,th{padding:2px;overflow-wrap:anywhere}':'',reserved);if(w){let done=()=>{try{w.close();window.focus();$('#code64')?.focus()}catch{}};w.addEventListener('afterprint',done,{once:true});let b=w.document.createElement('button');b.textContent='Voltar ao PDV';b.onclick=done;w.document.querySelector('.print-controls')?.append(b);w.setTimeout(()=>{if(!w.closed){w.focus();w.print()}},750)}};

window.addEventListener('beforeprint',()=>{let h=$('#main');if(h&&!$('#pagePrintLogo65'))h.insertAdjacentHTML('afterbegin','<div id="pagePrintLogo65">'+reportLogo65()+'</div>')});
window.addEventListener('afterprint',()=>$('#pagePrintLogo65')?.remove());

function agentBadge66(m){return '<span data-agent66="'+esc(m.id)+'">'+badge(m.agentStatus||'Sem Agent')+'</span>'}
const priorValue66=value;value=(k,r,key)=>k==='machines'&&key==='lastSeen'?agentBadge66(r):priorValue66(k,r,key);
function agentMetrics66(){let rs=rows('machines');return '<div class="cards">'+metric('Terminais online',rs.filter(x=>x.agentStatus==='Online').length,'●','Agent em comunicação')+metric('Terminais offline',rs.filter(x=>x.agentStatus==='Offline').length,'⚠','Sem comunicação')+metric('Sem Agent / aguardando',rs.filter(x=>!['Online','Offline'].includes(x.agentStatus)).length,'○','Vínculo pendente')+'</div>'}
const previousDashboard66=dashboard;dashboard=()=>{previousDashboard66();if(perm('clients'))$('#main .titleline')?.insertAdjacentHTML('afterend','<div id="agentmetrics66">'+agentMetrics66()+'</div>')};
let agentTimer66=null;
async function pollAgent66(){if(!user||!perm('clients'))return;let login=user.login;try{let statuses=await api('terminal-status');if(user?.login!==login)return;for(let s of statuses){let r=by('machines',s.id);if(r)Object.assign(r,s);document.querySelectorAll('[data-agent66]').forEach(el=>{if(el.dataset.agent66===s.id){el.innerHTML=badge(s.agentStatus);el.title=s.lastSeen?'Última comunicação: '+new Date(s.lastSeen).toLocaleString('pt-BR'):'Sem comunicação'}})}if($('#agentmetrics66'))$('#agentmetrics66').innerHTML=agentMetrics66()}catch{}}
const beforeAgentRender66=render;render=()=>{beforeAgentRender66();if(user&&perm('clients')){pollAgent66();if(!agentTimer66)agentTimer66=setInterval(pollAgent66,30000)}};
schemas.products.title='Produtos';
schemas.services={title:'Serviços',one:'serviço',area:'stock',cols:['name','sku','cost','price'],fields:schemas.products.fields.filter(f=>['name','sku','reference','category','department','cost','price','notes'].includes(f.key))};
let productMenu66=stk65.find(x=>x[0]==='products');if(productMenu66)productMenu66[1]='Produtos';
comm65.push(['services','Serviços','◇']);
const drawServices66=draw;draw=()=>{if(!current&&view==='services'){let rs=rows('products').filter(r=>r.type==='Serviço');$('#main').innerHTML=head('Serviços','Cadastro de serviços para vendas e ordens de serviço',can('services',true)?btn('+ Novo serviço','new:services','primary'):'')+panel('Serviços','<input id="serviceSearch66" placeholder="Pesquisar por descrição ou código"><div id="services66"></div>');let run=()=>{$('#services66').innerHTML=table('services',rs.filter(r=>norm(r.name+' '+r.sku).includes(norm($('#serviceSearch66').value))));bind()};$('#serviceSearch66').oninput=run;run();return}drawServices66()};
const beforeServiceEdit66=edit;edit=(k,id)=>{
 if(k==='services'||(k==='products'&&by('products',id)?.type==='Serviço')){
  let r=by('products',id)||{};modal(id?'Editar serviço':'Novo serviço','<div class="formgrid">'+schemas.services.fields.map(f=>field(f,r)).join('')+'</div>',can('services',true)?async f=>{await api('record',{kind:'products',row:{...f,...(id?{id}:{}),type:'Serviço',quantity:0,minimum:0,serialControl:'Não'}});await refresh();draw();toast('Serviço salvo')}:null);return
 }
 beforeServiceEdit66(k,id);
 if(k==='products'&&$('#modalform')?.elements.type){let input=$('#modalform').elements.type;input.value='Produto';input.closest('label').hidden=true}
};
