// Exact generated grass stream: visible range, ground masks, selected preset
// and actual frustum. Mock GL counts only; no device FPS assertion.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto'),acorn=require('internal/deps/acorn/acorn/dist/acorn');
const source=process.argv[2]?fs.readFileSync(process.argv[2],'utf8'):fs.readFileSync(0,'utf8'),ast=acorn.parse(source,{ecmaVersion:'latest'});
const fn=new Set(['wcGroundDecay','wcGrassHash','wcGrassBlade','wcSourceGrassPlant','wcGrassPatch','wcNewGrassStream','projection','look','mul','norm','cross','sub','dot']);
const vars=new Set(['WC_SOURCE_GRASS','WC_DENSE_GRASS','WC_LAWN_GRASS']);
const snippets=[];
for(const n of ast.body){if(n.type==='FunctionDeclaration'&&fn.has(n.id.name))snippets.push(source.slice(n.start,n.end));else if(n.type==='VariableDeclaration'&&n.declarations.some(d=>vars.has(d.id.name)||fn.has(d.id.name)))snippets.push(source.slice(n.start,n.end));}
const box=vm.createContext({console,Math,URLSearchParams,atob,Uint8Array,Float32Array,Float64Array,location:{search:''},performance});
vm.runInContext(snippets.join('\n')+`
 let scene='play',PI=Math.PI,ready=true,fps=60,bound=null,builds=0,deleted=0,draws=[],stamp=0,blend=false,depth=true,factors=[1,0,1,0],fade=[0,0,0,0],current=null,errors=0;
 const cv={width:1024,height:768},U={wcGrassFade:{}},gl={BLEND:1,DEPTH_WRITEMASK:2,BLEND_SRC_RGB:3,BLEND_DST_RGB:4,BLEND_SRC_ALPHA:5,BLEND_DST_ALPHA:6,SRC_ALPHA:7,ONE_MINUS_SRC_ALPHA:8,ONE:1,deleteBuffer(){deleted++;},isEnabled(){return blend;},getParameter(k){return k===2?depth:factors[k-3]},enable(){blend=true},disable(){blend=false},blendFuncSeparate(...v){factors=v},depthMask(v){depth=!!v},uniform4f(_,a,b,c,d){fade=[a,b,c,d]}};
 const ground=(x,z)=> (x>36&&x<40||z>55&&x<20||x>17&&x<22&&z>22&&z<30)?null:.02;
 function wcTreeLeafBind(){return ready;}
 const patch=wcGrassPatch;wcGrassPatch=(b,X,Z,size,step,at,source)=>{current={X,Z,size,step,source};return patch(b,X,Z,size,step,at,source);};
 class Mesh{
  constructor(){this.v=[];}
  tri(a,b,c,col,m){for(const p of [a,b,c])this.v.push(...p,0,1,0,...col,m);}
  upload(){
   builds++;const {X,Z,step}=current;let max=0,far=step>.42,positions=far?new Float32Array(this.v.length/10*3):null;
   for(let i=0,k=0;i<this.v.length;i+=10,k+=3){const x=this.v[i],y=this.v[i+1],z=this.v[i+2];max=Math.max(max,Math.hypot(x-X-2,z-Z-2));if(far){positions[k]=x;positions[k+1]=y;positions[k+2]=z;if(ground(x,z)==null)errors++;}}
   return {b:{},n:this.v.length/10,material:this.v[9],X,Z,step,max,positions,serial:++stamp};
  }
 }
 function draw(m){draws.push({m,fade:fade.slice(),blend,depth});}
 let stream=null,mode=false,rate=60,q=1;const cam={e:[32,2.2,29],t:[32,1.15,41],fov:66,off:0};
 function init(geo,tier){if(stream)stream.clear();location.search=geo?'?world=newcity':'';mode=geo;q=tier;stream=wcNewGrassStream(geo);errors=0;ready=true;fps=60;}
 function frame(camera=null,x=32,z=32,marks=null,key=mode?'14/0/0':'classic'){
  draws=[];const b=builds;stream.draw(key,x,z,ground,q,marks,camera);
  if(blend||!depth||fade.some(Boolean)||factors.join(',')!=='1,0,1,0')throw Error('grass GL state not restored');
  const near=draws.filter(r=>!r.fade[3]),far=draws.filter(r=>r.fade[3]);
  if(far.some(r=>!r.blend||r.depth)||near.some(r=>r.blend||!r.depth))throw Error('near/far draw pass incorrect');
  return {built:builds-b,near:near.length,far:far.length,nearVerts:near.reduce((n,r)=>n+r.m.n,0),farVerts:far.reduce((n,r)=>n+r.m.n,0),range:far[0]?.fade,sig:draws.map(r=>[r.m.X,r.m.Z,r.m.step,r.m.serial]),draws:draws.slice(),errors};
 }
 this.init=init;this.frame=frame;this.cam=cam;this.setFPS=n=>{fps=n};this.getMatrix=()=>mul(projection(cv.width/cv.height,cam.fov,cam.off),look(cam.e,cam.t));
 this.invalidate=()=>stream.invalidateTile(0,0);
 `,box);
let report=[];
for(const geo of [false,true])for(const tier of [1,2,3]){
 box.init(geo,tier);let old,frames=0;
 // Populate the actual bounded streaming cache without skipping its budget.
 for(let i=0;i<240;i++){old=box.frame();assert(old.built<=(tier===1?1:2));frames++;}assert.equal(old.built,0);
 assert(old.near>0&&old.far>0);assert(old.errors===0,'new distant geometry crossed road/water/building mask');
 const r=tier===1?20:tier===2?24:28;
 assert.deepEqual(Array.from(old.range),[32,32,Math.max(16,r-8),r]);
 assert(old.farVerts<500000,'distant grass vertex ceiling');assert(old.far<=200,'distant cell ceiling');
 const prev=JSON.stringify(old.sig);box.setFPS(1);const slow=box.frame();assert.equal(slow.built,0);assert.equal(JSON.stringify(slow.sig),prev,'source geometry changed by FPS');
 const visible=box.frame(box.cam);assert(visible.far<old.far*.65,'actual camera should omit offscreen added grass');assert.equal(visible.near,old.near);
 const shown=new Set(Array.from(visible.draws,r=>r.m.serial)),M=Array.from(box.getMatrix());
 for(const row of old.draws){if(shown.has(row.m.serial)||!row.m.positions)continue;const v=row.m.positions;
  // Verify none of the vertices of a culled actual source patch enters the
  // conservative hardware clip volume. Triangle crossings are guaranteed
  // by the renderer's separating plane/AABB test.
  for(let i=0;i<v.length;i+=3){const [x,y,z]=v.slice(i,i+3),w=M[3]*x+M[7]*y+M[11]*z+M[15];const clip=[M[0]*x+M[4]*y+M[8]*z+M[12],M[1]*x+M[5]*y+M[9]*z+M[13],M[2]*x+M[6]*y+M[10]*z+M[14]];assert(w<0||clip.some(c=>Math.abs(c)>w-1e-4),'offscreen culling removed visible source vertex');}
 }
 // Preserve the supplied old ground eligibility, selected preset and upload
 // budget while moving; never rebuild a stationary, fully warmed frame.
 const shifted=box.frame(box.cam,32.4,32.2);assert(shifted.built<=(tier===1?1:2));
 report.push({geo,tier,frames,nearVerts:old.nearVerts,farVerts:old.farVerts,farCells:old.far,cameraFarCells:visible.far,range:r});
 if(geo){box.invalidate();const empty=box.frame(null,32,32,null,'14/1/0');assert.equal(empty.built,0);assert.equal(empty.near+empty.far,0);}
}
console.log('PASS actual generated grass radius, protected-ground source vertices, bounded builds, FPS-invariance, native-state restoration, clip visibility, tile invalidation:',JSON.stringify(report));
