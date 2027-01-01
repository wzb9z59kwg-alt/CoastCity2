const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),zlib=require('node:zlib'),assert=require('node:assert/strict'),crypto=require('node:crypto');
// Actual installed body and lamp render functions, with a CPU draw spy. Verify
// rigid pose alignment for all original source car variants/LODs, not GPU pixels.
const root=process.env.WC_TEST_ASSETS||__dirname,uv=Object.fromEntries(JSON.parse(fs.readFileSync(path.join(root,'wc_texcar_manifest.json'),'utf8')).vehicles.map(v=>[v.key,v.triangles]));
const assets=[];for(const k of Object.keys(uv))for(const level of ['tiny','mid','near']){
 const file=level==='tiny'?'wc_morecar_'+k+'_tiny.bin.gz':'wc_texcar_'+k+'_'+level+'.bin.gz',bytes=zlib.gunzipSync(fs.readFileSync(path.join(root,file)));
 assert(bytes.length>1000);assets.push({key:k,level,bytes,sha:crypto.createHash('sha256').update(bytes).digest('hex')});
}
const localCenters=[[-.53,.50,2.18],[.53,.50,2.18],[-.54,.49,-2.18],[.54,.49,-2.18],[-.30,.49,-2.18],[.30,.49,-2.18],[-.67,.63,-2.18],[-.67,.63,2.18],[.67,.63,-2.18],[.67,.63,2.18]];
const colors=[[1,.97,.85],[1,.12,.06],[.93,.98,1],[1,.52,.045]],scales=[[1.8,1,1],[1.7,1.15,1],[.55,.65,1],[.9,.65,1]];
const close=(v,e,n)=>assert(Math.abs(v-e)<1e-8,n+': '+v+' vs '+e);
function expectedPoint(a,pose){
 // Independently compose the shader's column-vector transformations:
 // R_y(yaw) * R_z(body roll) * R_x(body pitch), offset by body position.
 const [x,y,z]=a,[X,Y,Z,yaw,pitch,roll]=pose,sp=Math.sin(pitch),cp=Math.cos(pitch),sr=Math.sin(roll),cr=Math.cos(roll),sy=Math.sin(yaw),cy=Math.cos(yaw);
 const A=cr*x-sr*cp*y+sr*sp*z,B=sr*x+cr*cp*y-cr*sp*z,C=sp*y+cp*z;
 return [X+cy*A+sy*C,Y+B,Z-sy*A+cy*C];
}
for(const p of process.argv.slice(2)){
 const js=fs.readFileSync(p,'utf8'),bodyStart=js.indexOf('function ivBase_drawCarDamage(o){'),bodyEnd=js.indexOf('// Airport forecourt',bodyStart),lampStart=js.indexOf('let extraLamp=null;'),lampEnd=js.indexOf('function extraNearbyProp(){',lampStart);
 assert(bodyStart>=0&&bodyEnd>bodyStart&&lampStart>=0&&lampEnd>lampStart,'actual body/lamp functions');
 assert(js.includes('vec3 q=p*scale')&&js.includes('q=rz(rx(q,bend.x),bend.y)'),'shader rotation order');
 let model=null,draws=[],clock=2,now=1000,levels=[0,0,0,0],distance=0;
 const lamp={kind:'lamp'};
 class Mesh{box(){}upload(){return lamp;}}
 const ctx=vm.createContext({Math,Mesh,clock,performance:{now:()=>now},extra:{lights:true,signal:2},car:null,vehicleEntry:null,unit:[1,1,1],actor:()=>({}),D:()=>distance,
 damageLevels:()=>levels,wcDrawCarOccupant:()=>{},wcCabinRenderBody:()=>{},modelForCar:()=>model,cc95CarSink:o=>o.sink||0,cc94Lift:o=>o.lift||0,cc94Roll:o=>o.landingRoll||0,cc93Smoke:()=>{},
 clamp:(x,a,b)=>Math.max(a,Math.min(b,x)),mix:(a,b,t)=>a+(b-a)*t,draw:(...args)=>draws.push(args)});
 vm.runInContext(js.slice(lampStart,lampEnd)+js.slice(bodyStart,bodyEnd)+'\nthis.paintCar=ivBase_drawCarDamage;',ctx);
 const lamps=()=>draws.filter(x=>x[0]===lamp);
 const wrap=o=>{draws=[];ctx.car=o;ctx.paintCar(o);const car=draws.find(x=>x[0]===model);assert(car,'original model drawn');assert.equal(lamps().length,10,'lamp count unchanged');return car;};
 function check(o,car){
  const pitch=car[7]||0,roll=car[10]||0,pose=[car[1],car[2],car[3],car[4],pitch,roll];
  for(let i=0;i<localCenters.length;i++){const a=lamps()[i],want=expectedPoint(localCenters[i],pose);for(let j=0;j<3;j++)close(a[j+1],want[j],o.label+' lamp '+i+' xyz'+j);
   close(a[4],car[4],'yaw');close(a[7]||0,pitch,'lamp pitch');close(a[10]||0,roll,'lamp roll');
   const group=i<2?0:i<4?1:i<6?2:3;assert.deepEqual(Array.from(a[5]),colors[group]);assert.deepEqual(Array.from(a[6]),scales[group]);
  }
 }
 for(const source of assets){
  model={wcMoreKey:source.key,wcMoreLevel:source.level,sourceBytes:source.bytes};
  let o={label:source.key+' '+source.level,x:5,z:7,a:.83,v:-3,t:[.15,.42,.71],braking:true,cc77Susp:{v:-3,p:0,r:0,t:now}};
  // Flat car lights retain old exact world-facing position, colors, size,
  // count. Airborne, suspension braking, landing and slope roll detach in
  // the old code because the lamp boxes don't receive the actual body pose.
  check(o,wrap(o));
  Object.assign(o,{airY:2.7,airPitch:.24,airRoll:-.11,airborne:true});check(o,wrap(o));
  Object.assign(o,{airY:.14,airPitch:.05,airRoll:.02,airborne:false,lift:.48,sink:-.22,landingRoll:.18,bumpAt:1.9,cc77Susp:{v:-3,p:.08,r:-.07,t:now}});check(o,wrap(o));
  now+=17;o.v=-9;o.steer=.3;check(o,wrap(o));
  assert.equal(crypto.createHash('sha256').update(source.bytes).digest('hex'),source.sha,'raw source asset preserved');
 }
 // Local headlamp toggle, damage thresholds and wreck/range conditions unchanged.
 let o={x:1,z:2,a:0,v:-3,t:[1,1,1],braking:true};
 ctx.car=o;ctx.extra.lights=false;ctx.extra.signal=0;draws=[];ctx.paintCar(o);assert.equal(lamps().length,4,'brake/reverse independent of headlamp toggle');
 ctx.extra.lights=true;ctx.extra.signal=2;levels=[3,3,0,0];draws=[];ctx.paintCar(o);assert.equal(lamps().length,0,'existing damage-group cutoffs');
 levels=[0,0,0,0];o.cc93Wreck=2;draws=[];ctx.paintCar(o);assert.equal(lamps().length,0,'wreck lamps disabled');o.cc93Wreck=0;
 distance=100;draws=[];ctx.paintCar(o);assert.equal(lamps().length,0,'existing draw-distance cutoff');distance=0;
 // NPC traffic and entry-animation compatibility.
 ctx.car=null;Object.assign(o,{mode:'traffic',v:0,braking:false,airY:.3,airPitch:.15,airRoll:.09,airborne:true});draws=[];ctx.paintCar(o);assert.equal(lamps().length,4,'NPC traffic head and brake lights');
 const body=draws.find(x=>x[0]===model),pos=[body[1],body[2],body[3],body[4],body[7],body[10]],want=expectedPoint(localCenters[0],pos);for(let j=0;j<3;j++)close(lamps()[0][j+1],want[j],'NPC lamp body pose');
 ctx.car=o;Object.assign(o,{v:-3,braking:true});ctx.vehicleEntry={c:o,models:{body:{entry:true},door:{}},open:.4};draws=[];ctx.paintCar(o);assert.equal(lamps().length,10,'entry-compatible amount');for(let i=0;i<localCenters.length;i++)for(let j=0;j<3;j++)close(lamps()[i][j+1],expectedPoint(localCenters[i],[o.x,0,o.z,o.a,0,0])[j],'entry lamp flat body');
 console.log(path.basename(p),'PASS '+assets.length+' original source LODs, flat/airborne/landing/bank/suspension, brake/reverse/turn thresholds, NPC/entry, source bytes and shader rotation order (CPU draw calls)');
}
assert(process.argv.length>=3,'provide generated mode scripts');
