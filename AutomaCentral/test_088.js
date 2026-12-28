const fs=require('fs'),assert=require('node:assert/strict');
const src=fs.readFileSync('operations71.js','utf8');
let data={stocklots:[{product:'lot',quantity:1}],warehousebalances:[{product:'dep',quantity:2}]},rows=k=>data[k]||[],can=()=>true,esc=x=>String(x??''),name=(k,id)=>'Cliente '+id,date71=d=>d;
let group=src.slice(src.indexOf('function productGroups88('),src.indexOf('function groupedProducts88('));
let cards=src.slice(src.indexOf('function clientTaskName88('),src.indexOf('function clientKanban88('));
eval(group+cards+`
const gs=productGroups88([{id:'a',name:'Z',category:'Grupo A',department:'Depto'},{id:'b',name:'B',category:'Grupo A',department:'Depto'},{id:'c',name:'C'}]);assert.equal(gs.length,2);assert.deepEqual(gs[0].items.map(x=>x.id),['b','a']);assert(gs.some(g=>g.cat==='Sem grupo'));
assert(stockCell88({id:'a',name:'Fonte',quantity:10}).includes('data-saveqty88="a"'));
assert(stockBlock88({id:'lot'})&&stockBlock88({id:'dep'})&&stockBlock88({serialControl:'Sim'}));
const card=clientTaskCard88({id:'c',name:'Rede',clientName:'Avulso',startDate:'2026-12-27',deadline:'2026-12-31',checklistRows:[{done:true},{done:false}],updates:[{text:'Atualização'}]});assert(card.includes('Avulso')&&card.includes('1/2')&&card.includes('Atualização'));
assert(src.includes("Pendências softwarehouses")&&src.includes("Pendências clientes")&&src.includes("xml-products"));
`);console.log('OK: agrupamento, edição de quantidade, proteção de saldos rastreados e resumo do Kanban.');
