const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),zlib=require('node:zlib'),assert=require('node:assert/strict');
// Actual source vehicle UV geometry and worker/cache state. Simulated GL calls
// (including shared texture slot 6), no GPU frame-rate or gameplay assertion.
const root=process.env.WC_TEST_ASSETS||__dirname,keys=['black','classic','luxury','sport','hyper','van','sedan','suv'];
const sourceDir=process.env.WC_TEST_SOURCE||__dirname;
function engine(pathname){
 if(!pathname)return fs.readFileSync(path.join(sourceDir,'wc_more_vehicles.js'),'utf8')+'\n'+fs.readFileSync(path.join(sourceDir,'wc_texcar.js'),'utf8');
 const s=fs.readFileSync(pathname,'utf8'),a=s.indexOf('// CC0 Mint source meshes:'),b=s.indexOf('function modelForCar(o){let levels=damageLevels(o);',a);
 assert(a>=0&&b>a,'actual assembled vehicle runtime');return s.slice(a,b);
}
function run(code,name){
 let n=0,deleted=[],bindings=[],jobs=[],idle=[],workerDisabled=false;
 const worker={onmessage:null,onerror:null,postMessage(d){jobs.push(d);},terminate(){}};
 class Mesh{constructor(){this.v=[];}box(){}ell(){}}
 const gl={TEXTURE0:100,TEXTURE_2D:1,getUniformLocation:()=>1,uniform1i(){},activeTexture(){},bindTexture:(target,t)=>bindings.push(t),deleteBuffer:b=>deleted.push(['buffer',b]),deleteTexture:t=>deleted.push(['atlas',t])};
 const fixture={Math,Float32Array,DataView,console,gl,prog:{},bound:null,quality:2,fps:30,car:null,damageLevels:()=>[0,0,0,0],Mesh,wcCabinDetail(){},wcVehicleUpload:b=>({b:++n,wcGlass:{b:++n},cc99Vertices:new Float32Array(b.v)}),setTimeout:()=>1,clearTimeout(){},requestIdleCallback:f=>idle.push(f),workerFixture:worker};
 const ctx=vm.createContext(fixture);
 vm.runInContext(code+`
 wcMoreGetDamageWorker=()=>workerFixture;
 this.A={bases:wcMoreCache,damage:wcMoreDamageCache,wanted:wcMoreDamageWanted,textures:wcTexCarTextures,decode:wcTexCarDecode,
 state:wcMoreDamageState,key:wcMoreDamageKey,pump:wcMoreDamagePump,prune:wcTexCarPrune,evict:wcMoreEvict,hit:wcMoreDamageHit,deform:wcMoreDeform,bind:wcTexCarBind,
 hasActive:()=>typeof wcMoreDamageActive!=='undefined'&&!!wcMoreDamageActive,hasMid:()=>typeof wcTexCarMidCounts!=='undefined',
 frame:n=>{wcMoreTick=n},bytes:()=>wcMoreDamageBytes,reset:()=>{wcMoreCache.clear();wcMoreDamageCache.clear();wcMoreDamageWanted.clear();wcTexCarTextures.clear();wcMoreDamageBytes=0;wcMoreDamageBusy=false;if(typeof wcMoreDamageActive!=='undefined')wcMoreDamageActive=null;wcMoreTick=300;}
 };
 `,ctx);
 const A=ctx.A;
 function decode(k,level,ref){
  const payload=zlib.gunzipSync(fs.readFileSync(path.join(root,'wc_texcar_'+k+'_'+level+'.bin.gz'))),data=payload.buffer.slice(payload.byteOffset,payload.byteOffset+payload.byteLength);
  return A.decode({data,ref},k,level);
 }
 function setup(k,level){
  A.reset();deleted=[];bindings=[];jobs=[];idle=[];
  const oldTexture={name:k+'-genuine-atlas'},ref={key:k,texture:oldTexture,frame:100,loading:null};A.textures.set(k,ref);
  const base=decode(k,level,ref),id=k+'-'+level;A.bases.set(id,{model:base,frame:300});
  assert(base.wcSourceTexture===ref&&base.wcGlass.wcSourceTexture===ref);
  assert(base.cc99Vertices.some((v,i)=>i%10===8&&v===-1),'real UV marker');
  // Real LRU limit 16. Eight always-resident compact models and other recent
  // models push out the current UV base after it was not drawn for three frames.
  for(let i=0;i<8;i++)A.bases.set('tiny-'+i+'-tiny',{model:{b:++n},frame:300});
  for(let i=0;i<8;i++)A.bases.set('other-mid-'+i,{model:{b:++n},frame:303});
  for(let i=0;i<3;i++){const q={key:'other'+i,texture:{name:'other-atlas-'+i},frame:300,loading:null};A.textures.set(q.key,q);A.bases.get('other-mid-'+i).model.wcSourceTexture=q;}
  const car={panelDamage:[18,0,0,0],damage:18},state=A.state(car),key=A.key(base,state);
  A.wanted.set(key,{base,state,frame:300,priority:3});A.pump();
  assert.equal(A.wanted.size,0,'worker removes queue row');assert.equal(jobs.length,1);
  A.frame(303);A.evict();assert(!A.bases.has(id),'actual LRU evicts old base buffer while worker active');
  return {ref,oldTexture,base,key,state};
 }
 function finish(base){
  const j=jobs.pop(),raw=A.deform(new Float32Array(j.raw),j.ext,j.key,j.state,j.textured);
  worker.onmessage({data:{raw:raw.buffer}});
 }
 const levels=A.hasMid()?['near','mid']:['near'];let cases=0;
 for(const k of keys)for(const level of levels){
  const {ref,oldTexture,base,key}=setup(k,level);
  A.prune(true);
  assert(ref.texture===oldTexture,k+' '+level+' active worker must pin original UV atlas after source LRU eviction');
  assert(!deleted.some(x=>x[0]==='atlas'&&x[1]===oldTexture));assert.equal(A.textures.size,4,'no extra atlas budget');
  assert(A.hasActive(),'one active job pinned');finish(base);assert(!A.hasActive(),'worker releases its pin');
  const model=A.hit(key);assert(model&&model.wcMoreDamaged&&model.wcSourceTexture===ref&&model.wcGlass.wcSourceTexture===ref);
  // Draw source after a different texture was bound. Both body and glazing
  // must explicitly bind the genuine atlas (not the other paint/person).
  gl.bindTexture(1,{name:'unrelated-person'});A.bind(model);A.bind(model.wcGlass);
  assert(bindings.at(-1)===oldTexture&&bindings.at(-2)===oldTexture);
  // Invalidated atlas cannot stay in damage cache or be returned/drawn.
  const bytes=A.bytes();assert(bytes>0);ref.texture=null;assert.equal(A.hit(key),null);
  assert.equal(A.damage.size,0);assert.equal(A.bytes(),0);assert(deleted.some(x=>x[0]==='buffer'&&x[1]===model.b));assert(deleted.some(x=>x[0]==='buffer'&&x[1]===model.wcGlass.b));
  cases++;
 }
 // A failed worker, delayed idle fallback: atlas remains pinned until actual
 // upload or completion, and then normal eviction is allowed again.
 let q=setup('sedan','near');worker.onerror();assert.equal(idle.length,1);A.prune(true);assert(q.ref.texture===q.oldTexture);assert(A.hasActive());
 idle.shift()();assert(!A.hasActive());assert(A.hit(q.key).wcSourceTexture===q.ref);
 // Explicit invalidation or expiry during pending work must not create stale
 // UV buffers. A later source reload can then build correctly.
 q=setup('suv','near');q.ref.texture=null;finish(q.base);assert.equal(A.damage.size,0);assert(!A.hasActive());assert.equal(A.bytes(),0);
 q=setup('black','near');A.frame(391);finish(q.base);assert.equal(A.damage.size,0);assert(!A.hasActive());
 q=setup('van','near');worker.onerror();q.ref.texture=null;idle.shift()();assert.equal(A.damage.size,0);assert(!A.hasActive());
 console.log(name,'PASS '+cases+' real source UV variants, actual LRU pressure, single active atlas pin, genuine body/glass binding, release/expiry/failure, stale buffer cleanup (mock GL/worker)');
}
const args=process.argv.slice(2);if(args.length)for(const p of args)run(engine(p),path.basename(p));else run(engine(), 'source');
