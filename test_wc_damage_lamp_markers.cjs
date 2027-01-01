const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),zlib=require('node:zlib'),assert=require('node:assert/strict'),crypto=require('node:crypto');
// Test exact emitted body/overlay draws using actual original packed source
// car meshes. CPU draw/geometry regression, not live GPU pixels.
const root=process.env.WC_TEST_ASSETS||__dirname;
const near=Object.fromEntries(JSON.parse(fs.readFileSync(path.join(root,'wc_texcar_manifest.json'),'utf8')).vehicles.map(v=>[v.key,v.triangles]));
const mid=Object.fromEntries(JSON.parse(fs.readFileSync(path.join(root,'wc_texcar_mid_manifest.json'),'utf8')).map(o=>[o.key,o.triangles]));
const files=[];
for(const k of Object.keys(near))for(const level of ['near','mid','tiny']){
 const name=level==='near'&&['sedan','suv'].includes(k)?'wc_reference_'+k:'wc_morecar_'+k+'_'+level;
 files.push({k,level,uv:false,name:name+'.bin.gz'});
 if(level!=='tiny')files.push({k,level,uv:true,name:'wc_texcar_'+k+'_'+level+'.bin.gz'});
}
function read(o){
 const bytes=zlib.gunzipSync(fs.readFileSync(path.join(root,o.name))),d=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),step=o.uv?15:14,end=o.uv?(o.level==='near'?near:mid)[o.k]*3*step:bytes.length;
 assert(end<=bytes.length&&end%step===0);
 const v=new Float32Array(end/step*10);
 for(let i=0,j=0;i<end;i+=step,j+=10)v.set([d.getInt16(i,true)*.001,d.getInt16(i+2,true)*.001,d.getInt16(i+4,true)*.001,d.getInt8(i+6)/127,d.getInt8(i+7)/127,d.getInt8(i+8)/127,o.uv?d.getUint16(i+9,true)/65535:d.getUint8(i+9)/255,o.uv?d.getUint16(i+11,true)/65535:d.getUint8(i+10)/255,o.uv?-1:d.getUint8(i+11)/255,d.getUint16(i+step-2,true)*.01],j);
 return v;
}
const anchors=[[-.53,.50,2.18],[.53,.50,2.18],[-.54,.49,-2.18],[.54,.49,-2.18],[-.30,.49,-2.18],[.30,.49,-2.18],[-.67,.63,-2.18],[-.67,.63,2.18],[.67,.63,-2.18],[.67,.63,2.18]];
const close=(a,b,why)=>assert(Math.abs(a-b)<2e-6,why+' '+a+' vs '+b);
const sha=v=>crypto.createHash('sha256').update(Buffer.from(v.buffer,v.byteOffset,v.byteLength)).digest('hex');
function worldPoint(a,pose){
 const [x,y,z]=a,[X,Y,Z,yaw,pitch,roll]=pose,sp=Math.sin(pitch),cp=Math.cos(pitch),sr=Math.sin(roll),cr=Math.cos(roll),sy=Math.sin(yaw),cy=Math.cos(yaw);
 const A=cr*x-sr*cp*y+sr*sp*z,B=sr*x+cr*cp*y-cr*sp*z,C=sp*y+cp*z;
 return [X+cy*A+sy*C,Y+B,Z-sy*A+cy*C];
}
for(const p of process.argv.slice(2)){
 const js=fs.readFileSync(p,'utf8'),bs=js.indexOf('function ivBase_drawCarDamage(o){'),be=js.indexOf('// Airport forecourt',bs),ls=js.indexOf('let extraLamp=null;'),le=js.indexOf('function extraNearbyProp(){',ls),ds=js.indexOf('function wcMoreDeform('),de=js.indexOf('let wcMoreDamageWorker=',ds);
 assert(bs>=0&&be>bs&&ls>=0&&le>ls&&ds>=0&&de>ds,'actual installed deformation, body pose and lamp overlay functions');
 let model=null,draws=[],levels=[0,0,0,0],n=0;
 const lamp={kind:'lamp'};
 class Mesh{constructor(){this.v=[];}ell(x,y,z,rx,ry,rz){assert(rx<=.075&&ry<=.025&&rz<=.010,"compact rounded source light, no floating block");}upload(){return lamp;}}
 const ctx=vm.createContext({Math,Float32Array,Mesh,clock:2,performance:{now:()=>1000},extra:{lights:true,signal:2},car:null,vehicleEntry:null,unit:[1,1,1],actor:()=>({}),D:()=>0,
 damageLevels:()=>levels,wcDrawCarOccupant:()=>{},wcCabinRenderBody:()=>{},modelForCar:()=>model,cc95CarSink:o=>o.sink||0,cc94Lift:o=>o.lift||0,cc94Roll:o=>o.landingRoll||0,cc93Smoke:()=>{},
 clamp:(x,a,b)=>Math.max(a,Math.min(b,x)),mix:(a,b,t)=>a+(b-a)*t,draw:(...args)=>draws.push(args),
 wcVehicleUpload:b=>({b:++n,wcGlass:{b:++n},cc99Vertices:new Float32Array(b.v)}),wcMoreCopySourceTexture:(base,m)=>{if(base.wcSourceTexture)m.wcSourceTexture=base.wcSourceTexture;return m;}});
 vm.runInContext(js.slice(js.indexOf('const wcMoreSourceFits='),js.indexOf('const wcMoreSpecial='))+js.slice(ds,de)+js.slice(ls,le)+js.slice(bs,be)+'\nthis.paint=ivBase_drawCarDamage;this.lamps=extraDrawCar;this.makeDamage=wcMoreBuildDamage;this.deform=wcMoreDeform;this.marker=typeof wcMoreDamageLampPoint===\'function\'?wcMoreDamageLampPoint:null;',ctx);
 // A small non-degenerate source-marker triangle exercises the exact existing
 // deformation field independently of the cache helper and renderer code.
 function expectedLocal(a,key,damage){
  const v=new Float32Array(30);
  for(let i=0;i<3;i++){v[10*i]=a[0]+(i===1?.001:0);v[10*i+1]=a[1]+(i===2?.001:0);v[10*i+2]=a[2];v[10*i+4]=1;}
  const q=ctx.deform(v,v.length,key,{levels:damage,flat:0,burn:false},false);return [q[0],q[1],q[2]];
 }
 let anchorCases=0,frontMove=Infinity,rearMove=Infinity;
 function render(o,damage,key){
  draws=[];ctx.car=o;ctx.paint(o);
  const c=draws.find(a=>a[0]===model);assert(c,'selected original source model actually drawn');
  const lamps=draws.filter(a=>a[0]===lamp);assert.equal(lamps.length,10,'existing braking/reverse/head/hazard lamp count');
  const pose=[c[1],c[2],c[3],c[4],c[7]||0,c[10]||0];
  for(let i=0;i<anchors.length;i++){
   const name=i<2?"LampHead":i<4?"LampTail":i<6?null:"Amber",a=anchors[i],src=name&&model.wcMoreFit?.lamps?.[name]?.[(a[0]<0?-1:1)+":"+(a[2]>0?1:-1)],point=src||a;let local=damage?expectedLocal(point,key,damage):point;if(model.wcMoreFit){const f=model.wcMoreFit.body;local=[local[0]*f[0]+f[2],local[1]*f[1],local[2]];}const world=worldPoint(local,pose);
   for(let j=0;j<3;j++)close(lamps[i][j+1],world[j],key+' actual displayed damaged lamp marker '+i+' xyz'+j);
   close(lamps[i][7]||0,pose[4],'lamp tilt');close(lamps[i][10]||0,pose[5],'lamp roll');
   anchorCases++;
  }
 }
 for(const source of files){
  const v=read(source),srcHash=sha(v),base={wcMoreKey:source.k,wcMoreLevel:source.level,wcMoreExteriorVertices:v.length/10,cc99Vertices:v,...(source.uv?{wcSourceTexture:{texture:{}}}:{})};
  const o={x:5,z:7,a:.83,v:-3,t:[.15,.42,.71],braking:true,cc77Susp:{v:-3,p:0,r:0,t:1000}};
  // Original healthy appearance exactly unchanged.
  model=base;render(o,null,source.k);
  // The actual source lens remains visible in daylight; traffic cosmetic
  // headlight emitters are enabled only in darkness/rain, not white cubes.
  ctx.car=null;ctx.SUN=[0,.8,0];ctx.rainMode=0;const traffic={...o,mode:'traffic'};draws=[];ctx.lamps(traffic,0,0,0,model);const day=draws.filter(a=>a[0]===lamp).length;ctx.SUN=[0,.05,0];draws=[];ctx.lamps(traffic,0,0,0,model);assert.equal(draws.filter(a=>a[0]===lamp).length,day+2);ctx.SUN=undefined;
  const frontState={levels:[3,0,0,0],flat:0,burn:false};model=ctx.makeDamage(base,frontState);const damagedHash=sha(model.cc99Vertices);
  render(o,frontState.levels,source.k);
  assert(ctx.marker,'actual marker cache helper installed');
  const front=ctx.marker(model,...anchors[0]);frontMove=Math.min(frontMove,anchors[0][2]-front[2]);
  assert(front[2]<anchors[0][2]-.20,'moderate front damage moves lamp away from intact bumper location');
  // Simulate newer panel report while still displaying prior cached model:
  // its markers must remain on the actual older mesh, not on unseen damage.
  frontState.levels[0]=6;o.panelDamage=[55,0,0,0];assert.equal(model.wcMoreLampLevels[0],3);
  Object.assign(o,{airY:.40,airPitch:.20,airRoll:.05,airborne:true});render(o,[3,0,0,0],source.k);
  assert(sha(model.cc99Vertices)===damagedHash,'marker generation never edits damaged source geometry');
  assert.equal(model.wcMoreLampMarkers.size,source.k==='sport'?7:['black','luxury'].includes(source.k)?9:source.k==='hyper'?11:10,'ten displayed marker positions plus separate generic Hyper test anchor cached');
  for(let i=0;i<50;i++)ctx.marker(model,i*.01,.45,2.18);
  assert(model.wcMoreLampMarkers.size<=12,'bounded marker cache');
  // Rear + side dents, source sidewall-only flat and full repair.
  model=ctx.makeDamage(base,{levels:[0,3,2,4],flat:0,burn:false});
  render(o,[0,3,2,4],source.k);
  const rear=ctx.marker(model,...anchors[2]);rearMove=Math.min(rearMove,rear[2]-anchors[2][2]);
  assert(rear[2]>anchors[2][2]+.20,'moderate rear deformation moves its lamp');
  model=ctx.makeDamage(base,{levels:[0,0,0,0],flat:2,burn:false});assert(!model.wcMoreLampLevels);render(o,null,source.k);
  model=base;render(o,null,source.k);assert(sha(v)===srcHash,'original source geometry preserved');
 }
 assert(frontMove>.2&&rearMove>.2);
 // Existing real damage-group cutoff unaffected.
 const o={x:0,z:0,a:0,t:[1,1,1],v:-2,braking:true};ctx.car=o;levels=[3,3,0,0];draws=[];ctx.paint(o);assert.equal(draws.filter(a=>a[0]===lamp).length,0);
 console.log(path.basename(p),'PASS '+files.length+' original source variants, '+anchorCases+' actual rendered marker positions, minimum moderate front/rear displacement '+frontMove.toFixed(3)+'m/'+rearMove.toFixed(3)+'m; old displayed damage, pose, repair, tyre-only, cutoff and marker cache');
}
assert(process.argv.length>=3,'provide emitted engine scripts');
