const fs=require('fs'),vm=require('vm'),assert=require('assert/strict'),path=require('path');
const base=__dirname,root=base;
const calls={draw:[],create:0,delete:0,buffers:[]};
let quality=3,bound=null,fps=60;const white=[1,1,1];
const gl={ARRAY_BUFFER:1,STATIC_DRAW:2,createBuffer(){calls.create++;return {}},bindBuffer(){},bufferData(_,v){calls.buffers.push(v)},deleteBuffer(){calls.delete++}};
function draw(m,x,y,z,a,t,sc){calls.draw.push({m,x,y,z,a,t,sc})}
function wcAssetHash(x,z,i){return ((Math.sin(x*12.98+z*78.23+i*17.73)*43758.54)%1+1)%1}
const c=vm.createContext({quality,bound,fps,white,gl,draw,atob,assert,console,wcAssetHash,calls});
const local=fs.readFileSync(path.join(base,'wc_local_world.js'),'utf8'),tower=local.slice(local.indexOf('const WC_ARCH_FAMILIES'),local.indexOf('function wcLocalBox('));
const source=fs.readFileSync(path.join(root,'wc_facade_data.js'),'utf8')+fs.readFileSync(path.join(root,'wc_facade_complete_data.js'),'utf8')+fs.readFileSync(path.join(base,'wc_facade_runtime.js'),'utf8')+tower;
vm.runInContext(source+`
let tests=0,totalExtra=0,maxExtra=0,actualSourceFrames=0;
for(const source of ['urban','factory'])for(const alt of [false,true]){
 const k=wcMidSource(source,alt);
 assert(k.frames>20&&k.glassZ<-.06&&k.glassZ>-.25);
 assert(k.aperture[0]<-.8&&k.aperture[1]>.8&&k.aperture[2]>.3&&k.aperture[3]<2.7);
 // Directly inspect the actual replacement bay, not an arbitrary polygon.
 const seen=[],relief={depthX:9,depthZ:12,totalFloors:5,entryFace:-1,entryBay:-1},tag=-48-(source==='factory'?2:0)-(alt?1:0);
 wcMidReliefBay({push:(p,n,uv,M)=>seen.push({p,n,uv,M}),o:{},source,faceIndex:0,C:1,S:0,half:.5,lo:-.125,hi:.125,y0:.2,y1:.4,j:2,r:1,startFloor:0,k:.417,mat:tag,relief});
 let front=0,panel=0;const bakedDepth=new Set();
 for(const {p,n,uv,M} of seen){
  assert(p.every(Number.isFinite)&&n.every(Number.isFinite)&&uv.every(Number.isFinite));
  assert(p[0]>=-.12501&&p[0]<=.12501&&p[1]>=.19999&&p[1]<=.40001&&p[2]<=.50001);
  if(M===tag){
   const expectU=2+(p[0]+.125)/.25,expectV=-2+1-(p[1]-.2)/.2;
   assert(Math.abs(uv[0]-expectU)<=.00021&&Math.abs(uv[1]-expectV)<=.00021&&uv[2]===.417,'exact source-baked UV projection');
   bakedDepth.add(p[2].toFixed(6));if(p[2]>.5-.18/12)front++;else panel++;
  }
 }
 assert(bakedDepth.size>=(source==='urban'?3:2),'wall plus genuine source pane/frame depths');
 assert(front===24&&panel===k.tris.length*3,'four wall strips plus complete original-source polygon partition');
 assert(k.panes===(source==='urban'?14:36));actualSourceFrames+=panel;
 const area=k.tris.reduce((n,t)=>n+Math.abs((t[1][0]-t[0][0])*(t[2][1]-t[0][1])-(t[1][1]-t[0][1])*(t[2][0]-t[0][0]))/2,0),expect=(k.aperture[1]-k.aperture[0])*(k.aperture[3]-k.aperture[2]);
 assert(Math.abs(area-expect)<1e-6,'source pane and opaque frame surfaces cover the aperture exactly with no projected area overlap');
 // Every 3D panel's front surface must partition each aperture, not simply
 // balance total projected area with cancellation of overlapping/hole areas.
 const frontTris=k.tris.filter(t=>Math.abs(t[3][2])>.9),[L,R,B,T]=k.aperture;
 let checked=0;
 for(let ix=0;ix<47;ix++)for(let iy=0;iy<43;iy++){
  const x=L+(R-L)*(ix+.317)/47,y=B+(T-B)*(iy+.463)/43;let hits=0;
  for(const t of frontTris){const [a,b,c]=t,ux=b[0]-a[0],uy=b[1]-a[1],vx=c[0]-a[0],vy=c[1]-a[1],px=x-a[0],py=y-a[1],det=ux*vy-uy*vx;
   if(Math.abs(det)<1e-9)continue;const u=(px*vy-py*vx)/det,v=(ux*py-uy*px)/det;
   if(u>1e-7&&v>1e-7&&u+v<1-1e-7)hits++;
  }
  assert(hits===1,'source front projection must be disjoint and complete');checked++;
 }
 assert(checked===2021);
 // A compact hidden/distant side still has authentic complete grid UV at
 // its measured recessed frame depth, not the broken coarse glass quad.
 assert(k.compact.length===2&&k.compact.every(t=>t.slice(0,3).every(p=>p[2]===k.frameZ)));

 // Entry bay: exact same source geometry but the real doorway has no fake frame/window.
 const door=[];wcMidReliefBay({push:(p,n,uv,M)=>door.push(M),o:{},source,faceIndex:0,C:1,S:0,half:.5,lo:-.125,hi:.125,y0:0,y1:.2,j:2,r:0,startFloor:0,k:.417,mat:tag,relief:{...relief,entryFace:0,entryBay:2}});
 assert(door.length===6&&door.every(M=>M===k.wallTag));
}
for(const source of ['urban','factory'])for(const w of [3.8,9,18,45])for(const d of [4.6,12,23])for(const h of [6,12,15,32,65]){
 const o={id:1,x:2,z:-3,y:7,a:.6,w,d,h,source,seed:.47,podium:false};
 wcMidFacadeBegin();const eye=[o.x+Math.sin(o.a)*d*.5+10,9,o.z+Math.cos(o.a)*d*.5+15],plan=wcMidReliefPlan(o,eye);
 if(!plan)continue;
 const [cols,rows,floors]=plan.shape,arr=[];
 wcTowerLODEmit(arr,{x:0,y:0,z:0,a:0,w:1,d:1,h:1,source,seed:o.seed,floors,cols,rows,shapeOverride:[cols,rows,floors],relief:plan},false);
 assert(arr.length%30===0&&arr.every(Number.isFinite));const extra=arr.length/30-(4*(cols+rows)*floors+2);
 assert(extra<=plan.cost&&plan.cost<=wcMidFacadeBudget);
 for(let i=0;i<arr.length;i+=10){
  const [x,y,z,nx,ny,nz,u,v,k,M]=arr.slice(i,i+10);
  assert(Math.abs(x)<=.5001&&Math.abs(z)<=.5001&&y>=-.0001&&y<=1.0001,'unchanged footprint/height');
  assert([-41,-42,-43,-44,-45,-46,-48,-49,-50,-51,33.5].includes(M));
  assert(Math.hypot(nx,ny,nz)>.8&&Math.hypot(nx,ny,nz)<1.2);
 }
 tests++;totalExtra+=extra;maxExtra=Math.max(maxExtra,extra);
}
// A budget-aware deeper lower building must use source-grid material for
// all its non-original camera-facing and compact bays. No rectangular
// sampled 4.35 glass remains on this tier.
for(const family of ['urban','factory'])for(const mask of [0,1,3,15])for(const tier of ['full','mid']){
 const opt={deep:true,depthX:1,depthZ:1,entryFace:-1,entryBay:-1,variant:1,tier,originalFaces:0,midFaces:mask,noBase:false,noRoof:false};
 const v=wcFacadeGeometry(family,3,3,4,opt),tags=new Set(Array.from({length:v.length/10},(_,i)=>v[i*10+9]));
 assert(v.every(Number.isFinite)&&!tags.has(4.35)&&[...tags].some(t=>t<=-48&&t>=-51));
 const compact=wcFacadeGeometry(family,3,3,4,{...opt,midFaces:0});
 assert(v.length>=compact.length);if(mask)assert(v.length>compact.length);
}
// Top rendering pressure must never spend the actual original near budget.
const near={w:9,d:9,h:12,source:'urban',deep:true,a:0,eye:[0,1.7,14],variant:0};
wcFacadeBegin();assert(wcDrawFacade(near,0,0,0,12));const nearRemaining=wcFacadeBudget;
const warm={id:3,x:0,z:0,y:0,a:0,w:12,d:10,h:15,source:'urban',seed:.31,podium:true,wcEntry:{x:1,z:5,a:0}};
assert(wcTowerLODDraw(warm,white,[0,1.7,38]));assert(wcMidFacadeLastDoorInset,'actual entrance inset');
assert(wcMidFacadeUsed>0&&wcFacadeBudget===nearRemaining);
const baseUsed=wcMidFacadeUsed,builds=wcMidFacadeBuilds;
assert(wcTowerLODDraw(warm,white,[0,1.7,38]));assert(wcMidFacadeUsed>baseUsed&&wcMidFacadeBuilds===builds,'cached medium draw');
let maxFrame=0;
for(let frame=0;frame<5;frame++){
 wcMidFacadeBegin();const available=wcMidFacadeBudget;
 for(let i=0;i<30;i++){
  const o={id:i,x:i%5*12,z:Math.floor(i/5)*17,y:0,a:i*.371,w:8+i%6,d:9+i%4,h:12+i%5*3,source:i%3===2?'factory':'urban',seed:.37};
  wcTowerLODDraw(o,white,[30,1.7,33]);
 }
 assert(wcMidFacadeUsed<=available&&wcMidFacadeBuilds>=0);
 assert(wcMidFacadeBytes<=6000000&&wcMidFacadeGPU.size<=12);
 maxFrame=Math.max(maxFrame,wcMidFacadeUsed);
}
quality=2;wcMidFacadeBegin();assert.equal(wcMidFacadeBudget,7000);
quality=1;wcMidFacadeBegin();assert.equal(wcMidFacadeBudget,4400);
const low=wcMidReliefPlan(warm,[0,1.7,12]);assert(low&&low.hi-low.lo<=2&&low.cost<=4400);
assert(wcTowerLODDraw(warm,white,[0,1.7,12]));assert(wcMidFacadeUsed>0&&wcMidFacadeUsed<=4400);
assert.equal(wcMidReliefPlan(warm,[0,1.7,100]),null);
quality=0;wcMidFacadeBegin();assert.equal(wcMidFacadeBudget,4400);assert(wcMidReliefPlan(warm,[0,1.7,12]));
fps=15;quality=1;wcMidFacadeBegin();assert.equal(wcMidFacadeBudget,1672);assert.equal(wcMidFacadeBuilds,1);
fps=60;
quality=3;fps=17;wcMidFacadeBegin();assert.equal(wcMidFacadeBudget,6080);assert.equal(wcMidFacadeBuilds,1);
console.log('PASS',tests,'building dimensions incl 65m; actual source frame vertices',actualSourceFrames,'total extra',totalExtra,'max building extra',maxExtra,'max measured frame extra',maxFrame,'near budget unchanged, 4 source types exact projection, cached medium/fallback/mobile/door');
`,c,{timeout:35000});
