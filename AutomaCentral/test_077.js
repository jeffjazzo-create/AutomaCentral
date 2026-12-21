const assert=require('node:assert/strict'),fs=require('fs');
const source=fs.readFileSync('operations71.js','utf8');
const slice=(a,b)=>source.slice(source.indexOf(a),source.indexOf(b,source.indexOf(a)));
const data={clients:[{id:'a',cnpj:'12.345.678/0001-90'},{id:'b',cnpj:'12.345.678/0002-71'}],versions:[{id:'v',house:'h',licenseScope:'CNPJ'},{id:'t',house:'h',licenseScope:'Terminal'}],machines:[{id:'m',client:'a',house:'h',versionId:'v'}],cnpjlicenses:[{id:'c:h:v:12345678000190',license:'ABC-123',expiry:'2028-01-01'}]};
const rows=k=>data[k]||[],by=(k,id)=>rows(k).find(r=>r.id===id);
eval(slice('function cnpjScope75','function contractLinks73')+slice('function sharedLicense77','const edit76=edit')+';globalThis.shared=sharedLicense77;globalThis.fields=licenseFields77');
data.systems=[{id:'s',machine:'linked',client:'a',house:'h',version:'v'}];assert.equal(shared('machines',{id:'linked',client:'a',house:'h'}).license,'ABC-123');
const a=shared('machines',data.machines[0]);assert.equal(a.license,'ABC-123');assert.equal(a.expiry,'2028-01-01');
const b=shared('machines',{client:'b',house:'h',versionId:'v'});assert.equal(b.registered,false);assert.equal(b.license,'');
assert.equal(shared('machines',{client:'a',house:'h',versionId:'t'}),null);
const make=(name,value)=>({name,value,readOnly:false,disabled:false,placeholder:'',removeAttribute(k){delete this[k]},setAttribute(k,v){this[k]=v},classList:{add(){},remove(){}}});
const inputs={license:make('license','old-key'),expiry:make('expiry','2027-01-01')},draft={};
fields(inputs,a,draft);
for(let f of Object.values(inputs)){assert.equal(f.readOnly,true);assert.equal(f.disabled,false);assert.equal(f.name,undefined)}
assert.equal(inputs.license.value,'ABC-123');assert.equal(inputs.expiry.value,'2028-01-01');
fields(inputs,b,draft);assert.equal(inputs.license.value,'');
fields(inputs,null,draft);assert.equal(inputs.license.name,'license');assert.equal(inputs.license.value,'old-key');assert.equal(inputs.expiry.value,'2027-01-01');assert.equal(inputs.license.readOnly,false);
console.log('OK: consulta da licença do cliente, isolamento por CNPJ, campos copiáveis sem envio e restauração de campos individuais.');
