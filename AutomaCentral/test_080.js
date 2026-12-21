const assert=require('node:assert/strict'),fs=require('fs');
const source=fs.readFileSync('v60.js','utf8'),nodes=[{id:'a',name:'PDV 1',type:'Computador',x:30,y:40},{id:'b',name:'PDV 2',type:'Computador',x:260,y:40},{id:'c',name:'Servidor',type:'Roteador',x:490,y:40,ssid:'Rede Teste',wifiPassword:'senha-test',ip:'192.168.1.1'}],links=[{from:'a',to:'b',type:'Ethernet'},{from:'b',to:'c',type:'Wi-Fi'},{from:'a',to:'b',type:'USB'}];
const by=()=>({nodes,links}),perm=()=>true,esc=x=>String(x),equipTypes60=['Computador'],equipIcon60=()=>'',connections60=['Ethernet','Wi-Fi','USB'],colors60={},name=()=>'',draw=()=>{},toast=()=>{},refresh=async()=>{},err=e=>{throw e};let saved;
const api=async(k,d)=>{assert.equal(k,'network-map');saved=JSON.parse(JSON.stringify(d))};
let els={};const mk=()=>({style:{},dataset:{},innerHTML:'',textContent:'',offsetWidth:1100,offsetHeight:650,setAttribute(){},querySelectorAll(key){return this.created=[...this.innerHTML.matchAll(/data-node="([^"]+)"/g)].map(m=>({...mk(),dataset:{node:m[1]},setPointerCapture(){}}))},focus(){},scrollIntoView(){}});
const $=k=>els[k]??(els[k]=mk());
let buttons=[];
const document={querySelectorAll(k){if(k==='[data-dellink]'){buttons=[...$('#netprops60').innerHTML.matchAll(/data-dellink="(\d+)"/g)].map(m=>({...mk(),dataset:{dellink:m[1]}}));return buttons}return []}};
eval(source.slice(source.indexOf('function network60('),source.indexOf('const client60base='))+';network60("client",true)');
function choose(id){// simulate pointer selection using the actual bound element
 const real=$('#netnodes60').created.find(x=>x.dataset.node===id);real.onpointerdown({button:0,clientX:0,clientY:0,pointerId:1});real.onpointerup();}


const line=i=>$('#netlines60').onclick({target:{closest:()=>({dataset:{netlink:String(i)}})}});
const routes=[...$('#netlines60').innerHTML.matchAll(/<g data-netlink="(\d+)".*?<path d="([^"]+)"/g)].map(m=>m[2]);
assert.equal(routes.length,3);assert.notEqual(routes[0],routes[2]);
line(0);assert.match($('#netprops60').innerHTML,/Tipo de conexão/);assert.equal($('#delnode60').disabled,true);assert.match($('#netlines60').innerHTML,/aria-pressed="true"/);
$('#neteditlink60').value='Wi-Fi';$('#neteditlink60').onchange();assert.match($('#netstatus60').textContent,/Tipo de conexão alterado/);
line(2);buttons[0].onclick();assert.equal(($('#netlines60').innerHTML.match(/<g data-netlink=/g)||[]).length,2);
assert.equal(($('#netnodes60').innerHTML.match(/data-node=/g)||[]).length,3);
choose('c');assert.match($('#netprops60').innerHTML,/SSID/);assert.match($('#netprops60').innerHTML,/data-netprop="wifiPassword" type="password"/);assert.match($('#netprops60').innerHTML,/192.168.1.1/);assert.doesNotMatch($('#netnodes60').innerHTML,/senha-test/);
(async()=>{await $('#saveNet63').onclick();assert.deepEqual(saved.nodes,nodes);assert.deepEqual(saved.links,[{...links[0],type:'Wi-Fi'},links[1]]);console.log('OK: seleção direta, destaque, edição do tipo, remoção da linha, rotas paralelas, senha mascarada e dados enviados ao salvar.')})().catch(e=>{console.error(e);process.exit(1)});
