const assert=require('node:assert/strict'),fs=require('fs'),zlib=require('zlib'),path=require('path');
const R=require('./wc_human_v3_runtime.js'),root=path.join(__dirname,'human-v3');
function read(name){let p=path.join(root,name+'.whv.gz'),b=fs.existsSync(p)?fs.readFileSync(p):Buffer.concat(Array.from({length:8},(_,i)=>fs.readFileSync(p+`.part${String(i).padStart(2,'0')}`)));return zlib.gunzipSync(b);}
function decode(b){return R.decode(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength));}
const motion=decode(read('motion')),clips=motion.meta.clips;
const lm=read('ref-lod'),lz=lm.readUInt32LE(4),lh=JSON.parse(lm.slice(8,8+lz));
function load(id,lod=false){if(!lod)return decode(read(id));const [off,len]=lh.models[id];return decode(lm.subarray(8+lz+off,8+lz+off+len));}
let total=0,maxRemaining=0,maxLift=0;
for(const id of ['milo','niko','claude','ref-m00','ref-f00','ref-m04','ref-f05','ref-m18','ref-f16'])for(const lod of id.startsWith('ref-')?[false,true]:[false]){
 const o=load(id,lod),points=new Map(),vertices=[];for(const p of o.meta.parts){const data=new Uint8Array(o.buffer,o.base+p.offset,p.vertices*32);R.collectSupport(data,points);const d=new DataView(data.buffer,data.byteOffset,data.byteLength);for(let i=0;i<data.length;i+=32){if(d.getFloat32(i+4,true)>.28)continue;const sum=[26,27,28,29].reduce((s,k)=>s+d.getUint8(i+k),0);vertices.push([d.getFloat32(i,true),d.getFloat32(i+4,true),d.getFloat32(i+8,true),...Array.from({length:4},(_,j)=>d.getUint8(i+22+j)*16),...Array.from({length:4},(_,j)=>d.getUint8(i+26+j)/sum)]);}}
 const model={scale:o.meta.scale,support:new Float32Array([...points.values()].flat())};
 for(const c of clips.filter(x=>['idle','walk','run','sneak'].includes(x.name))){for(let f=0;f<c.frames;f++){
  const mat=new Float32Array(motion.buffer,motion.base+c.offset+f*288*4,288),exact=vertices.reduce((low,p)=>{let y=0;for(let j=0;j<4;j++){let a=p[3+j],w=p[7+j];y+=w*(mat[a+1]*p[0]+mat[a+5]*p[1]+mat[a+9]*p[2]+mat[a+13]);}return Math.min(low,y*model.scale);},Infinity);
  global.window={wcV3GeoOffset:()=>.15};const lift=R.worldY(0,model,{},c.name,mat,[1,1,1],0,0)-.15;
  // Compare exact full-mesh shoe min against sampled support (and never drag an airborne shoe down).
  assert(lift>=-1e-8&&lift<=.180001); if(exact>=0)assert(lift<.00001);maxRemaining=Math.max(maxRemaining,-(exact+lift));maxLift=Math.max(maxLift,lift);
  assert(R.worldY(.36,model,{seated:true,driving:true},'carDriver',mat,[.7,.7,.7],0,0)===.51);assert(R.worldY(.22,model,{jump:.5},'jump',mat,[1,1,1],0,0)===.37);
  assert(R.worldY(.12,model,{carPose:'carStep'},'carStep',mat,[1,1,1],0,0)===.27);assert(R.worldY(.05,model,{dead:true},'lie',mat,[1,1,1],0,0)===.2);
  global.window={wcV3GeoOffset:()=>0};assert(Math.abs(R.worldY(0,model,{},c.name,mat,[1,1,1],0,0)-lift)<1e-7); total++;
 }}
 console.log(id,lod?'LOD':'near','support samples',points.size);
}
assert(maxRemaining<.015,`remaining penetration ${maxRemaining}`);console.log('PASS',total,'actual motion frames; max shoe penetration',maxRemaining,'max contact correction',maxLift,'sidewalk +0.15 exactly, car seat/jump/entry/ragdoll offsets unchanged apart from terrain');
