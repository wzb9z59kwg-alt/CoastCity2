const assert=require('assert'),fs=require('fs'),zlib=require('zlib'),vm=require('vm');
let draw=0;const loads=[];
const gl=new Proxy({getUniformLocation:()=>({}),getAttribLocation:()=>1,createBuffer:()=>({}),createTexture:()=>({}),drawElements:()=>++draw}, {get:(t,k)=>t[k]??(()=>{})});
global.Image=class {set src(v){loads.push(v);queueMicrotask(()=>this.onload());}};
global.fetch=async (path)=>{
 loads.push(path);let name=path.split('?')[0].split('/').pop();let b=zlib.gunzipSync(fs.readFileSync('human-v3/'+name+'.gz'));
 return {ok:true,arrayBuffer:async()=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)};
};
const rt=require('./wc_human_v3_runtime.js');
(async()=>{
 const A={p:1,n:2,c:3,m:4},U={};
 for(const id of ['npc-000','npc-101','police-000','police-049']){
  assert.equal(rt.lodModel(id,gl,{},A,U),null);
  await new Promise(resolve=>setTimeout(resolve,10));
  const m=rt.lodModel(id,gl,{},A,U);assert(m&&m.lod&&m.name===id);assert(m.gpu.parts.length<=2);
  rt.render(m,{}, {speed:1,time:1}, [0,0,0,0,[1,1,1],0,0]);
  assert.strictEqual(rt.lodModel(id,gl,{},A,U),m);
 }
 assert(draw>=4&&draw<=8);assert.equal(loads.filter(p=>p.endsWith('npc-lod-atlas.png')).length,1);assert.equal(loads.filter(p=>p.split('?')[0].endsWith('motion.whv')).length,1);console.log('Modern LOD runtime loaded and rendered four group samples; mock GL only.');
})().catch(err=>{console.error(err);process.exit(1)});
