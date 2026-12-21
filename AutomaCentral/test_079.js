const assert=require('node:assert/strict'),fs=require('fs');
const source=fs.readFileSync('v60.js','utf8'),nodes=[{id:'a',name:'PDV 1',type:'Computador',x:30,y:40},{id:'b',name:'PDV 2',type:'Computador',x:260,y:40},{id:'c',name:'Servidor',type:'Computador',x:490,y:40}],links=[{from:'a',to:'b',type:'Ethernet'},{from:'b',to:'c',type:'Wi-Fi'},{from:'a',to:'b',type:'USB'}];
const by=()=>({nodes,links}),perm=()=>true,esc=x=>String(x),equipTypes60=['Computador'],equipIcon60=()=>'',connections60=['Ethernet','Wi-Fi','USB'],colors60={},name=()=>'',draw=()=>{},toast=()=>{},refresh=async()=>{},err=e=>{throw e};let saved;
const api=async(k,d)=>{assert.equal(k,'network-map');saved=JSON.parse(JSON.stringify(d))};
let els={};const mk=()=>({style:{},dataset:{},innerHTML:'',textContent:'',offsetWidth:1100,offsetHeight:650,setAttribute(){},querySelectorAll(key){return this.created=[...this.innerHTML.matchAll(/data-node="([^"]+)"/g)].map(m=>({...mk(),dataset:{node:m[1]},setPointerCapture(){}}))},focus(){},scrollIntoView(){}});
const $=k=>els[k]??(els[k]=mk());
let buttons=[];
const document={querySelectorAll(k){if(k==='[data-dellink]'){buttons=[...$('#netprops60').innerHTML.matchAll(/data-dellink="(\d+)"/g)].map(m=>({...mk(),dataset:{dellink:m[1]}}));return buttons}return []}};
eval(source.slice(source.indexOf('function network60('),source.indexOf('const client60base='))+';network60("client",true)');
function choose(id){// simulate pointer selection using the actual bound element
 const real=$('#netnodes60').created.find(x=>x.dataset.node===id);real.onpointerdown({button:0,clientX:0,clientY:0,pointerId:1});real.onpointerup();}

choose('a');assert.equal(buttons.length,2);$('#dellink60').onclick();assert.match($('#netstatus60').textContent,/Escolha qual/);
buttons[1].onclick();assert.equal(buttons.length,1);assert.equal(($('#netlines60').innerHTML.match(/<g data-netlink=/g)||[]).length,2);
$('#dellink60').onclick();assert.equal(buttons.length,0);assert.equal($('#dellink60').disabled,true);
assert.equal(($('#netnodes60').innerHTML.match(/data-node=/g)||[]).length,3);
assert.equal(($('#netlines60').innerHTML.match(/<g data-netlink=/g)||[]).length,1);
(async()=>{await $('#saveNet63').onclick();assert.deepEqual(saved.nodes,nodes);assert.deepEqual(saved.links,[links[1]]);console.log('OK: remoção individual, múltiplas conexões, preservação dos equipamentos, conteúdo enviado ao salvar.')})().catch(e=>{console.error(e);process.exit(1)});
