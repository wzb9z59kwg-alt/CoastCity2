const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const calls={draw:[],create:0,delete:0};let bound=null;const white=[1,1,1],quality=3;
const gl={ARRAY_BUFFER:1,STATIC_DRAW:2,createBuffer(){calls.create++;return {}},bindBuffer(){},bufferData(){},deleteBuffer(){calls.delete++}};
function draw(m,x,y,z,a,t,sc){calls.draw.push({m,x,y,z,a,t,sc});}
const context={bound,white,quality,gl,draw,assert,console};vm.createContext(context);
vm.runInContext(fs.readFileSync(__dirname+'/wc_tower_lod.js','utf8')+`
let tests=0,totalNear=0,totalFar=0;
for(const source of ['urban','factory'])for(const w of [3.8,9,18,45])for(const d of [4.6,12,23])for(const h of [6,12,15,32,65]){
 const o={x:2,z:-3,y:7,a:.6,w,d,h,source,seed:.47},[cols,rows,floors]=wcTowerShape(o);
 for(const coarse of [false,true]){
  const v=[];wcTowerLODEmit(v,o,coarse);assert(v.length%30===0&&v.every(Number.isFinite));
  const tris=v.length/30;assert.equal(tris,coarse?10:4*(cols+rows)*floors+2);
  if(coarse)totalFar+=tris;else totalNear+=tris;
  for(let i=0;i<v.length;i+=10){
   const X=v[i]-o.x,Y=v[i+1]-o.y,Z=v[i+2]-o.z,c=Math.cos(o.a),s=Math.sin(o.a),lx=c*X-s*Z,lz=s*X+c*Z;
   assert(Math.abs(lx)<=w/2+1e-6&&Math.abs(lz)<=d/2+1e-6&&Y>=-1e-6&&Y<=h+1e-6);
   const M=v[i+9];assert([-48,-49,-50,-51,33.5].includes(M));
   if(M<0){assert(v[i+6]>=0&&v[i+6]<=Math.max(cols,rows)+1);assert(v[i+7]>=-floors-1&&v[i+7]<=0);}
  }
 }
 tests++;
}
const o={x:0,z:0,y:0,a:0,w:18,d:21,h:65,source:'factory',seed:.33};
const m=wcTowerLODBuffer(o);assert(m.n/3<4*(6+7)*22+3);assert.equal(wcTowerLODBuffer(o),m);
assert(wcTowerLODDraw(o));assert(wcTowerLODBytes<8e6&&wcTowerLODGPU.size===1);
// Source-bake UV and stable seed are continuous in full vs coarse tower part,
// and on a split upper slice using explicit floorOffset.
const base={x:0,z:0,y:0,a:0,w:9,d:6,h:15,source:'urban',seed:.42},near=[],far=[],slice=[];
wcTowerLODEmit(near,base,false);wcTowerLODEmit(far,base,true);wcTowerLODEmit(slice,{...base,y:6,h:9,floors:3,floorOffset:2},false);
assert.equal(near[8],far[8]);assert.equal(near[8],slice[8]);
assert(Math.abs(near[7])<.001&&Math.abs(far[7])<.001);assert(Math.abs(slice[7]+2)<.001);
// Far batch retains rooftop and source-baked tags on physical building mass,
// no procedural M2 checkerboard.
const batch={v:[]};wcTowerLODAppend(batch,base,white,true);assert(batch.v.every((x,i)=>i%10!==9||[-48,-49,-50,-51,33.5].includes(x)));
console.log('PASS',tests,'tower dimensions incl 65m; far geometry',totalFar,'triangles vs individual bay LOD',totalNear,'roof/UV/seed/extents/cache validated');
`,context)
assert.equal(calls.create,1);assert.equal(calls.draw.length,1);
