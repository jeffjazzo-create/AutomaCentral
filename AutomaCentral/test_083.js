const assert=require('node:assert/strict'),fs=require('fs');
let source=fs.readFileSync('upgrade.js','utf8');
let hasGeo21=c=>c.lat!=null&&c.lon!=null&&Number.isFinite(Number(c.lat))&&Number.isFinite(Number(c.lon));
eval(source.slice(source.indexOf('function routeAddress82'),source.indexOf('function fixGeo83'))+`
let c={address:'Avenida Tucuruvi',city:'São Paulo',state:'SP',cep:'02305002',lat:-23.55,lon:-46.63},b={address:'Rua A, 10',city:'Guarulhos',state:'SP',lat:-23.55,lon:-46.63};
let route=externalRoutes82(c,b);assert(new URL(route.google).searchParams.get('destination').includes('Avenida Tucuruvi'));assert(new URL(route.google).searchParams.get('origin').includes('Rua A'));assert(!route.osm);assert(new URL(route.waze).searchParams.has('q'));
`);
let ops=fs.readFileSync('operations71.js','utf8');
const db={machines:[{id:'m',versionId:'v',house:'h',client:'c'}],versions:[{id:'v',house:'h',priceMode:'Fixo',licensePrice:'90'}],systems:[{id:'s',machine:'m',client:'c',house:'h'}],cnpjlicenses:[{id:'l',system:'v'}]};
const by=(k,id)=>(db[k]||[]).find(x=>x.id===id);
eval(ops.slice(ops.indexOf('function versionForPrice83'),ops.indexOf('function contractPricing83'))+`
for(let k of ['m:m','s:s','l:l'])assert.equal(versionForPrice83(k).licensePrice,'90');
`);
console.log('OK: endereço real em links e identificação da versão para os três tipos de vínculo.');
