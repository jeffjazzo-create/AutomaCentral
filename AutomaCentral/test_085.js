const fs=require('fs'),assert=require('node:assert/strict');
const src=fs.readFileSync('upgrade.js','utf8'),ext=fs.readFileSync('operations71.js','utf8');
let can=()=>true,user={role:'Administrador'},esc=x=>String(x??''),brand={name:'Central',pixKey:'123',pixCity:'SP',osPrint:'Uma via A4'},logo=()=>'',name=()=>'',fmt=x=>String(x??0),rows=k=>[],r={id:'os1',name:'OS-000001',amount:100,status:'Aguardando',equipmentRows:[],itemRows:[]},by=(k,id)=>k==='os'?r:{},out,windowArg;
function printWindow(t,h,c,w){out=h;windowArg=w;return null}
const methods50=()=>['Pix'],field=(f,r)=>f.options?.join('|')||f.key,S=(key,label,options)=>({key,options}),D=(key,label)=>({key}),today=()=> '2026-12-22';
eval(src.slice(src.indexOf('function printOS('),src.indexOf('function carne('))+src.slice(src.indexOf('function payment50('),src.indexOf('function post50('))+ext.slice(ext.indexOf('function serviceButtons85('),ext.indexOf('const serviceTable85='))+`
assert(payment50({},true).includes('Sem pagamento'));
assert(!payment50({}).includes('Sem pagamento'));
let p={};printOS('os1',p);assert(windowArg===p&&!out.includes('/api/pix-qr'));r.posted=true;printOS('os1');assert(out.includes('/api/pix-qr'));
r.paymentMode='Sem pagamento';r.paymentMethod='Sem pagamento';printOS('os1');assert(out.includes('Sem pagamento')&&!out.includes('/api/pix-qr'));
r.posted=false;r.status='Cancelado';assert(!serviceButtons85('os',r).includes('Cancelar OS')&&serviceButtons85('os',r).includes('Excluir'));
r.status='Aguardando';assert(serviceButtons85('os',r).includes('Cancelar OS'));r.posted=true;assert(serviceButtons85('os',r)==='');
user.role='Técnico';assert(!serviceButtons85('visits',{id:'v',status:'Agendada'}).includes('Excluir'));
assert(src.includes('Salvar e imprimir')&&ext.includes('Imprimir OS'));
`);
console.log('OK: opções de cancelamento, exclusão, impressão e condição sem pagamento; Pix suprimido.');
