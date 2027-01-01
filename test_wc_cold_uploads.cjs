// Actual repository source packs, mock WebGL upload instrumentation; no FPS claim.
const fs=require('node:fs'),zlib=require('node:zlib'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto'),path=require('node:path');
const root=__dirname,src=n=>fs.readFileSync(path.join(root,n),'utf8'),asset=n=>zlib.gunzipSync(fs.readFileSync(path.join(root,n)));
const buf=b=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength),sha=v=>crypto.createHash('sha256').update(Buffer.from(v.buffer,v.byteOffset,v.byteLength)).digest('hex');
const wait=()=>new Promise(r=>setTimeout(r,15));
(async()=>{
 const original=asset('wc_original_assets.pack.gz');let uploads=0,bytes=0,boundBuffer=null;const draws=[];
 const c=vm.createContext({console,Math,TextDecoder,Map,Float32Array,Uint8Array,DataView,fetch:async()=>({ok:true,arrayBuffer:async()=>buf(original)}),quality:3,fps:1,white:[1,1,1],bound:null,wcHouseVertices:(_a,v)=>v,wcDrawOriginalEntrance:()=>{},gl:{ARRAY_BUFFER:1,STATIC_DRAW:2,createBuffer(){return{}},bindBuffer(_,b){boundBuffer=b},bufferData(_,v){uploads++;bytes+=v.byteLength;boundBuffer.hash=sha(v);boundBuffer.bytes=v.byteLength;}},draw:m=>draws.push(m)});
 vm.runInContext(src('wc_original_assets.js')+';wcTreeLeafBind=()=>true;',c);
 assert(await c.wcOriginalLoad());
 const metas=c.wcOriginalPack.meta,world={chunks:[],detailChunks:[]};assert.equal(metas.length,45);
 // Actual registered home surroundings, source identity chosen once.
 const mesh={};c.wcRegisterHouse(mesh,10,0,10,10,9,10,0,true);c.wcRegisterTree(mesh,8,0,5,3);
 world.chunks.push({x:0,z:0,m:mesh});
 c.wcOriginalColdFrame(world,{x:0,z:0});assert(uploads<=1);
 assert.equal(c.wcFurnitureTier(3,1),3);assert.equal(c.wcFurnitureTier(3,60),3);assert.equal(c.wcFurnitureTier(2,1),2);assert.equal(c.wcFurnitureTier(1,60),1);
 for(const m of metas)c.wcOriginalColdDemand(m,1);
 const first=uploads;c.wcOriginalColdFrame(world,{x:0,z:0},false);assert.equal(uploads,first,'global source upload gate');
 for(let i=0;i<60;i++){let before=uploads;c.wcOriginalColdFrame(world,{x:0,z:0});assert(uploads-before<=1);if(c.wcOriginalGPU.size===metas.length)break;}
 assert.equal(c.wcOriginalGPU.size,metas.length,'eventual original source readiness');
 assert.equal(uploads,metas.length);assert.equal(bytes,metas.reduce((n,m)=>n+m.count*40,0));
 for(const m of metas){const model=c.wcOriginalGPU.get(m.name);assert.equal(model.b.hash,sha(c.wcOriginalVertices(m)));assert.equal(model.n,m.count);assert.strictEqual(c.wcOriginalColdDemand(m,0),model);}
 c.wcOriginalColdFrame(world,{x:0,z:0});assert.equal(uploads,metas.length);
 const h=mesh.wcOriginal[0];assert.strictEqual(c.wcOriginalHouseChoice(h,h.w,h.d),c.wcOriginalHouseChoice(h,h.w,h.d));
 console.log('PASS actual original pack',metas.length,'models',bytes,'bytes, one cold model/upload per frame, identical geometry, fixed tiers, stable cached identity');
 global.location={search:'?world=newcity'};
 const loads=[];global.Image=class{set src(v){loads.push(v);queueMicrotask(()=>this.onload());}};
 global.fetch=async p=>{const name=p.split('?')[0].split('/').pop();loads.push(name);return{ok:true,arrayBuffer:async()=>buf(asset('human-v3/'+name+'.gz'))};};
 let gpuUploads=0,gpuBytes=0;
 const gl=new Proxy({getUniformLocation:()=>({}),getAttribLocation:()=>1,createBuffer:()=>({}),createTexture:()=>({}),bufferData:(_,v)=>{gpuUploads++;gpuBytes+=v.byteLength;}},{get:(t,k)=>t[k]??(()=>{})});
 const Module=require('node:module'),mod=new Module(path.join(root,'wc_human_v3_runtime.js'),module);mod.filename=path.join(root,'wc_human_v3_runtime.js');mod.paths=module.paths;mod._compile(src('wc_human_v3_runtime.js'),mod.filename);
 const H=mod.exports,A={p:1,n:2,c:3,m:4},U={};
 const ids=['ref-f00','ref-f01','ref-f02','ref-m00','ref-m01','ref-m02'];
 H.beginFrame();for(const id of ids)assert.equal(H.lodModel(id,gl,{},A,U),null);
 await wait();await wait();
 const ready=new Map();
 for(let frame=0;frame<14&&ready.size<ids.length;frame++){
  H.beginFrame();const before=gpuUploads,prev=ready.size;
  for(const id of ids){const m=H.lodModel(id,gl,{},A,U);if(m){if(ready.has(id))assert.strictEqual(m,ready.get(id));ready.set(id,m);}}
  assert(ready.size-prev<=2,'more than 2 new ready source LODs in one frame');
  assert(gpuUploads-before<=4,'more than two single-part source LOD uploads in one frame');
  await wait();
 }
 assert.equal(ready.size,ids.length);
 for(const [id,m] of ready){assert(m.lod&&m.name===id);assert.strictEqual(H.lodModel(id,gl,{},A,U),m);}
 const count=gpuUploads;H.beginFrame();for(const id of ids)H.lodModel(id,gl,{},A,U);assert.equal(gpuUploads,count);
 // Two full requests decode, but remain in two in-flight slots until
 // distinct frame uploads. No new LOD upload on a full-body upload frame.
 H.beginFrame();for(const id of ['ref-f00','ref-m00'])assert.equal(H.model(id,gl,{},A,U),null);
 await wait();await wait();const initial=gpuUploads;
 H.beginFrame(true);assert.equal(H.coldRemaining(),0);assert.equal(gpuUploads,initial,'blocked global source frame');
 H.beginFrame();assert.equal(H.coldRemaining(),0);await wait();
 let firstFull=['ref-f00','ref-m00'].filter(id=>H.model(id,gl,{},A,U));
 assert.equal(firstFull.length,1);assert(gpuUploads>initial);
 const mid=gpuUploads;assert.equal(H.lodModel('ref-f03',gl,{},A,U),null);assert.equal(gpuUploads,mid);
 H.beginFrame();assert.equal(H.coldRemaining(),0);await wait();
 assert(['ref-f00','ref-m00'].every(id=>H.model(id,gl,{},A,U)));assert(gpuUploads>mid);
 H.beginFrame();H.lodModel('ref-f03',gl,{},A,U);await wait();assert(H.lodModel('ref-f03',gl,{},A,U));console.log('PASS actual reference human packs: six stable LOD identities, max 2 cold model uploads/frame, one full body per separate frame, no resident downgraded; upload bytes',gpuBytes);
})().catch(e=>{console.error(e);process.exit(1);});
