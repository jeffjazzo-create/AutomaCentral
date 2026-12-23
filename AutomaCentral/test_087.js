const fs=require('fs'),assert=require('node:assert/strict');
const src=fs.readFileSync('upgrade.js','utf8'),ext=fs.readFileSync('operations71.js','utf8');
let data={fieldtemplates:[{id:'a',name:'Instalação'},{id:'b',name:'Manutenção'}],fieldruns:[{id:'run',template:'a',os:'os1',name:'Instalação',status:'Em andamento'}]},rows=k=>data[k]||[],esc=x=>String(x??'');
let brand={name:'Empresa',pixKey:'12.345.678/0001-90',pixCity:'',city:'São Paulo',osPrint:'Uma via A4'},logo=()=>'',name=()=>'',fmt=x=>'R$ '+x,r={id:'os1',name:'OS-1',posted:true,status:'Pronto',amount:187.65,pixPayload:'old',equipmentRows:[],itemRows:[]},by=(k,id)=>k==='os'?r:{},out;
function printWindow(t,h){out=h;return null}
eval(src.slice(src.indexOf('function osChecklistSection87('),src.indexOf('function editOS('))+src.slice(src.indexOf('function printOS('),src.indexOf('function carne('))+`
let h=osChecklistSection87('os1',true);assert(h.includes('Instalação')&&h.includes('Em andamento')&&h.includes('data-opencheck87="run"')&&h.includes('value="b"')&&!h.includes('value="a"'));
h=osChecklistSection87(null,true);assert(h.includes('value="a"')&&h.includes('value="b"'));
h=osChecklistSection87('os1',false);assert(h.includes('Abrir checklist')&&!h.includes('data-template87'));
assert(ext.includes("edit('fieldruns',b.dataset.opencheck87)"));
printOS('os1');assert(out.includes('Chave Pix: 12.345.678/0001-90')&&out.includes('Pix: R$ 187.65')&&out.includes('/api/pix-qr')&&!out.includes('Cobrança importada'));
r.posted=false;printOS('os1');assert(!out.includes('Chave Pix')&&!out.includes('/api/pix-qr'));
r.posted=true;r.paymentMode='Sem pagamento';printOS('os1');assert(!out.includes('Chave Pix')&&!out.includes('/api/pix-qr'));
`);console.log('OK seleção de modelos modernos na OS, visualização das execuções e impressão Pix com chave e valor.');
