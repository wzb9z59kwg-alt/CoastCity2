const fs=require('fs'),vm=require('vm'),zlib=require('zlib'),assert=require('assert');
const s=fs.readFileSync(process.argv[2]||__dirname+'/main_ref.js','utf8');
const range=(start,end)=>s.slice(s.indexOf(start),s.indexOf(end,s.indexOf(start)));
const actualMesh=range('class Mesh{','\nlet bound=null;'), cabin=range('function wcCabinDetail','function wcVehicleDrawGlass');
const actual=fs.readFileSync(__dirname+'/wc_reference_vehicles.js','utf8');
const context={console,DataView,Float32Array,Math,fetch:()=>Promise.resolve({ok:false,status:404})};
const code=`const PI=Math.PI,TAU=PI*2;const sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>{let l=Math.hypot(...a)||1;return a.map(v=>v/l)};const gl={ARRAY_BUFFER:0,STATIC_DRAW:0,createBuffer(){return {}},bindBuffer(_,b){this.b=b},bufferData(_,v){this.b.v=v}};const wcSurfaceTriangles=()=>null;
let quality=3,fps=60,car=null,vehicleEntry=null,roomAt=null,wcOriginalEye=[0,1.8,0];
${actualMesh}\n${cabin}\n${actual}
this.decode=wcRefCarDecode;this.pick=wcRefCarModel;this.reset=wcRefCarFrame;this.set=(k,m)=>wcRefCarModels[k]=m;this.low=()=>quality=1;this.player=c=>car=c;`;
vm.runInNewContext(code,context);
const models=[];
for(const [i,n] of ['sedan','suv'].entries()){
 const b=zlib.gunzipSync(fs.readFileSync(__dirname+'/wc_reference_'+n+'.bin.gz'));
 const raw=b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength),m=context.decode(raw,!!i);assert(m.wcVehicle&&m.wcGlass);assert(m.cc99Vertices.every(Number.isFinite));
 const glass=new Set();for(let j=9;j<m.wcGlass.b.v.length;j+=10)glass.add(Math.round(m.wcGlass.b.v[j]*100));
 assert.equal(glass.size,4);for(let j=9;j<m.b.v.length;j+=10)assert(!(m.b.v[j]>4.006&&m.b.v[j]<4.045));
 const wheels={};
 for(let j=0;j<m.cc99Vertices.length;j+=10){const v=m.cc99Vertices,tag=v[j+9];if(tag<100)continue;
  const key=(v[j]>0?'R':'L')+(tag<200?'F':'B'),w=wheels[key]||[Infinity,-Infinity,Infinity,-Infinity];w[0]=Math.min(w[0],v[j+1]);w[1]=Math.max(w[1],v[j+1]);w[2]=Math.min(w[2],v[j+2]);w[3]=Math.max(w[3],v[j+2]);wheels[key]=w;
 }
 assert.equal(Object.keys(wheels).length,4);for(const [k,[y,Y,z,Z]] of Object.entries(wheels)){assert(Math.abs((y+Y)/2-.355)<.03);assert(Math.abs((z+Z)/2-(k.endsWith('F')?1.34:-1.34))<.035);}
 console.log(n,'game mesh tris',m.cc99Vertices.length/30,'glass tris',m.wcGlass.b.v.length/30,'wheel hub verification',wheels);
 context.set(i,m);models.push(m);
}
const a={x:2,z:5,kind:0},b={x:3,z:5,kind:1},c={x:6,z:5,kind:0},f={x:150,z:2,kind:0};
assert.equal(context.pick(a),models[0]);assert.equal(context.pick(b),models[1]);assert.equal(context.pick(c),null);assert.equal(context.pick(f),null);context.player(c);assert.equal(context.pick(c),models[0]);context.reset();assert.equal(context.pick(c),models[0]);context.low();assert.equal(context.pick(a),null);
console.log('near budget / distance / priority player / low-quality fallback PASS');
