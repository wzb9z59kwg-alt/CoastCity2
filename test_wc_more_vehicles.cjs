const fs=require('fs'),vm=require('vm'),zlib=require('zlib'),assert=require('assert');
const s=fs.readFileSync(process.argv[2]||__dirname+'/main_more.js','utf8');
const range=(start,end)=>s.slice(s.indexOf(start),s.indexOf(end,s.indexOf(start)));
const actualMesh=range('class Mesh{','\nlet bound=null;'), cabin=range('function wcCabinDetail','function wcVehicleDrawGlass');
const actual=fs.readFileSync(__dirname+'/wc_more_vehicles.js','utf8');
const context={console,DataView,Float32Array,Math,fetch:()=>new Promise(()=>{})};
const code=`const PI=Math.PI,TAU=PI*2;const sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>{let l=Math.hypot(...a)||1;return a.map(v=>v/l)};const gl={ARRAY_BUFFER:0,STATIC_DRAW:0,createBuffer(){return {}},bindBuffer(_,b){this.b=b},bufferData(_,v){this.b.v=v},deleteBuffer(){}};const wcSurfaceTriangles=()=>null;
let quality=3,fps=60,car=null,vehicleEntry=null,roomAt=null,wcOriginalEye=[0,1.8,0],bound=null;
const damageLevels=c=>c.damaged?[1]:[0],wcRefCarNear=new Set();
${actualMesh}\n${cabin}\n${actual}
this.decode=wcMoreVehicleDecode;this.pick=wcMoreVehicleModel;this.variant=wcMoreSourceKey;this.reset=()=>{wcRefCarNear.clear();wcMoreMidSet.clear()};this.set=(k,m)=>wcMoreCache.set(k,{model:m,frame:wcMoreTick});this.low=()=>quality=1;this.player=c=>car=c;this.entry=c=>vehicleEntry={c};this.fps=n=>fps=n;`;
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
c.damaged=true;assert.equal(context.pick(c),null);c.damaged=false;context.entry(c);assert.equal(context.pick(c),null);
context.reset();context.fps(20);assert.equal(context.pick({x:45,z:0,ownedId:'midnight'}),models['black-tiny']);
const r={x:1,z:1,kind:0,mpId:'person1234',t:[0,0,0]};let key=context.variant(r);r.t=[.99,.99,.99];assert.equal(context.variant(r),key);assert.equal(context.variant({...r}),key);
context.low();assert.equal(context.pick(a),models['black-tiny']);
context.reset();for(const kind of [0,1])for(const tint of [[.8,.4,.3],[.3,.3,.3],[.2,.65,.75],[.85,.85,.82]]){const c={x:73,z:0,kind,t:tint};const k=context.variant(c);assert(k);assert.equal(context.pick(c),models[k+'-tiny']);}
assert.equal(context.pick({x:73,z:0,kind:0,geoOwned:'lambo',ownedId:'coast-lambo'}),models['sport-tiny']);
assert.equal(context.pick({x:73,z:0,kind:0,geoOwned:'tank'}),null);
console.log('24 source near/mid/tiny models, four glass/wheels, low quality source vehicles, stable network identity and damage/entry exceptions PASS');
