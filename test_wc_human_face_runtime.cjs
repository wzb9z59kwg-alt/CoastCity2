/* Exercise the actual runtime on unchanged source model packs, including per-part
   texel uniforms, the distant LOD path and both direct/progressive texture routes.
   Mock only the GPU transport; texture dimensions and model geometry are genuine. */
const assert=require('assert'),fs=require('fs'),zlib=require('zlib'),vm=require('vm'),path=require('path');
const root=__dirname,assets=path.join(root,'human-v3');global.location={search:'?world=newcity'};
function rawPack(name){let file=path.join(assets,name+'.gz');let raw;if(fs.existsSync(file))raw=fs.readFileSync(file);else raw=Buffer.concat(fs.readdirSync(assets).filter(f=>f.startsWith(name+'.gz.part')).sort().map(f=>fs.readFileSync(path.join(assets,f))));return zlib.gunzipSync(raw);}
global.fetch=async(url)=>{const b=rawPack(url.split('?')[0].split('/').pop());return {ok:true,arrayBuffer:async()=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)}};
function dimensions(filename){const b=fs.readFileSync(path.join(assets,filename));if(b.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10])))return[b.readUInt32BE(16),b.readUInt32BE(20)];assert.equal(b.readUInt16BE(0),0xffd8);for(let p=2;p<b.length;){if(b[p++]!==255)continue;while(b[p]===255)p++;const marker=b[p++];if(marker===0xD9||marker===0xDA)break;if(marker===0x01||marker>=0xd0&&marker<=0xd7)continue;const n=b.readUInt16BE(p);if((marker>=0xc0&&marker<=0xcf)&&![0xc4,0xc8,0xcc].includes(marker))return[b.readUInt16BE(p+5),b.readUInt16BE(p+3)];p+=n;}throw new Error('unknown source image '+filename);}
class SourceImage{set src(v){[this.width,this.height]=dimensions(v.split('/').pop());queueMicrotask(()=>this.onload());}}
global.Image=SourceImage;
let face=[0,0,0,0],updates=[],draws=[];
const gl=new Proxy({getUniformLocation:(_p,n)=>n,getAttribLocation:()=>1,createBuffer:()=>({}),createTexture:()=>({}),getParameter:()=>0,uniform4f:(location,...values)=>{if(location==='wcHumanFaceDetail'){face=values;updates.push(values)}},drawElements:()=>draws.push([...face])},{get:(t,k)=>t[k]??(()=>{})});
const R=require(path.join(root,'wc_human_v3_runtime.js'));const A={p:1,n:2,c:3,m:4},U={};const sleep=()=>new Promise(r=>setTimeout(r,15));
async function loaded(id,lod=false){let v;for(let i=0;i<60&&!v;i++){v=(lod?R.lodModel:R.model)(id,gl,{},A,U);await sleep();}assert(v,id);return v;}
function partBounds(model){const b=rawPack(model.name+'.whv'),n=b.readUInt32LE(4),meta=JSON.parse(b.toString('utf8',8,8+n));return meta.parts.map(p=>{let lo=Infinity,hi=-Infinity;for(let i=0;i<p.vertices;i++){const y=b.readFloatLE(8+n+p.offset+32*i+4);lo=Math.min(lo,y);hi=Math.max(hi,y)}return [lo,hi,p.texture]});}
(async()=>{
 let eligible=0,excluded=0;
 for(const id of ['niko','claude','ref-m19','ref-f17']){
  const m=await loaded(id),bounds=partBounds(m),top=Math.max(...bounds.map(r=>r[1]));assert.equal(m.headTop,top);assert(!m.lod);
  updates=[];draws=[];R.render(m,{},{speed:0,time:1},[0,0,0,0,[1,1,1],0,0]);assert.equal(draws.length,bounds.length);
  for(let i=0;i<bounds.length;i++){
   const [lo,hi,file]=bounds[i],d=file?dimensions(file):[0,0],on=hi-lo>.09&&d[0]>=128&&d[1]>=128;
   if(on){assert.deepStrictEqual(draws[i],[top,1/d[0],1/d[1],1]);eligible++}else{assert.deepStrictEqual(draws[i],[0,0,0,0]);excluded++}
  }assert.deepStrictEqual(face,[0,0,0,0]);
 }
 assert(eligible>4&&excluded>4);
 const lo=await loaded('npc-000',true);updates=[];draws=[];R.render(lo,{},{speed:1,time:1},[0,0,0,0,[1,1,1],0,0]);assert(lo.lod&&updates.length===0);assert(draws.every(a=>a.every(x=>x===0)));
 // The main engine queues source textures progressively and records original
 // decoded width/height only after completion, with no partly ready texture.
 const c=vm.createContext({Image:SourceImage,createImageBitmap:async()=>({close(){}}),gl});
 vm.runInContext("const gpu={gl},BASE='/human-v3/',coldImages=[];let coldImageBusy=false;"+fs.readFileSync(path.join(root,'wc_geo_human_atlas_queue.js'),'utf8')+";this.q=coldImages;this.step=wcHumanImageStep;this.direct=wcHumanImageDirect;",c);
 const file='03dcd9039ad7fc2d.jpg',expected=dimensions(file),image=new SourceImage();image.onload=()=>{};image.src=file;const direct={},queued={ready:false};c.direct(direct,image);assert(direct.ready);assert.deepStrictEqual([direct.width,direct.height],expected);
 const job={t:queued,path:file,y:0,texture:null,el:null};c.q.push(job);await c.step();await sleep();assert(!queued.ready);for(let i=0;i<100&&!queued.ready;i++)await c.step();assert(queued.ready&&c.q.length===0);assert.deepStrictEqual([queued.width,queued.height],expected);
 console.log('PASS actual runtime source model head bounds and '+eligible+' full-detail/'+excluded+' excluded parts, no added distant LOD uniform calls, eye/texel guards and reset; direct and progressive source image dimensions exact.');
})().catch(err=>{console.error(err);process.exit(1)});
