const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const calls={draw:[],create:0,delete:0};let quality=3,bound=null;const white=[1,1,1];
const gl={ARRAY_BUFFER:1,STATIC_DRAW:2,createBuffer(){calls.create++;return {}},bindBuffer(){},bufferData(){},deleteBuffer(){calls.delete++}};
function draw(m,x,y,z,a,t,sc){calls.draw.push({m,x,y,z,a,t,sc});}
const context={quality,bound,white,gl,draw,atob,assert,console};
vm.createContext(context);
const source=fs.readFileSync(__dirname+'/wc_facade_data.js','utf8')+fs.readFileSync(__dirname+'/wc_facade_runtime.js','utf8');
vm.runInContext(source+`
for(const k of Object.keys(WC_FACADE_SOURCE)){
 const v=wcFacadeSource(k);assert(v.length>0&&v.length%30===0&&v.every(Number.isFinite));
}
let meshes=0,tris=0;
for(const family of ['urban','factory'])for(let x=1;x<4;x++)for(let d=1;d<4;d++)for(let f=1;f<4;f++){
 const v=wcFacadeGeometry(family,x,d,f);meshes++;tris+=v.length/30;
 for(let i=0;i<v.length;i+=10){assert(Math.abs(v[i])<=x*1.5+.0001);assert(v[i+1]>=-.001&&v[i+1]<=3*f+.001);assert(Math.abs(v[i+2])<=d*1.5+.0001);assert([33.3,33.5,33.7,4.35].some(x=>Math.abs(x-v[i+9])<.0001));}
 assert(v.some((a,i)=>i%10===9&&Math.abs(a-4.35)<.0001));
}
const m={};wcRegisterFacade(m,10,20,8,7,9,[1,1,1],2,8);
assert(m.wcOriginal.length===1);assert(m.wcOriginal[0].source==='factory');
const o=m.wcOriginal[0];
wcFacadeBegin();let before=wcFacadeBudget;
wcDrawFacade(o,10,0,20,80);assert(wcFacadeBudget===before&&wcFacadeGPU.size===0);
wcDrawFacade(o,10,0,20,10);assert(wcFacadeBudget<before&&wcFacadeGPU.size===1);
let after=wcFacadeBudget;wcDrawFacade(o,10,0,20,10);assert(wcFacadeGPU.size===1&&wcFacadeBudget<after);
wcFacadePass=false;after=wcFacadeBudget;wcDrawFacade(o,10,0,20,10);assert(wcFacadeBudget===after);
quality=1;wcFacadeBegin();wcDrawFacade(o,10,0,20,1);assert(wcFacadeBudget===0);
const door=wcFacadeDoor(1.38);for(let i=0;i<door.v.length;i+=10){assert(Math.abs(door.v[i])<.691);assert(door.v[i+1]>=-.0001&&door.v[i+1]<2.381);assert(door.v[i+2]>.05&&door.v[i+2]<.175);}
console.log('PASS:',meshes,'composed modules checked for physical AABB, material, glass, door; LOD and cache reuse passed; aggregate test triangles',tris);
`,context);
assert.equal(calls.create,1);assert.equal(calls.draw.length,2);
