const fs=require('fs'),vm=require('vm'),assert=require('assert');const src=fs.readFileSync(0,'utf8');
const part=(a,b)=>{let x=src.indexOf(a),y=src.indexOf(b,x+a.length);assert(x>=0&&y>x,[a,b]);return src.slice(x,y)};
const fits=JSON.parse(part('const wcMoreSourceFits=',';').slice('const wcMoreSourceFits='.length));
const cx={console,Math,performance:{now:()=>1000},wcMoreVehicleFit:k=>fits[k],wcMoreSourceKey:c=>c.key,wcTrafficCabinView:c=>({d:c.dView||0,visible:c.visible!==false}),wcTrafficCabinKey:c=>c.key,wcTrafficRoster:(c,k)=>Array.from({length:fits[k].seatCount},(_,i)=>({i})),D:(a,b)=>Math.hypot(a.x-b.x,a.z-b.z),actor:()=>({x:0,z:0}),car:null,window:{wcV3DrawCabinOccupant:(c,p,k,n)=>calls.push({p:p.i,k,n})}};let calls=[];
vm.createContext(cx);vm.runInContext(part('function wcCabinDetailNear(c){','// Cabin presentation uses')+'\nthis.traffic=wcTrafficDrawCabin;',cx);
let n=0;
for(const [key,f] of Object.entries(fits)){
 for(const geoTraffic of [false,true])for(const dView of [3,20,90])for(const fps of [4,60])for(const quality of [0,4]){
  const c={key,geoTraffic,dView,mode:'traffic',x:dView,z:0};cx.fps=fps;cx.quality=quality;calls=[];assert(cx.traffic(c));assert(calls.length>=1);assert(calls.every(q=>q.n===(dView<14)));if(dView===3)assert.equal(calls.length,f.seatCount);
  c.mode='entry';c.wcCabinApproachOccupied=true;calls=[];assert(cx.traffic(c));assert(calls.length>=1);c.wcCabinApproachOccupied=false;assert(!cx.traffic(c));n++;
 }
}
assert(src.includes('if(!wcAuthorNearReady(wcMoreSourceKey(c)))return;const frame=wcCabinMotionFrame')||src.includes('if(!wcAuthorNearReady(wcMoreSourceKey(c)))return;\n const frame=wcCabinMotionFrame'));
const anchor=part('human=function(p,phase=0,kind=0,tilt=0){\n  if(vehicleEntry','\n  const own=p===player,');
const inline=anchor.replace('human=function(p,phase=0,kind=0,tilt=0){','function renderEntry(p,phase=0,kind=0,tilt=0){')+'\n return "outside";\n}';
let state,used=[];const v={Math,wcMoreSourceKey:c=>c.key,wcMoreVehicleFit:k=>fits[k],modelAt:()=>({name:'hero'}),wcCabinDetailedModel:(p,near)=>{assert(near);return {name:'original'}},selection:0,wcTrafficCabinFit:(k,m,p)=>({driver:true,x:0,y:.3,z:0,footLift:0}),wcCabinMotionSkin:(m,p,c,f,s,k)=>used.push({m:m.name,k,seated:s.seated}),performance:{now:()=>1000}};
v.player={};vm.createContext(v);vm.runInContext(inline+'\nthis.render=renderEntry;',v);
let stages=0;
for(const [key,fit] of Object.entries(fits)){
 const c={key,x:0,z:0,a:.7},driver={};v.vehicleEntry={c,driver,pPose:'carStep',t:3,walkTime:1};
 const place=(p,side)=>Object.assign(p,{x:Math.cos(c.a)*side,z:-Math.sin(c.a)*side});
 for(const p of [v.player,driver]){
  place(p,fit.dimensions[0]*.25);used=[];assert.equal(v.render(p),undefined);assert.equal(used[0].seated,true);assert.equal(used[0].k,key);
  place(p,fit.dimensions[0]*.5+.25);used=[];assert.equal(v.render(p),'outside');assert.equal(used.length,0);stages++;
 }
 // Wurst Family lacks pPose; its shorter legacy entry timing still uses the measured fit.
 v.vehicleEntry.pPose=undefined;place(v.player,fit.dimensions[0]*.25);used=[];assert.equal(v.render(v.player),undefined);assert.equal(used[0].seated,true);
}
console.log(JSON.stringify({genuineFamilies:Object.keys(fits).length,trafficCases:n,insideOutsideStages:stages,qualityAndFPSIndependent:true}));
const qx={MAX_MODELS:2,cache:new Map(),queue:[],coldSerial:1,sourceReferenceActive:false,failed:false,performance:{now:()=>1},init:()=>{},preload:()=>{},pump:()=>{},motion:true};
vm.createContext(qx);vm.runInContext(part('function model(id,gl,prog,A,U,requestedPriority=0){','function lodModel(')+'\nthis.get=model;',qx);
for(let i=0;i<4;i++)qx.get('ordinary-'+i,0,0,0,0);
assert.deepEqual(qx.queue,['ordinary-0','ordinary-1','ordinary-2','ordinary-3']);
qx.get('cabin',0,0,0,0,45);assert.equal(qx.queue[0],'cabin');assert.equal(qx.queue.length,4);assert(!qx.cache.has('ordinary-3'));
qx.get('ordinary-1',0,0,0,0,45);assert.equal(qx.queue[0],'ordinary-1');assert.equal(qx.cache.get('ordinary-1').priority,45);
qx.get('milo',0,0,0,0);assert.equal(qx.queue[0],'milo');assert.equal(qx.cache.get('milo').priority,100);assert.equal(qx.queue.length,4);
console.log('PASS bounded high-resolution cabin source priority; protagonist priority stays 100');
const queuedPolicy=src.includes('const wcHumanMipApproved='),texPart=queuedPolicy?part('const wcHumanMipApproved=','// The original female eye atlas'):part('function image(path){','// The original female eye atlas');
function runTexture(width,height,coldActive=false){
 const calls=[];const gl={TEXTURE0:33984,TEXTURE_2D:3553,ACTIVE_TEXTURE:34016,UNPACK_FLIP_Y_WEBGL:37440,UNPACK_PREMULTIPLY_ALPHA_WEBGL:37441,RGBA:6408,UNSIGNED_BYTE:5121,TEXTURE_MIN_FILTER:10241,LINEAR:9729,LINEAR_MIPMAP_LINEAR:9987,TEXTURE_MAG_FILTER:10240,TEXTURE_WRAP_S:10242,TEXTURE_WRAP_T:10243,CLAMP_TO_EDGE:33071,createTexture:()=>({}),getParameter:p=>p===34016?33984:false,deleteTexture:()=>{},activeTexture:()=>{},bindTexture:()=>{},pixelStorei:()=>{},texImage2D:()=>calls.push('allocate'),texSubImage2D:()=>calls.push('row'),texParameteri:(...a)=>calls.push(a),generateMipmap:()=>calls.push('mip')};
 const q={gpu:{gl},textures:new Map(),BASE:'/',coldActive,coldImages:[],coldImageBusy:false,createImageBitmap:async()=>({close(){}}),Image:class{constructor(){this.width=width;this.height=height;}set src(v){this.onload();}}};
 vm.createContext(q);vm.runInContext(texPart+'\nthis.image=image;'+(queuedPolicy?'this.step=wcHumanImageStep;':''),q);const t=q.image('source.jpg');return {calls,t,q};
}
(async()=>{
 for(const [w,h] of [[1024,1024],[1000,1024]]){
  const direct=runTexture(w,h);assert(direct.t.ready);assert.equal(direct.calls.includes('mip'),w===1024);
  if(queuedPolicy){
   const {calls,t,q}=runTexture(w,h,true);assert(!t.ready);assert.equal(q.coldImages.length,1);let steps=0;
   while(!t.ready&&steps++<20){assert(!calls.includes('mip'));await q.step();}
   assert(t.ready&&!t.error);assert.equal(q.coldImages.length,0);assert.equal(calls.includes('mip'),w===1024);assert(calls.includes('row'));
   if(w===1024)assert(calls.indexOf('mip')>calls.lastIndexOf('row'));
  }
 }
 console.log('PASS source atlas trilinear filtering only WebGL1-valid power of two, actual queued sampler publish only after final source row');
})().catch(err=>{console.error(err);process.exit(1)});
