const fs=require('fs'),vm=require('vm'),zlib=require('zlib'),assert=require('assert');
const s=fs.readFileSync(process.argv[2]||__dirname+'/main_gear.js','utf8');
const range=(start,end)=>s.slice(s.indexOf(start),s.indexOf(end,s.indexOf(start)));
const actualMesh=range('class Mesh{','\nlet bound=null;'), actual=fs.readFileSync(__dirname+'/wc_reference_gear.js','utf8');
const context={console,DataView,Float32Array,Math,fetch:()=>Promise.resolve({ok:false,status:404})};
const code=`const PI=Math.PI,TAU=PI*2;const sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>{let l=Math.hypot(...a)||1;return a.map(v=>v/l)};const gl={ARRAY_BUFFER:0,STATIC_DRAW:0,createBuffer(){return {}},bindBuffer(_,b){this.b=b},bufferData(_,v){this.b.v=v}};const wcSurfaceTriangles=()=>null;
let quality=3,player={x:0,z:0},wcOriginalEye=[0,1.8,0],carriedEquipment=[null,{old:1},{old:2},{old:3}];
${actualMesh}\n${actual}
this.decode=wcRefGearDecode;this.pick=wcRefGearFor;this.thrown=wcRefThrownGear;this.set=(k,m)=>wcRefGearModels[k]=m;this.low=()=>quality=1;this.player=player;this.old=carriedEquipment;this.flag=wcRefGearMeshIs;`;
vm.runInNewContext(code,context);const models={};
for(const n of ['pistol','long','throw']){
 const b=zlib.gunzipSync(fs.readFileSync(__dirname+'/wc_refprop_'+n+'.bin.gz'));
 const raw=b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength),m=context.decode(raw,n);assert(m.b.v.every(Number.isFinite));
 assert(m.n>600);assert(m.n<10000);
 if(n!=='throw'){
  assert(context.flag(m));assert(m.wcCarryMesh);assert.equal(m.n,m.wcCarryMesh.n);
  for(let j=9;j<m.b.v.length;j+=10){assert.equal(m.b.v[j],16.25);assert.equal(m.wcCarryMesh.b.v[j],0);}
 }else{assert(!context.flag(m));for(let j=9;j<m.b.v.length;j+=10)assert.equal(m.b.v[j],0);}
 console.log(n,'triangles',m.n/3,'render mesh and alternate carry tags PASS');context.set(n,m);models[n]=m;
}
assert.equal(context.pick(1,context.player),models.pistol);
assert.equal(context.pick(3,context.player),models.long);
assert.equal(context.pick(2,context.player),context.old[2]);
assert.equal(context.pick(1,{x:200,z:0}),context.old[1]);
assert.equal(context.pick(3,{x:2,z:5}),models.long);
assert.equal(context.thrown({old:'throw'}),models.throw);
context.low();assert.equal(context.pick(1,{x:2,z:5}),context.old[1]);assert.equal(context.pick(1,context.player),models.pistol);assert.equal(context.thrown({old:'throw'}).old,'throw');
console.log('source-selection, existing fallback and local-player visual preservation PASS');
