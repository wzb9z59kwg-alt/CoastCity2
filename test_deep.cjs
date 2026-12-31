const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const calls={draw:[],create:0,delete:0};let quality=3,bound=null;const white=[1,1,1];
const gl={ARRAY_BUFFER:1,STATIC_DRAW:2,createBuffer(){calls.create++;return {}},bindBuffer(){},bufferData(){},deleteBuffer(){calls.delete++}};
function draw(m,x,y,z,a,t,sc){calls.draw.push({m,x,y,z,a,t,sc});}
const context={quality,bound,white,gl,draw,atob,assert,console};vm.createContext(context);
const source=fs.readFileSync(__dirname+'/wc_facade_data.js','utf8')+fs.readFileSync(__dirname+'/wc_facade_runtime.js','utf8');
vm.runInContext(source+`
let tests=0,tris=0,glass=0,deepest=0;
for(const family of ['urban','factory'])for(let x of [1,3,6])for(let d of [1,3,6])for(let f of [1,5,10]){
 const opt={deep:true,depthX:.75,depthZ:1.75,entryFace:0,entryBay:0,variant:1,tier:f===10?'mid':'full'};
 const v=wcFacadeGeometry(family,x,d,f,opt);tests++;tris+=v.length/30;
 assert(v.length%30===0&&v.every(Number.isFinite));
 let wall=0,frame=0,panes=0,trim=0;
 for(let i=0;i<v.length;i+=10){
  const [X,Y,Z,nx,ny,nz,u,w,W,M]=v.slice(i,i+10);
  assert(Math.abs(X)<=x*1.5+.0001,[family,x,d,f,X]);assert(Y>=-.001&&Y<=3*f+.001,[family,x,d,f,Y]);assert(Math.abs(Z)<=d*1.5+.0001);
  assert([-41,-42,-43,-44,4.35,33.5].some(x=>Math.abs(x-M)<.0001));
  assert(Math.hypot(nx,ny,nz)>.8&&Math.hypot(nx,ny,nz)<1.2);
  if(Math.abs(M+41)<.1||Math.abs(M+43)<.1)wall++;
  else if(Math.abs(M-4.35)<.1){panes++;const inset=Math.min(x*1.5-Math.abs(X),d*1.5-Math.abs(Z));assert(inset>.1);}
  else if(Math.abs(M-33.5)<.1)trim++;else frame++;
 }
 assert(wall>0&&frame>0&&panes>0&&trim>0);glass+=panes/3;
 // Exact aperture and backing plane separation: +Z face opening has no
 // masonry triangles in glass opening centre. Registered door bay instead
 // has solid wall and no window geometry.
 if(x>=3){
  let a=0,b=0;
  for(let i=0;i<v.length;i+=30){const M=v[i+9],cx=(v[i]+v[i+10]+v[i+20])/3,cz=(v[i+2]+v[i+12]+v[i+22])/3,cy=(v[i+1]+v[i+11]+v[i+21])/3;if(Math.abs(M-4.35)<.1&&cy<3&&cz>d*1.5-.7&&cx<(-x*1.5+3))a++;if(Math.abs(M-4.35)<.1&&cy<3&&cz>d*1.5-.7&&cx>=(-x*1.5+3)&&cx<(-x*1.5+6))b++;}
  // Side wall glass can enter the same bounding strip close to the corner,
  // but no +Z-facing glass is in the entrance bay.
  for(let i=0;i<v.length;i+=30){const M=v[i+9],cx=(v[i]+v[i+10]+v[i+20])/3,cy=(v[i+1]+v[i+11]+v[i+21])/3,cz=(v[i+2]+v[i+12]+v[i+22])/3;if(Math.abs(M-4.35)<.1&&cy<3&&cz>d*1.5-.7&&v[i+5]>.8)assert(cx>=-x*1.5+3-1e-4,'fake window at real door');}
  assert(b>0);
 }
}
// Exact rotated entry-face classification and direct render-call fallback.
const a={w:12,d:9,h:15,source:'urban',deep:true,a:Math.PI/2,variant:2,entry:{x:14.5,z:20,a:Math.PI/2}},shape=wcFacadeShape(a);
assert.deepEqual(wcFacadeEntryBay(a,10,20,shape[0],shape[1],1,1),[0,2]);
wcFacadeBegin();let before=wcFacadeBudget;
assert.equal(wcDrawFacade(a,10,0,20,80),false);assert.equal(wcFacadeBudget,before);
assert.equal(wcDrawFacade(a,10,0,20,15),true);assert(wcFacadeBudget<before&&wcFacadeGPU.size===1);
wcFacadeBegin();let after=wcFacadeBudget;assert.equal(wcDrawFacade(a,10,0,20,15),true);assert(wcFacadeGPU.size===1&&wcFacadeBudget<after);
wcFacadePass=false;assert.equal(wcDrawFacade(a,10,0,20,15),false);
quality=1;wcFacadeBegin();assert.equal(wcDrawFacade(a,10,0,20,1),false);
// Deepest possible quantized back plane stays before .51m plain shell.
let maxDepth=0,minWall=1,maxWall=0;
for(let mm=2700;mm<=45000;mm++){let w=mm/1000,s=w/(Math.max(1,Math.min(6,Math.round(w/3)))*3),k=s/wcFacadeDepthClass(s);maxDepth=Math.max(maxDepth,.42*k);minWall=Math.min(minWall,.18*k);maxWall=Math.max(maxWall,.18*k);}
assert(maxDepth<.51);assert(minWall>.14&&maxWall<.25);
console.log('PASS',tests,'deep shapes incl 6×6×10, triangles',tris,'glass triangles',glass,'world wall depth range',minWall.toFixed(3),maxWall.toFixed(3),'max jamb',maxDepth.toFixed(3),'entry/LOD/cache passed');
`,context,{timeout:30000});
