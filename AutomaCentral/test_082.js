const assert=require('node:assert/strict'),fs=require('fs');
const source=fs.readFileSync('upgrade.js','utf8'),esc=x=>String(x);
eval(source.slice(source.indexOf('const scalePrograms82='),source.indexOf('const prevEdit21=edit;'))+`
assert.deepEqual(peripheralRows82({printer:'Elgin',printerModel:'i9'},'printers'),[{printer:'Elgin',printerModel:'i9',printerSerial:'',printerConnection:''}]);
assert.deepEqual(peripheralRows82({printers:[],printer:'Elgin'},'printers'),[]);
assert(scalePrograms82.includes('SMAK')&&scalePrograms82.includes('Elgin'));
const row=obj=>({querySelectorAll:()=>Object.entries(obj).map(([k,v])=>({dataset:{peripheralField:k},value:v,disabled:false}))});
const form={querySelectorAll:sel=>sel.includes('printers')?[row({printer:'Elgin'}),row({printer:'Epson'})]:sel.includes('pdvScales')?[row({scale:'Toledo'}),row({scale:'Filizola'})]:[row({program:'SMAK'}),row({program:'Elgin'}),row({program:'Outros',other:'Personalizado',notes:'Carga'})]};
let r=collectPeripherals82(form);assert.equal(r.printers.length,2);assert.equal(r.pdvScales.length,2);assert.equal(r.scalePrograms[2].other,'Personalizado');
assert.throws(()=>collectPeripherals82({querySelectorAll:s=>s.includes('scalePrograms')?[row({program:'Outros'})]:[]}),/Selecione/);
`);
console.log('OK: leitura legada, listas e validação de programas personalizados.');
