const fs=require('fs'),assert=require('node:assert/strict');
const src=fs.readFileSync('upgrade.js','utf8');
let brand={name:'Central',pixKey:'123',pixCity:'SP',osPrint:'Uma via A4'},logo=()=>'',name=()=>'',fmt=x=>'R$ '+String(x),esc=x=>String(x??''),r={id:'os1',name:'OS-000001',amount:999.99,status:'Aguardando',equipmentRows:[{name:'Impressora',serial:'ABC-789',defect:'Falha'}],itemRows:[{type:'Peça',name:'Fonte',qty:2,unit:123.45,subtotal:246.90,serial:'PECA-123'}],labor:345.67,travel:111.22,extraRows:[{name:'Adicional',amount:296.2}],paymentMethod:'Pix',pixPayload:'PAYLOAD',notes:'Contato técnico'},by=(k,id)=>k==='os'?r:{name:'Cliente teste'},out;
function printWindow(t,h){out=h;return null}
eval(src.slice(src.indexOf('function printOS('),src.indexOf('function carne('))+`
for(let layout of ['Uma via A4','Duas vias']) {
 brand.osPrint=layout;
 for(let status of ['Aguardando','Pronto','Cancelado']) {
  r.status=status;r.posted=false;printOS('os1');
  for(let x of ['R$','999.99','123.45','246.9','345.67','111.22','296.2','<th>Unit.</th>','<th>Total</th>','Pagamento:','/api/pix-qr','PAYLOAD'])assert(!out.includes(x),x+' apareceu em OS não faturada');
  for(let x of ['Fonte','Impressora','ABC-789','PECA-123','Mão de obra','Deslocamento','Adicional','Contato técnico','<td>2</td>'])assert(out.includes(x),x+' deveria ser mantido');
  assert.equal((out.match(/class="osprint"/g)||[]).length,layout==='Uma via A4'?1:2);
 }
 r.status='Pronto';r.posted=true;printOS('os1');for(let x of ['999.99','123.45','246.9','345.67','111.22','296.2','Pagamento:','/api/pix-qr'])assert(out.includes(x),x+' ausente após faturamento');
 r.paymentMode='Sem pagamento';printOS('os1');assert(!out.includes('/api/pix-qr'));delete r.paymentMode;
}
r.posted=false;r.itemRows=[];r.extraRows=[];r.labor=0;r.travel=0;r.items='Peça antiga - R$ 999.99';printOS('os1');assert(!out.includes('999.99'));
`);console.log('OK: OS aberta sem valores, sem QR Pix e com dados técnicos; OS faturada com valores; uma e duas vias, inclusive cadastro legado.');
