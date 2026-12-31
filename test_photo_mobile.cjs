const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const script=fs.readFileSync(__dirname+'/wc_photo_runtime.js','utf8');
async function run({desktop,max,quality=2,fetchFails=[],uploadFails=[]}){
 const requests=[],deletes=[],slots=[],dims=[],states=[];
 let pendingVersion='',failUpload=false;
 const gl={MAX_TEXTURE_SIZE:1,UNPACK_FLIP_Y_WEBGL:2,TEXTURE0:100,TEXTURE_2D:10,RGBA:11,UNSIGNED_BYTE:12,NO_ERROR:0,TEXTURE_WRAP_S:13,TEXTURE_WRAP_T:14,CLAMP_TO_EDGE:15,TEXTURE_MIN_FILTER:16,TEXTURE_MAG_FILTER:17,LINEAR_MIPMAP_LINEAR:18,LINEAR:19,getParameter:k=>k===1?max:true,createTexture:()=>({fresh:true}),activeTexture:x=>slots.push(x),bindTexture(){},pixelStorei(){},texImage2D(...a){dims.push([a.at(-1).width,a.at(-1).height]);},texParameteri(){},generateMipmap(){},getError:()=>failUpload?1:0,deleteTexture:t=>deletes.push(t)};
 class Image{set src(s){const v=s.split('/')[2].split('-').at(-1);requests.push(v);pendingVersion=v;const size=v==='v5'||v==='v4'||v==='v3'?[4096,4096]:v==='v2'?[2048,4096]:[2048,2048];[this.width,this.height]=size;
 Promise.resolve().then(()=>fetchFails.includes(v)?this.onerror():this.onload());}}
 const c=vm.createContext({gl,Image,quality,navigator:desktop?{maxTouchPoints:0}:{maxTouchPoints:5,deviceMemory:4},console:{warn(){}},window:{}});vm.runInContext(script,c);
 const original=[{old:true},{old:true}],s={tex:original};
 for(let i=0;i<8;i++){
  c.wcPhotoStart(s);await new Promise(resolve=>setImmediate(resolve));
  if(s.photoState==='decoded'){
   failUpload=uploadFails.includes(s.photoVersion);const before=s.tex;c.wcPhotoUpload(s);states.push([pendingVersion,s.photoState,s.photoLevel]);if(failUpload)assert.equal(before,s.tex,'prior atlas retained');
  }
  if(s.photoState==='photo'||s.photoState==='fallback')break;
 }
 return {requests,states,s,deletes,slots,window:c.window,dims}
}
(async()=>{
 let r=await run({desktop:true,max:4096});assert.equal(r.s.photoVersion,'v5');assert.equal(r.s.photoLevel,6);assert.deepEqual(r.dims,[[4096,4096],[4096,4096]]);assert.equal(r.window.wcPhotoMaterialStatus,'photo-source-sky-full');
 r=await run({desktop:true,max:4096,quality:1});assert.equal(r.s.photoVersion,'v5m');assert.equal(r.s.photoLevel,6);assert(!r.requests.includes('v5'));
 r=await run({desktop:true,max:4096,quality:0});assert.equal(r.s.photoVersion,'v5m');
 r=await run({desktop:false,max:4096});assert.equal(r.s.photoVersion,'v5m');assert.equal(r.s.photoLevel,6);assert.deepEqual(r.dims,[[2048,2048],[2048,2048]]);assert(!r.requests.includes('v5'));
 r=await run({desktop:false,max:2048});assert.equal(r.s.photoVersion,'v5m');assert.equal(r.s.photoLevel,6);
 r=await run({desktop:true,max:4096,uploadFails:['v5']});assert.equal(r.s.photoVersion,'v5m');assert.equal(r.s.noPhotoV5,true);assert.equal(r.s.photoLevel,6);
 r=await run({desktop:false,max:4096,fetchFails:['v5m']});assert.equal(r.s.photoVersion,'v4m');assert.equal(r.s.photoLevel,5);assert.equal(r.s.noPhotoV5m,true);
 r=await run({desktop:false,max:2048,uploadFails:['v5m','v4m']});assert.equal(r.s.photoVersion,'v1');assert.equal(r.s.photoLevel,2);assert.equal(r.s.noPhotoV4m,true);
 r=await run({desktop:true,max:4096,fetchFails:['v5','v5m']});assert.equal(r.s.photoVersion,'v4');assert.equal(r.s.photoLevel,5);
 assert(r.slots.every(x=>[100,102,103].includes(x)));
 console.log('PASS source sky 4K & compact 2K; fetch and upload fallback to v4/v4m/legacy; unchanged sampler slots');
})().catch(e=>{console.error(e);process.exit(1)});
