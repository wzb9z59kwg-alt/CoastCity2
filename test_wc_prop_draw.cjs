/* The actual generated presentation helpers, in isolation. No gameplay or input logic. */
const assert=require('assert'),vm=require('vm'),fs=require('fs'),zlib=require('zlib');
const source=fs.readFileSync(0,'utf8'),mode=process.argv.find(a=>a==='main'||a==='peace')||'main';
function part(a,b){const x=source.indexOf(a),y=source.indexOf(b,x+1);assert(x>=0&&y>x,[a,b].join(' / '));return source.slice(x,y);}
let draws=[],uploads=0;
const ctx=vm.createContext({console,Math,Number,ArrayBuffer,DataView,Float32Array,Promise,location:{pathname:mode==='peace'?'/peaceful':'/'},
 bound:null,white:[1,1,1],unit:[1,1,1],quality:2,wcOriginalEye:[0,0,0],player:{x:0,z:0},weapon:0,car:null,vehicleEntry:null,mpDead:false,
 active:()=>true,cc49DancePhase:()=>0,clamp:(v,a,b)=>Math.max(a,Math.min(v,b)),gestureAmount:0,selection:0,failed:false,window:{},
 WCHumanV3:{carryAngles:()=>[0,0],carryRotate(v,a){const [x,y,z]=v,[p,r]=a,c=Math.cos(p),s=Math.sin(p),u=Math.cos(r),w=Math.sin(r),Y=c*y-s*z,Z=s*y+c*z;return [u*x+w*Z,Y,-w*x+u*Z];}},handPosition:m=>m.hand,effectMesh:()=>{throw Error('not a visual test path')},
 draw:(...args)=>draws.push(args),
 fetch:()=>new Promise(()=>{}),
 Mesh:class {constructor(){this.v=[];}box(){this.v.push(...Array(30).fill(0));}ell(){this.v.push(...Array(30).fill(0));}upload(){return {b:{i:++uploads},n:this.v.length/10};}},
 modelAt:()=>ctx.model,renderPose:()=>{},model:{wcHumanV3:true,gpu:{},hand:[.1,1.1,.2],wcPresentationLift:.25,carryMix:0},
});
const code=part('const wcRefGearAssets=','const carriedEquipment=')+
 (source.includes('function wcActorVisualGear(')?part('function wcActorVisualGear(','function wcGearState('):'')+
 part('const carriedEquipment=(()=>{','function human(p,phase=0')+
 'const ccHandGear=[];'+part('function ccLoadoutOn(){','function ccBackMesh(')+
 part('function ccHandExtra(','function ccBackDraw(')+part('function ccHeld(','function showEquipment(')+
 part('function showEquipment(','const cc49DanceDuration=')+
 part('window.ccCharPlayerDraw=function(','const mpBase=');
vm.runInContext(code,ctx);
function check(id,kind){
 ctx.weapon=id;draws.length=0;ctx.window.ccCharPlayerDraw({},10,2,20,0,[1,1,1],[1,.8,1]);
 assert.equal(draws.length,mode==='main'&&id>0?1:0,kind+' category '+id);
 if(draws.length){
   const [m,x,y,z]=draws[0];assert(m.b&&m.n>0&&[x,y,z].every(Number.isFinite));
   assert(y>2,'display root attached');
 }
}
for(let i=0;i<6;i++)check(i,'loading');
if(mode==='main')for(let i=1;i<=5;i++){
 ctx.weapon=i;draws.length=0;ctx.category=i;
 vm.runInContext(i<4?'showEquipment(model,player,10,2,20,0,0,Infinity,draw,[1,.8,1])':'ccHandExtra(category,model,10,2,20,0,[1,.8,1],0,draw)',ctx);
 assert.equal(draws.length,1);assert(draws[0][0].n>0&&draws[0].slice(1,4).every(Number.isFinite));const propSize=draws[0][6];assert(propSize[0]>1&&propSize[1]>.8&&propSize[2]>1,'cosmetic art size must not be hidden by actor hand');assert(Math.abs(propSize[1]/propSize[0]-.8)<1e-8,'uniform prop art factor preserves body aspect ratio');
}
for(const [id,key] of [[1,'pistol'],[3,'long']]){
 const bytes=zlib.gunzipSync(fs.readFileSync('wc_refprop_'+key+'.bin.gz'));
 ctx.asset=bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength);
 vm.runInContext('wcRefGearModels["'+key+'"]=wcRefGearDecode(asset,"'+key+'")',ctx);
 check(id,'loaded data');
 if(mode==='main')assert.strictEqual(draws[0][0],vm.runInContext('wcRefGearModels["'+key+'"].wcCarryMesh',ctx));
 vm.runInContext('wcRefGearModels["'+key+'"].wcCarryMesh=null',ctx);check(id,'malformed optional');
 if(mode==='main')assert.strictEqual(draws[0][0],vm.runInContext('carriedEquipment['+id+'].wcCarryMesh',ctx));
}
if(mode==='main'){
 const bytes=zlib.gunzipSync(fs.readFileSync('wc_refprop_throw.bin.gz'));
 ctx.asset=bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength);
 vm.runInContext('wcRefGearModels.throw=wcRefGearDecode(asset,"throw")',ctx);
 check(4,'existing licensed visual');assert.strictEqual(draws[0][0],vm.runInContext('wcRefGearModels.throw',ctx));
 vm.runInContext('wcRefGearModels.throw=null',ctx);check(4,'fallback retained');
 assert.strictEqual(draws[0][0],vm.runInContext('ccHandGear[4]',ctx));
}
if(mode==='main'){
 ctx.model.carryMix=1;let rests=new Set();
 for(let i=1;i<=5;i++){ctx.weapon=i;ctx.gestureAmount=0;check(i,'distinct decorative rest');rests.add(JSON.stringify([draws[0][4],draws[0][7]]));
  const [,x,y,z,yaw,,size,pitch]=draws[0],root=i<4?ctx.WCHumanV3.carryRotate([.265*size[0],.82*size[1],.055*size[2]],[pitch,yaw]):[0,0,0];
  assert(Math.hypot(x+root[0]-(10+.1),y+root[1]-(2+.25+1.1*.8),z+root[2]-(20+.2))<1e-8,'same animated attachment under visual rotation and nonuniform actor scale');
  ctx.gestureAmount=1;check(i,'original active pose');assert.equal(draws[0][4],0);assert.equal(draws[0][7]||0,0);}
 assert.equal(rests.size,5);ctx.gestureAmount=0;ctx.model.carryMix=0;
}
for(let i=1;i<=5;i++){ctx.weapon=i;ctx.car={};draws.length=0;ctx.window.ccCharPlayerDraw({});assert.equal(draws.length,0);ctx.car=null;}
console.log(mode,'all five display categories, source asset arrival/failure, empty hand and seated gate pass');
