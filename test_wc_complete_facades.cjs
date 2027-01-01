const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const calls=[];let quality=3,bound=null;const white=[1,1,1],gl={ARRAY_BUFFER:1,STATIC_DRAW:2,createBuffer(){return {}},bindBuffer(){},bufferData(){},deleteBuffer(){}};
const context={quality,bound,white,gl,draw:(m)=>calls.push(m),atob,assert,console};vm.createContext(context);
const source=['wc_facade_data.js','wc_facade_complete_data.js','wc_facade_runtime.js'].map(x=>fs.readFileSync(__dirname+'/'+x,'utf8')).join('\n');
vm.runInContext(source+`
let windows=0,wall=0,glass=0;
for(const family of ['urban','factory']){
 const original=wcFacadeSource(family+'_whole_window'),planar=wcFacadeSource(family+'_whole_window_planar');
 assert(original.length>=1000*30&&planar.length<original.length&&planar.length>800*30);
 const exact=wcFacadeSource(family+'_whole_wall'),reduced=wcFacadeSource(family+'_whole_wall_planar');
 assert(reduced.length<exact.length);
 for(const mask of [1,2,4,8,3,6,12,9])for(const tier of ['source-full','source-planar']){
  const v=wcFacadeGeometry(family,3,4,3,{deep:true,depthX:1,depthZ:1,entryFace:-1,entryBay:-1,variant:1,tier,originalFaces:mask});
  assert(v.every(Number.isFinite)&&v.length%30===0);
  let glassCount=0,frames=0;
  for(let i=0;i<v.length;i+=10){const [x,y,z,nx,ny,nz,u,w,W,M]=v.slice(i,i+10);
   assert(Math.abs(x)<=4.5+.001&&Math.abs(z)<=6+.001&&y>=-.001&&y<=9.001,'envelope');
   assert(Math.hypot(nx,ny,nz)>.8&&Math.hypot(nx,ny,nz)<1.2,'normal');
   if(Math.abs(M-4.375)<.0002)glassCount++;
   if(Math.abs(M+42)<.0002||Math.abs(M+44)<.0002)frames++;
  }
  assert(glassCount>0&&frames>1000,'original source panes and frames must survive');
  glass+=glassCount/3;windows+=frames/3;
 }
 wall+=reduced.length/30;
}
let a={w:9,d:9,h:12,source:'urban',deep:true,a:0,eye:[0,1.7,14],variant:0};
wcFacadeBegin();assert(wcDrawFacade(a,0,0,0,12));assert([...wcFacadeGPU.keys()].some(k=>k.includes('source-full')||k.includes('source-planar')));assert(wcFacadeGPUBytes<=64e6);
console.log('PASS actual original source geometry/wall panes, 32 camera/LOD variants; window-frame triangles',windows,'glass tris',glass,'planar wall source tris',wall);
`,context,{timeout:35000});
