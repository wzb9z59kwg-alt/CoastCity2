const fs=require('fs'),vm=require('vm'),cp=require('child_process'),assert=require('node:assert/strict'),zlib=require('node:zlib');
const source=fs.readFileSync('wc_local_world.js','utf8'),asset=fs.readFileSync('wc_original_assets.js','utf8');
const actual=fs.readFileSync(process.argv[2]||'audit/main.js','utf8');
const mesh=actual.slice(actual.indexOf('class Mesh{'),actual.indexOf('\nlet bound=null;',actual.indexOf('class Mesh{')));
const helpers=asset.slice(asset.indexOf('function wcAssetHash('),asset.indexOf('function wcOriginalLoad('))+asset.slice(asset.indexOf('function wcRegisterStreetFurniture('),asset.indexOf('// The inspected original GLBs'));
function run(src,newcity){
 const c=vm.createContext({console,Math,newcity});
 vm.runInContext(`
const PI=Math.PI,TAU=PI*2,sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>{let l=Math.hypot(...a)||1;return a.map(v=>v/l)};
function wcLocalNewCityActive(){return newcity;}
function wcLocalGridInsert(t,f){t.grid.push(f)}
${mesh}
${helpers}
${src.slice(src.indexOf('const WC_LUNA_BOUNDS='),src.indexOf('function wcNewCityTransferPlazas',src.indexOf('const WC_LUNA_BOUNDS=')))}
const b=new Mesh(),t={z:14,bounds:[0,0,512,512],wcTrees:[],wcLamps:[],grid:[]};
this.result={made:wcNewLunaAddTile(t,b),t,b};
`,c);
 return c.result;
}
const newRun=run(source,true),classic=run(source,false);
assert(newRun.made&&!classic.made);
// Exact pre-fix published dev 4130396 collider list fingerprint and count.
assert.equal(require('node:crypto').createHash('sha256').update(JSON.stringify(newRun.t.grid)).digest('hex'),'42d13eb6a3345841adcda6dfb1f6db55d87eeb067fcc72a26c18a008a6ed6179','every published pier collider unchanged');
assert.equal(newRun.t.wcLuna.solids,100);
assert.equal(newRun.t.wcLuna.trees,4);assert.equal(newRun.t.wcLuna.lamps,5);assert.equal(newRun.t.wcLuna.benches,5);
const regs=newRun.b.wcOriginal,types=regs.reduce((o,a)=>(o[a.kind]=(o[a.kind]||0)+1,o),{});
assert.deepEqual(types,{bench:5,lamp:5,tree:4});
const coords=k=>Array.from(regs.filter(a=>a.kind===k),a=>[a.x,a.z]);
assert.deepEqual(coords('bench'),[[168.5,193],[168.5,205],[168.5,218.9],[168.5,231.7],[168.5,244.4]]);
assert.deepEqual(coords('lamp'),[[171,189.3],[171,203.5],[171,213.1],[171,226.9],[171,240.2]]);
assert.deepEqual(coords('tree'),[[140.8,187.9],[140.8,206],[140.8,230.9],[140.8,243.6]]);
assert.equal(newRun.t.wcLamps.length,5);assert.equal(newRun.t.wcTrees.length,4);
const raw=zlib.gunzipSync(fs.readFileSync('wc_original_assets.pack.gz')),n=raw.readUInt32LE(0),start=4+n,meta=JSON.parse(raw.subarray(4,start));
for(const a of regs){
 if(a.kind==='bench'){const m=meta.find(x=>x.name==='modular_street_seating_bench');assert(m.span[0]*a.sx<1.91&&m.span[2]*a.sz<.55);}
 if(a.kind==='lamp'){
  for(const name of ['street_lamp_01_lamp','street_lamp_01_lamp_far','street_lamp_01_ultra','street_lamp_01_tiny']){
   const m=meta.find(x=>x.name===name),Y=[];
   for(let i=0;i<m.count;i++){const p=start+m.offset+13*i;if([3,6].includes(raw[p+12]))Y.push(raw.readUInt16LE(p+2)/65535*m.span[1]*a.sy+a.y);}
   const head=newRun.t.wcLamps.find(x=>x.x===a.x&&x.z===a.z).headY;
   assert(Y.length>=30&&Math.min(...Y)<head&&Math.max(...Y)>head,'actual source diffuser center agrees at every LOD');
  }
 }
}
assert(newRun.b.v.length/30===8102,'old duplicate mesh removed; published authored geometry was 9410 triangles');
assert.equal(classic.t.grid.length,0);assert.equal(classic.b.v.length,0);
console.log('PASS Luna actual original source props',types,'preserved exact colliders',newRun.t.grid.length,'old→new authored prop tris',9410,newRun.b.v.length/30,'warm registered lamp centers agree all four actual source LODs; Classic isolated');
