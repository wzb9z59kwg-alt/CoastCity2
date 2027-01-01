const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const sourceDir=process.env.WC_TEST_SOURCE||__dirname;
function test(js,name){
 const start=js.indexOf('let wcCrashGlassProgram='),end=js.indexOf('function wcDrawCarOccupant',start);
 assert(start>=0&&end>start,'actual installed glass draw function');
 const calls=[],draws=[],params={blend:false,cull:false,depth:true,mode:13,src:17,dst:18,sa:19,da:20};
 const gl={BLEND:1,CULL_FACE:2,DEPTH_WRITEMASK:3,CULL_FACE_MODE:4,BLEND_SRC_RGB:5,BLEND_DST_RGB:6,BLEND_SRC_ALPHA:7,BLEND_DST_ALPHA:8,SRC_ALPHA:9,ONE_MINUS_SRC_ALPHA:10,FRONT:11,BACK:12,FRONT_AND_BACK:13,
  isEnabled:k=>k===1?params.blend:params.cull,
  getParameter:k=>({3:params.depth,4:params.mode,5:params.src,6:params.dst,7:params.sa,8:params.da})[k],
  getUniformLocation:()=>9,uniform4fv:(_,v)=>calls.push(['glass',...v]),
  enable:k=>{if(k===1)params.blend=true;else if(k===2)params.cull=true;},disable:k=>{if(k===1)params.blend=false;else if(k===2)params.cull=false;},
  blendFunc:(a,b)=>{params.src=params.sa=a;params.dst=params.da=b;},
  blendFuncSeparate:(a,b,c,d)=>{Object.assign(params,{src:a,dst:b,sa:c,da:d});},depthMask:v=>{params.depth=v;calls.push(['depth',v]);},cullFace:m=>{params.mode=m;}
 };
 let interrupt=0;
 const c={gl,prog:{},Float32Array,wcVehicleRawDraw(...args){draws.push({args,state:{...params}});if(draws.length===interrupt)throw Error('test interruption');},console};
 vm.createContext(c);vm.runInContext(js.slice(start,end),c);
 function render(m,order,failAt=0){
  const before={...params};calls.length=draws.length=0;interrupt=failAt;
  const invoke=()=>c.wcVehicleDrawGlass(m,2,3,4,.2,[.2,.3,.4],[1,1,1],.1,[0,0,0,0],[0,0,0,0],.07,[0,0,0,0]);
  if(failAt)assert.throws(invoke,/test interruption/);else invoke();
  assert.equal(draws.length,failAt||order.length);
  for(let i=0;i<draws.length;i++){
   const {args,state}=draws[i];assert(args[0]===m.wcGlass);assert.deepEqual(Array.from(args[5]),[1,1,1],'glass never car paint tint');
   assert(state.blend&&!state.depth);assert.equal(state.src,gl.SRC_ALPHA);assert.equal(state.dst,gl.ONE_MINUS_SRC_ALPHA);
   assert.equal(state.cull?state.mode:null,order[i],'far back-facing panes must draw before nearer front faces');
  }
  assert.deepEqual(params,before,'exact prior cull, blend factors/enable and depth restored even on interrupt');
  assert.deepEqual(calls[0],['glass',...(m.wcMoreGlassDamage||[0,0,0,0])]);assert.deepEqual(calls.slice(-2),[['glass',0,0,0,0],['depth',before.depth]]);
 }
 const ref={texture:{}},pane={wcSourceTexture:ref},model={wcGlass:pane,wcSourceTexture:ref,wcMoreLevel:'near',wcMoreGlassDamage:[1,0,.5,0]};
 render(model,[gl.FRONT,gl.BACK]);render(model,[gl.FRONT,gl.BACK],1);render(model,[gl.FRONT,gl.BACK],2);
 Object.assign(params,{blend:true,cull:true,depth:false,mode:gl.FRONT_AND_BACK,src:41,dst:42,sa:43,da:44});
 render({...model,wcMoreLevel:'mid'},[gl.FRONT,gl.BACK]);render({...model,wcMoreLevel:'mid'},[gl.FRONT,gl.BACK],2);
 render({wcGlass:{},wcMoreGlassDamage:[1,1,1,1]},[gl.FRONT_AND_BACK]);render({...model,wcMoreLevel:'tiny'},[gl.FRONT_AND_BACK]);render({...model,wcSourceTexture:{texture:null}},[gl.FRONT_AND_BACK]);
 console.log(name,'PASS ordered original UV near/mid, single compact draw, neutral tint, real damage uniform and exact GL state restoration including interrupted first/second pass');
}
test(fs.readFileSync(path.join(sourceDir,'wc_vehicle_physics.js'),'utf8'),'source');
for(const p of process.argv.slice(2)){const s=fs.readFileSync(p,'utf8');assert(s.includes('uniform vec4 wcCrashGlass;'));assert(s.includes('if(broken>.5||impact>.90)discard;'));assert(s.includes('fracture=max(radial,rings*.72)'));assert(s.includes('const sourceModel=wcMoreVehicleModel(o);if(sourceModel)return sourceModel;'));assert(s.includes('wcTexCarPane&&!glassPixel)discard;'));test(s,path.basename(p));}
