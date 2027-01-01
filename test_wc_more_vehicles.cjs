const fs=require('fs'),vm=require('vm'),zlib=require('zlib'),assert=require('assert');
const s=fs.readFileSync(process.argv[2]||__dirname+'/main_more.js','utf8');
const range=(start,end)=>s.slice(s.indexOf(start),s.indexOf(end,s.indexOf(start)));
const actualMesh=range('class Mesh{','\nlet bound=null;'), cabin=range('function wcCabinDetail','function wcVehicleDrawGlass');
const actual=fs.readFileSync(__dirname+'/wc_more_vehicles.js','utf8');
const idle=[];const context={console,DataView,Float32Array,Math,requestIdleCallback:f=>idle.push(f),fetch:()=>new Promise(()=>{})};
const code=`const PI=Math.PI,TAU=PI*2;const sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>{let l=Math.hypot(...a)||1;return a.map(v=>v/l)};const gl={ARRAY_BUFFER:0,STATIC_DRAW:0,createBuffer(){return {}},bindBuffer(_,b){this.b=b},bufferData(_,v){this.b.v=v},deleteBuffer(){}};const wcSurfaceTriangles=()=>null;
let quality=3,fps=60,car=null,vehicleEntry=null,roomAt=null,wcOriginalEye=[0,1.8,0],bound=null;
const damageLevels=c=>c.damaged?[1]:[0],wcRefCarNear=new Set();
${actualMesh}\n${cabin}\n${actual}
this.decode=wcMoreVehicleDecode;this.pick=wcMoreVehicleModel;this.damage=wcMoreBuildDamage;this.state=wcMoreDamageState;this.cachedDamage=wcMoreDamageModel;this.damageBudget=()=>wcMoreDamageBuilds=1;this.variant=wcMoreSourceKey;this.reset=()=>{wcRefCarNear.clear();wcMoreMidSet.clear()};this.set=(k,m)=>wcMoreCache.set(k,{model:m,frame:wcMoreTick});this.low=()=>quality=1;this.player=c=>car=c;this.entry=c=>vehicleEntry={c};this.fps=n=>fps=n;`;
vm.runInNewContext(code,context);
let models={};
for(const n of ['black','classic','luxury','sport','hyper','van','sedan','suv']) for(const lod of ['near','mid','tiny']){
 const b=zlib.gunzipSync(fs.readFileSync(__dirname+'/'+(['sedan','suv'].includes(n)&&lod==='near'?'wc_reference_'+n:'wc_morecar_'+n+'_'+lod)+'.bin.gz'));
 const raw=b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength),m=context.decode(raw,n,lod);assert(m.wcVehicle&&m.wcGlass);assert(m.cc99Vertices.every(Number.isFinite));
 const glass=new Set();for(let j=9;j<m.wcGlass.b.v.length;j+=10)glass.add(Math.round(m.wcGlass.b.v[j]*100));
 assert.equal(glass.size,4);for(let j=9;j<m.b.v.length;j+=10)assert(!(m.b.v[j]>4.006&&m.b.v[j]<4.045));
 const wheels={};
 for(let j=0;j<m.cc99Vertices.length;j+=10){const v=m.cc99Vertices,tag=v[j+9];if(tag<100)continue;
  const key=(v[j]>0?'R':'L')+(tag<200?'F':'B'),w=wheels[key]||[Infinity,-Infinity,Infinity,-Infinity];w[0]=Math.min(w[0],v[j+1]);w[1]=Math.max(w[1],v[j+1]);w[2]=Math.min(w[2],v[j+2]);w[3]=Math.max(w[3],v[j+2]);wheels[key]=w;
 }
 assert.equal(Object.keys(wheels).length,4);for(const [k,[y,Y,z,Z]] of Object.entries(wheels)){const tol=lod==='near'?.06:lod==='mid'?.15:.19;assert(Math.abs((y+Y)/2-.355)<tol,JSON.stringify(wheels));assert(Math.abs((z+Z)/2-(k.endsWith('F')?1.34:-1.34))<tol,JSON.stringify(wheels));}
 console.log(n,lod,'mesh tris',m.cc99Vertices.length/30,'glass tris',m.wcGlass.b.v.length/30,'hub PASS');
 context.set(n+'-'+lod,m);models[n+'-'+lod]=m;
}
for(const [n,id] of [['luxury','coast-luxury'],['sport','coast-lambo'],['hyper','coast-bolide']]){context.reset();assert.equal(context.pick({x:1,z:4,ownedId:id}),models[n+'-near']);assert.equal(context.pick({x:45,z:4,ownedId:id}),models[n+'-mid']);}
const a={x:2,z:5,kind:0,ownedId:'midnight'},b={x:3,z:5,kind:0,ownedId:'harbor'},c={x:6,z:5,kind:0,ownedId:'coast-lambo'},f={x:150,z:2,kind:0,ownedId:'midnight'};
context.reset();assert.equal(context.pick(a),models['black-near']);assert.equal(context.pick(b),models['classic-near']);assert.equal(context.pick(c),models['sport-mid']);assert.equal(context.pick(f),models['black-tiny']);context.player(c);assert.equal(context.pick(c),models['sport-near']);
c.damaged=true;context.damageBudget();const dent=context.pick(c);assert.equal(dent,models['sport-near'],'player detailed source stays until deferred damage completes');
assert.equal(idle.length,1,'near source damage queued outside the render call');assert.equal(context.pick(c),dent,'detailed source remains until damage completes');
idle.shift()();const rich=context.pick(c);assert(rich.wcMoreDamaged&&rich.wcMoreLevel==='near','idle job supplies detailed damaged original');assert.equal(context.pick(c),rich,'detailed damaged source cache reuse');c.damaged=false;context.entry(c);assert.equal(context.pick(c),null);
context.reset();context.fps(20);assert.equal(context.pick({x:45,z:0,ownedId:'midnight'}),models['black-tiny']);
const r={x:1,z:1,kind:0,mpId:'person1234',t:[0,0,0]};let key=context.variant(r);r.t=[.99,.99,.99];assert.equal(context.variant(r),key);assert.equal(context.variant({...r}),key);
context.low();context.reset();assert.equal(context.pick(a),models['black-mid'],'closest Performance source car retains compact UV-capable mid geometry');
context.reset();for(const kind of [0,1])for(const tint of [[.8,.4,.3],[.3,.3,.3],[.2,.65,.75],[.85,.85,.82]]){const c={x:73,z:0,kind,t:tint};const k=context.variant(c);assert(k);assert.equal(context.pick(c),models[k+'-tiny']);}
assert.equal(context.pick({x:73,z:0,kind:0,geoOwned:'lambo',ownedId:'coast-lambo'}),models['sport-tiny']);
assert.equal(context.pick({x:73,z:0,kind:0,geoOwned:'tank'}),null);
console.log('24 source near/mid/tiny models, four glass/wheels, low quality source vehicles, stable network identity and damage/entry exceptions PASS');

let deformTests=0,damageMs=[];
for(const [id,m] of Object.entries(models)){
 const original=m.cc99Vertices,ext=m.wcMoreExteriorVertices*10;
 assert(ext>0&&ext<=original.length);
 const start=performance.now();const slight=context.damage(m,{levels:[2,0,0,0],flat:0,burn:false}),severe=context.damage(m,{levels:[6,0,0,0],flat:0,burn:false});damageMs.push({id,ms:(performance.now()-start)/2});
 const side=context.damage(m,{levels:[0,0,6,0],flat:0,burn:false}),wheel=context.damage(m,{levels:[0,0,0,0],flat:2,burn:false});
 const burned=context.damage(m,{levels:[6,6,6,6],flat:15,burn:true});
 let frontSlight=0,frontSevere=0,sideDent=0,flatDelta=0,frontWheel=0,origColor=0,burnColor=0,backShift=0,archCount=0,archShift=0,archPinch=0;
 for(let i=0;i<ext;i+=10){
  const x=original[i],y=original[i+1],z=original[i+2],tag=original[i+9];
  for(const a of [slight,severe,side,wheel,burned]){
   assert(a.wcVehicle&&a.wcGlass&&a.cc99Vertices.length===original.length);
   assert(a.cc99Vertices[i+9]===tag,'exact original material identity');
   assert(Number.isFinite(a.cc99Vertices[i])&&Number.isFinite(a.cc99Vertices[i+1])&&Number.isFinite(a.cc99Vertices[i+2]));
  }
  if(tag<99&&(id.startsWith('luxury-')?Math.abs(x)>.67&&y<.72&&z>1.23&&z<1.83:id.startsWith('black-')?Math.abs(x)>.68&&y<.72&&z>1.30:id.startsWith('sport-')?Math.abs(x)>.85&&y<.72&&z>1.30:Math.abs(x)>.91&&y<.84&&z>1.38)){archCount++;archShift=Math.max(archShift,Math.abs(z-severe.cc99Vertices[i+2]));archPinch=Math.max(archPinch,Math.abs(x-severe.cc99Vertices[i]));}
  if(tag<99&&z>1.8){frontSlight=Math.max(frontSlight,z-slight.cc99Vertices[i+2]);frontSevere=Math.max(frontSevere,z-severe.cc99Vertices[i+2]);}
  if(tag<99&&z<-1.65)backShift=Math.max(backShift,Math.abs(z-severe.cc99Vertices[i+2]));
  if(tag<99&&x<-.65&&Math.abs(z)<.8)sideDent=Math.max(sideDent,side.cc99Vertices[i]-x);
  if(tag>=99){frontWheel=Math.max(frontWheel,Math.hypot(severe.cc99Vertices[i]-x,severe.cc99Vertices[i+1]-y,severe.cc99Vertices[i+2]-z));if(tag>135&&tag<199&&x<0)flatDelta=Math.max(flatDelta,Math.hypot(wheel.cc99Vertices[i]-x,wheel.cc99Vertices[i+1]-y,wheel.cc99Vertices[i+2]-z));}
  origColor+=original[i+6]+original[i+7]+original[i+8];burnColor+=burned.cc99Vertices[i+6]+burned.cc99Vertices[i+7]+burned.cc99Vertices[i+8];
 }
 assert(archCount>0&&archShift<.15&&archPinch<.025,id+' fender/arch stays attached '+archCount+' '+archShift+' '+archPinch);
 assert(frontSlight>.12&&frontSevere>.42&&frontSevere>frontSlight*2.1,id+' progressive crush '+frontSlight+' '+frontSevere);
 assert(sideDent>.19,id+' side source dent '+sideDent);assert(backShift<.005,id+' unhit end unchanged');
 assert(frontWheel<.003,id+' intact wheel/hub unchanged');assert(flatDelta>.045,id+' tire deformation');
 assert.deepEqual(Array.from(severe.wcMoreGlassDamage),[1,0,0,0]);assert.deepEqual(Array.from(side.wcMoreGlassDamage),[0,0,1,0]);assert.deepEqual(Array.from(burned.wcMoreGlassDamage),[1,1,1,1]);
 assert(burnColor<origColor*.27,id+' source soot');
 assert(original.every(Number.isFinite)&&burned.cc99Vertices.every(Number.isFinite));
 console.log(id,'damage source front',frontSlight.toFixed(3),'→',frontSevere.toFixed(3),'side',sideDent.toFixed(3),'flat',flatDelta.toFixed(3));deformTests++;
}
assert.equal(deformTests,24);console.log('PASS 120 actual damaged source mesh variants, all materials/glass and unaffected original parts preserved');
console.log('CPU geometry build timings (stub GPU, not gameplay FPS)',{min:Math.min(...damageMs.map(o=>o.ms)),max:Math.max(...damageMs.map(o=>o.ms)),median:damageMs.map(o=>o.ms).sort((a,b)=>a-b)[12]});
