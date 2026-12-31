const assert=require('assert'),fs=require('fs'),zlib=require('zlib'),vm=require('vm'),path=require('path');
global.location={search:'?world=newcity'};
const root=process.argv[2]||process.cwd();
const paths=[];
global.fetch=async (url)=>{
 const name=url.split('/').pop();paths.push(name);
 const b=zlib.gunzipSync(fs.readFileSync(path.join(root,'human-v3',name+'.gz')));
 return {ok:true,arrayBuffer:async()=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)}
};
global.Image=class {set src(v){paths.push(v.split('/').pop());queueMicrotask(()=>this.onload());}};
let count=0;const gl=new Proxy({getUniformLocation:()=>({}),getAttribLocation:()=>1,createBuffer:()=>({}),createTexture:()=>({}),drawElements:()=>++count}, {get:(t,k)=>t[k]??(()=>{})});
const R=require(path.join(root,'wc_human_v3_runtime.js'));
const A={p:1,n:2,c:3,m:4},U={};const sleep=()=>new Promise(r=>setTimeout(r,20));
(async()=>{
 const ids=new Set();
 for(let i=0;i<102;i++){const id='npc-'+String(i).padStart(3,'0'),ref=R.referenceModelId(id);assert(ref.startsWith(i<51?'ref-f':'ref-m'));ids.add(ref);assert(R.referenceModelId(id)===ref);}
 assert(ids.size===8);assert(R.referenceModelId('police-000')==='ref-p00');assert(R.referenceModelId('milo')==='milo');
 for(const id of ['npc-000','npc-001','npc-002','npc-003','npc-051','npc-052','npc-053','npc-054','police-000','police-025','police-026']){
  let lo;for(let i=0;i<10&&!lo;i++){lo=R.lodModel(id,gl,{},A,U);await sleep();}
  assert(lo&&lo.lod&&lo.name===R.referenceModelId(id));assert(lo.gpu.parts.length===1);
  assert(lo.gpu.parts[0].indices/3<3000);assert(lo.gpu.parts[0].tex.ready);
  R.render(lo,{},{speed:1,time:1},[0,0,0,0,[1,1,1],0,0]);
  let hi;for(let i=0;i<10&&!hi;i++){hi=R.model(id,gl,{},A,U);await sleep();}
  assert(hi&&!hi.lod&&hi.name===R.referenceModelId(id));assert(hi.gpu.parts[0].indices/3>18000);
  R.render(hi,{},{speed:1,time:1},[0,0,0,0,[1,1,1],0,0]);
 }
 assert(count===22);
 const before=count;
 const drivers=vm.createContext({window:{},WCHumanV3:R,gl,prog:{},A,U,performance:global.performance,car:{},player:{},bound:null});
 vm.runInContext(fs.readFileSync(path.join(root,'wc_human_v3_bridge.js'),'utf8'),drivers);
 const npcDriver={identity:{seed:447}};
 drivers.window.wcV3DrawDriver(npcDriver,0,.2,0,0,1);
 assert(count===before+1);
 console.log("PASS actual driver bridge renders the loaded genuine source LOD in seated mode");assert.equal(paths.filter(p=>p==='ref-lod.whv').length,1);assert.equal(paths.filter(p=>p==='ref-police-lod.whv').length,1);assert.equal(paths.filter(p=>p==='motion.whv').length,1);
 assert(paths.every(p=>!p.includes('npc-')));console.log('PASS 102 stable civilian IDs -> 8 genuine source models; all 11 near+far loaded, textured and drawn in actual runtime (mock GL).');
})().catch(err=>{console.error(err);process.exit(1)});
