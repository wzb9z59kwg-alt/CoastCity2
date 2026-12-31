const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const calls={draw:[],create:0,delete:0};let quality=3,bound=null;const white=[1,1,1];
const gl={ARRAY_BUFFER:1,STATIC_DRAW:2,createBuffer(){calls.create++;return {}},bindBuffer(){},bufferData(){},deleteBuffer(){calls.delete++}};
function draw(m,x,y,z,a,t,sc){calls.draw.push({m,x,y,z,a,t,sc});}
const context={quality,bound,white,gl,draw,atob,assert,console};vm.createContext(context);
const source=fs.readFileSync(__dirname+'/wc_facade_data.js','utf8')+fs.readFileSync(__dirname+'/wc_facade_runtime.js','utf8');
vm.runInContext(source+`
for(const k of Object.keys(WC_FACADE_UV)){const v=wcFacadeSource(k);assert(v.length>0&&v.length%30===0&&v.every(Number.isFinite));}
let meshes=0,tris=0;
for(const family of ['urban','factory'])for(let x=1;x<4;x++)for(let d=1;d<4;d++)for(let f=1;f<4;f++){
 const v=wcFacadeGeometry(family,x,d,f);meshes++;tris+=v.length/30;
 let levels={wall:0,frame:0,glass:0};
 for(let i=0;i<v.length;i+=10){
  const [X,Y,Z,nx,ny,nz,u,w,W,M]=v.slice(i,i+10);
  assert(Math.abs(X)<=x*1.5+.0001);assert(Y>=-.001&&Y<=3*f+.001);assert(Math.abs(Z)<=d*1.5+.0001);
  assert([-41,-42,-43,-44,4.35].some(x=>Math.abs(x-M)<.0001));
  assert(Number.isFinite(u)&&Number.isFinite(w));
  const edge=Math.min(x*1.5-Math.abs(X),d*1.5-Math.abs(Z));
  // Wall plane only 6 vertices per bay with tangent edges; every frame/glass
  // is inset at most .031 local, ahead of the .038 masonry backing.
  if(Math.abs(M+41)<.1||Math.abs(M+43)<.1){levels.wall++;assert(edge<.039);}
  else if(Math.abs(M-4.35)<.1){levels.glass++;assert(edge>.027&&edge<.032);}
  else{levels.frame++;assert(edge>=.0049&&edge<.0261);}
 }
 assert(levels.wall===6*2*(x+d)*f);assert(levels.glass>0&&levels.frame>0);
}
const m={};wcRegisterFacade(m,10,20,8,7,9,[1,1,1],2,8);assert(m.wcOriginal.length===1);
const o=m.wcOriginal[0];wcFacadeBegin();let before=wcFacadeBudget;
assert.equal(wcDrawFacade(o,10,0,20,80),false);assert.equal(wcFacadeBudget,before);
assert.equal(wcDrawFacade(o,10,0,20,10),true);assert(wcFacadeBudget<before&&wcFacadeGPU.size===1);
let after=wcFacadeBudget;assert.equal(wcDrawFacade(o,10,0,20,10),true);assert(wcFacadeGPU.size===1&&wcFacadeBudget<after);
wcFacadePass=false;after=wcFacadeBudget;assert.equal(wcDrawFacade(o,10,0,20,10),false);assert.equal(wcFacadeBudget,after);
quality=1;wcFacadeBegin();assert.equal(wcDrawFacade(o,10,0,20,1),false);
const door=wcFacadeDoor(1.38);for(let i=0;i<door.v.length;i+=10){assert(Math.abs(door.v[i])<.691);assert(door.v[i+1]>=-.0001&&door.v[i+1]<2.381);assert(door.v[i+2]>.05&&door.v[i+2]<.175);}
console.log('PASS:',meshes,'composed modules checked for physical AABB, material/UV, separated depth layers, black/colored glass, door; LOD and cache reuse passed; aggregate test triangles',tris);
`,context);
assert.equal(calls.create,1);assert.equal(calls.draw.length,2);
