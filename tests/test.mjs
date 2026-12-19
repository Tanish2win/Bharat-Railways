import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import vm from 'node:vm';
const root=path.resolve('dist');
const manifest=JSON.parse(fs.readFileSync(path.join(root,'assets/page-manifest.json'),'utf8'));
assert.ok(manifest.length>=100&&manifest.length<=200);
assert.equal(new Set(manifest.map(x=>x.path)).size,manifest.length);
const titles=new Set(),failures=[];
let checked=0;
for(const p of manifest){
 const file=path.join(root,p.path,'index.html'),html=fs.readFileSync(file,'utf8');
 const title=html.match(/<title>(.*?)<\/title>/s)?.[1];assert.ok(title,p.path);assert.ok(!titles.has(title),'Duplicate title '+title);titles.add(title);
 const refs=[...html.matchAll(/(?:href|src)="([^"]+)"/g)].map(x=>x[1]);for(let ref of refs){if(/^(?:https?:|#|data:|mailto:|javascript:|\s*$)/.test(ref))continue;if(ref.includes("'")||ref.includes('+')||ref.includes('$'))continue;ref=ref.replaceAll('&amp;','&').split(/[?#]/)[0];if(!ref)continue;const resolved=path.resolve(path.dirname(file),decodeURIComponent(ref));if(!fs.existsSync(resolved))failures.push([p.path,ref]);checked++}
}
assert.deepEqual(failures,[],'All local links and assets resolve');
const data=JSON.parse(fs.readFileSync(path.join('data','national.json'),'utf8'));
assert.equal(data.trains.length,5208);assert.equal(data.stations.length,8990);assert.equal(data.trains.reduce((n,t)=>n+t[7].length,0),416637);
new vm.Script(fs.readFileSync('src/portal.js','utf8'));
assert.match(fs.readFileSync('dist/operations/index.html','utf8'),/requestParams\.get\('seek'\)/);
console.log('PASS: '+manifest.length+' distinct pages, '+checked+' local links and assets, complete database, portal JS syntax, operations deep-link integration.');
