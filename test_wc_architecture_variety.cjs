const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const local=fs.readFileSync('wc_local_world.js','utf8'),facade=fs.readFileSync('wc_facade_runtime.js','utf8'),script=fs.readFileSync(process.argv[2]||'large-main.js','utf8');
const mesh=script.slice(script.indexOf('class Mesh{'),script.indexOf('\nlet bound=null;',script.indexOf('class Mesh{')));
const data=JSON.parse(fs.readFileSync('wc_new_city_layout.json','utf8'));
const c=vm.createContext({console,assert,atob,Math,lotData:data.lots});
vm.runInContext(`
const sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>{let l=Math.hypot(...a)||1;return a.map(v=>v/l)};
let quality=3,fps=60,bound=null;
const gl={ARRAY_BUFFER:1,STATIC_DRAW:2,createBuffer(){return {}},bindBuffer(){},bufferData(){},deleteBuffer(){}};
const white=[1,1,1];function draw(){};function wcAssetHash(x,z,i){return ((Math.sin(x*12.98+z*78.23+i*17.73)*43758.54)%1+1)%1}
${mesh}
${fs.readFileSync('wc_facade_data.js','utf8')}
${fs.readFileSync('wc_facade_complete_data.js','utf8')}
${facade}
${local.slice(local.indexOf('const WC_ARCH_FAMILIES'),local.indexOf('function wcLocalBox('))}
${local.slice(local.indexOf('const wcArchDecorCache'),local.indexOf('// Distance to the actual rotated wall'))}
let count=0,maxDecor=0,maxLow=0,maxTriangles=0;
const zones=new Map(),types=new Map(),signatures=new Set(),duplicates=[],allTags=new Set();
for(const lot of lotData){
 const f={id:lot.id,lotId:lot.id,zone:lot.zone,assetProfile:lot.asset_profile,x:lot.x,z:lot.z,a:lot.a,w:lot.w,d:lot.d,h:lot.height};
 const arch=wcArchitecturalStyle(f),parts=wcLocalMassing(f);assert.deepEqual(arch,wcArchitecturalStyle({...f}),'deterministic parcel style');
 assert(parts[0].w===f.w&&parts[0].d===f.d&&Math.abs(parts.at(-1).h+parts.at(-1).y-f.h)<1e-8);
 const z=zones.get(lot.zone)||new Set();z.add(arch.family);zones.set(lot.zone,z);types.set(arch.family,(types.get(arch.family)||0)+1);
 let sig=[arch.code,arch.source,arch.pattern,f.w,f.d,f.h];
 for(const p of parts){
  const [nx,nz,F]=wcTowerShape(p),geometry=[];assert(nx>=1&&nz>=1&&F>=1);
  sig.push(nx,nz,F,Array.from({length:Math.min(F,5)},(_,r)=>Array.from({length:nx},(_,j)=>+wcArchAlt(arch,j,r,0)).join('')).join('/'));
  wcTowerLODEmit(geometry,{...p,x:0,z:0,a:0,y:0,seed:0.31},true);
  assert(geometry.every(Number.isFinite));
  for(let i=0;i<geometry.length;i+=10){
   const [x,y,z,nx,ny,nz,u,v,k,M]=geometry.slice(i,i+10);
   assert(Math.abs(x)<=p.w/2+.001&&Math.abs(z)<=p.d/2+.001&&y>=-.001&&y<=p.h+.001);
   if(M< -99.5){const code=Math.floor((-M-100)/16)+1,base=41+((-M-100)%16);assert.equal(code,arch.code);assert(base>=48&&base<=51);allTags.add(M);}
  }
  if(p.roofType){count++;continue;}
  const dec=wcArchDecorGeometry(p);
  assert(dec.v.length%30===0&&dec.v.every(Number.isFinite),'actual decor geometry');
  maxDecor=Math.max(maxDecor,dec.v.length/30);
  for(let i=0;i<dec.v.length;i+=10){
   assert(Math.abs(dec.v[i])<=.50001&&Math.abs(dec.v[i+2])<=.50001,'no protrusion into sidewalk');
   assert(dec.v[i+1]>=-.001&&dec.v[i+1]<=1+.34/p.h+.001,'existing roof detail allowance');
  }
  quality=1;wcMidFacadeBegin();const plan=wcMidReliefPlan(p,[p.x,p.y+1.6,p.z+p.d/2+6]);
  if(plan){assert(plan.cost<=wcMidFacadeBudget);maxLow=Math.max(maxLow,plan.cost);}
  quality=3;count++;
 }
 const key=sig.join(':');if(signatures.has(key))duplicates.push(lot.id);signatures.add(key);
}
assert(zones.size>=6&&types.size===10);assert(signatures.size===1260);
assert(allTags.size>=50);
console.log('PASS',lotData.length,'parcels',count,'building parts',signatures.size,'different actual style/dimension combinations, duplicates',duplicates,'family counts',Object.fromEntries(types),'district families',Object.fromEntries([...zones].map(([k,v])=>[k,v.size])),'max decor triangles',maxDecor,'max planned low relief',maxLow,'coded material tags',allTags.size);
`,c,{timeout:35000});
