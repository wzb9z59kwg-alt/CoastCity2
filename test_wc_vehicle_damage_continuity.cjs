const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),zlib=require('node:zlib'),assert=require('node:assert/strict'),crypto=require('node:crypto');
// CPU regression of the real source-car mesh selection/deformation. No GPU,
// physics timing, network, texture sampling or device-FPS claim. Optional
// [generated-engine.js] uses that served mode's actual installed runtime;
// WC_TEST_ASSETS can point to an intact read-only checkout during staging.
const root=process.env.WC_TEST_ASSETS||__dirname;
let source=fs.readFileSync(process.argv[2]||path.join(__dirname,'wc_more_vehicles.js'),'utf8');
if(source.includes('function modelForCar(o){let levels=damageLevels(o);')){
 const a=source.indexOf('// CC0 Mint source meshes:'),b=source.indexOf('function modelForCar(o){let levels=damageLevels(o);',a);
 assert(a>=0&&b>a,'actual installed source car runtime');source=source.slice(a,b);
}
let n=0,deleted=[];
class Mesh{constructor(){this.v=[];}box(){}ell(){}}
const workerJobs=[];
const worker={onmessage:null,onerror:null,postMessage(d){workerJobs.push(d);},terminate(){}};
const fixture={Mesh,Math,Float32Array,DataView,console,wcOriginalEye:[0,1.8,0],vehicleEntry:null,roomAt:null,wcRefCarNear:new Set(),gl:{deleteBuffer:b=>deleted.push(b)},bound:null,quality:1,fps:15,car:null,
 damageLevels:c=>[0,0,0,0],wcCabinDetail(){},wcVehicleUpload:b=>({b:++n,wcGlass:{b:++n},cc99Vertices:new Float32Array(b.v)}),
 wcMoreCopySourceTexture:(base,model)=>{if(base.wcSourceTexture)model.wcSourceTexture=base.wcSourceTexture;return model;},
 setTimeout:()=>1,clearTimeout(){},requestIdleCallback:f=>f()};
const ctx=vm.createContext(fixture);
vm.runInContext(source+`
wcMoreGetDamageWorker=()=>workerFixture;
this.api={
 pick:wcMoreDamageModel,state:wcMoreDamageState,cache:wcMoreDamageCache,bases:wcMoreCache,wanted:wcMoreDamageWanted,
 key:wcMoreDamageKey,store:wcMoreDamageStore,deform:wcMoreDeform, choose:wcMoreVehicleModel, get:wcMoreGet, fetchWanted:wcMoreWanted,
 old:c=>typeof wcMoreLastDamage==='undefined'?undefined:wcMoreLastDamage.get(c),
 reset:()=>{wcMoreDamageCache.clear();wcMoreCache.clear();wcMoreDamageWanted.clear();wcMoreDamageBytes=0;wcMoreDamageBusy=false;wcMoreTick=0;wcMoreDamageBuilds=1;},
 budget:n=>{wcMoreDamageBuilds=n;},frame:n=>{wcMoreTick=n;},evict:wcMoreEvictDamage,
};
`,Object.assign(ctx,{workerFixture:worker}));
const A=ctx.api,make=(front=18)=>({panelDamage:[front,0,0,0],damage:front});
const bytes=v=>crypto.createHash('sha256').update(Buffer.from(v.buffer,v.byteOffset,v.byteLength)).digest('hex');
function sourceModel(key,level='tiny',uv=false){
 const name=uv?'wc_texcar_'+key+'_'+level+'.bin.gz':level==='near'&&['sedan','suv'].includes(key)?'wc_reference_'+key+'.bin.gz':'wc_morecar_'+key+'_'+level+'.bin.gz';
 const raw=zlib.gunzipSync(fs.readFileSync(path.join(root,name))),d=new DataView(raw.buffer,raw.byteOffset,raw.byteLength);
 let ext=raw.length,step=14;
 if(uv){const manifest=JSON.parse(fs.readFileSync(path.join(root,'wc_texcar_mid_manifest.json'),'utf8'));const count=manifest.find(x=>x.key===key).triangles;ext=count*3*15;step=15;assert(ext<raw.length);}
 assert(ext%step===0);const a=[];
 for(let i=0;i<ext;i+=step){a.push(d.getInt16(i,true)*.001,d.getInt16(i+2,true)*.001,d.getInt16(i+4,true)*.001,d.getInt8(i+6)/127,d.getInt8(i+7)/127,d.getInt8(i+8)/127,uv?d.getUint16(i+9,true)/65535:d.getUint8(i+9)/255,uv?d.getUint16(i+11,true)/65535:d.getUint8(i+10)/255,uv?-1:d.getUint8(i+11)/255,d.getUint16(i+(uv?13:12),true)*.01);}
 // In the UV model preserve its actual densely packed cabin vertices too.
 if(uv)for(let i=ext;i<raw.length;i+=14){a.push(d.getInt16(i,true)*.001,d.getInt16(i+2,true)*.001,d.getInt16(i+4,true)*.001,d.getInt8(i+6)/127,d.getInt8(i+7)/127,d.getInt8(i+8)/127,d.getUint8(i+9)/255,d.getUint8(i+10)/255,d.getUint8(i+11)/255,0);}
 return {b:++n,wcMoreKey:key,wcMoreLevel:level,wcMoreExteriorVertices:ext/step,cc99Vertices:new Float32Array(a),...(uv?{wcSourceTexture:{texture:{}}}:{})};
}
function crush(base,model){let max=0;for(let i=0;i<base.wcMoreExteriorVertices*10;i+=10)if(base.cc99Vertices[i+9]<99&&base.cc99Vertices[i+2]>1.7)max=Math.max(max,base.cc99Vertices[i+2]-model.cc99Vertices[i+2]);return max;}
function ready(c,base){A.budget(1);return A.pick(c,base);}
function check(c,base,expected,label){assert(A.pick(c,base)===expected,label);}
let types=0,vert=0,minDent=Infinity;
for(const k of ['black','classic','luxury','sport','hyper','van','sedan','suv']){
 A.reset();const b=sourceModel(k),h=bytes(b.cc99Vertices),c=make(),prior=ready(c,b);assert(prior.wcMoreDamaged);assert(crush(b,prior)>.15);
 c.panelDamage[0]=55;A.budget(0);
 check(c,b,prior,k+' repeated crash must not briefly show intact source body when build slot unavailable');
 const next=ready(c,b);assert(next!==prior&&next.wcMoreDamaged);assert(crush(b,next)>crush(b,prior));assert.equal(bytes(b.cc99Vertices),h);types++;vert+=b.wcMoreExteriorVertices;minDent=Math.min(minDent,crush(b,prior));
}
const tiny=sourceModel('sedan'),near=sourceModel('sedan','near'),mid=sourceModel('sedan','mid'),uv=sourceModel('sedan','mid',true),van=sourceModel('van');
function install(c,b){const s=A.state(c),key=A.key(b,s);A.store(b,s,key);return A.pick(c,b);}
A.reset();let c=make(),old=install(c,near);ctx.quality=1;ctx.fps=15;c.panelDamage[0]=55;A.budget(0);
check(c,near,old,'detailed damaged geometry stays at low FPS without compact loaded');assert.equal(A.wanted.size,0);
A.bases.set('sedan-tiny',{model:tiny,frame:0});check(c,near,old,'pristine compact does not replace still-valid damaged near mesh');
const p=ready(c,tiny);check(c,near,p,'new exact tiny mesh wins as soon as built');
// LOD representation guard: no higher-detail or mismatched UV cached model
// may be substituted into a distant/legacy draw.
A.reset();c=make();old=install(c,uv);c.panelDamage[0]=55;A.budget(0);
check(c,mid,mid,'UV and legacy mid representations stay separate');check(c,tiny,tiny,'distant tiny never draws previous detailed model');
A.reset();c=make();const oldTiny=ready(c,tiny);c.panelDamage[0]=55;A.budget(0);A.bases.set('sedan-tiny',{model:tiny,frame:0});
check(c,near,oldTiny,'compatible tiny damage survives LOD upgrade while new mesh warms');
// Per-vehicle rather than borrowing severe damage from another car. Full and
// partial repairs invalidate the previous snapshot, and model changes do too.
A.reset();c=make(55);old=ready(c,tiny);let other=make(30);A.budget(0);check(other,tiny,tiny,'another car never inherits unrelated damage');c.panelDamage[0]=0;check(c,tiny,tiny,'repair immediately returns original clean model');
assert(!A.old(c));c.panelDamage[0]=30;check(c,tiny,tiny,'re-damage after repair cannot reuse old severe body');
A.reset();c=make(55);old=ready(c,tiny);A.budget(0);c.panelDamage[0]=30;check(c,tiny,tiny,'partial repair cannot show older greater damage');assert(!A.old(c));
A.reset();c=make();old=ready(c,tiny);c.panelDamage[0]=55;A.budget(0);check(c,van,van,'different source shape clears old snapshot');assert(!A.old(c));check(c,tiny,tiny,'shape changing back cannot revive old snapshot');
// Real cache eviction: no GPU object is retained by the WeakMap.
A.reset();c=make();old=ready(c,tiny);const oldKey=A.key(tiny,A.state(c));A.frame(10);
for(let f=0;f<18;f++){const d=make(f%6===0?2:f%6===1?5:f%6===2?11:f%6===3?18:f%6===4?30:55);d.panelDamage[1]=Math.floor(f/6)*11;A.frame(10+f);const ss=A.state(d);A.store(van,ss,A.key(van,ss));}
A.evict();assert(!A.cache.has(oldKey));assert(deleted.includes(old.b));c.panelDamage[0]=55;A.budget(0);check(c,tiny,tiny,'evicted GPU mesh is never reused');
// Exercise actual deferred worker scheduling and a late result. Cache keys
// include the state, so repair/new crash cannot select an unrelated late mesh.
A.reset();workerJobs.length=0;ctx.quality=3;ctx.fps=55;c=make();ctx.car=c;old=install(c,near);c.panelDamage[0]=30;A.budget(0);
check(c,near,old,'pending detailed worker uses last compatible dents');assert.equal(workerJobs.length,1);
c.panelDamage[0]=55;check(c,near,old,'second crash while worker busy keeps visible dents');assert.equal(workerJobs.length,1);
function finish(){const d=workerJobs.shift(),v=A.deform(new Float32Array(d.raw),d.ext,d.key,d.state,d.textured);worker.onmessage({data:{raw:v.buffer}});}
finish();check(c,near,old,'late earlier result must not replace current state');assert.equal(workerJobs.length,1);finish();const final=A.pick(c,near);assert(final!==old&&crush(near,final)>crush(near,old));
c.panelDamage[0]=55;c.panelDamage[1]=18;check(c,near,final,'third pending state');assert.equal(workerJobs.length,1);c.panelDamage=[0,0,0,0];check(c,near,near,'repair while worker pending');finish();c.panelDamage[0]=11;check(c,near,near,'late result after repair cannot bring old dents back');assert(!A.old(c));
// Clean selection/physics fields remain controlled by original state only.
assert.equal(near.wcMoreLevel,'near');assert.equal(tiny.wcMoreLevel,'tiny');console.log('PASS actual',types,'source vehicle types,',vert,'original tiny vertices; lowest preserved dent',minDent.toFixed(3),'m; repeated crashes, low FPS, cache/LOD/UV, repair, model switch, late async result (CPU renderer-policy regression, not live FPS).');

// Driver source detail and deformation must not get stuck at tiny LOD on slow devices.
for(const [k,id] of [['black','midnight'],['classic','harbor'],['luxury','coast-luxury'],['sport','coast-lambo'],['hyper','coast-bolide'],['van','coast-van'],['sedan','coast-sedan'],['suv','coast-suv']]){
 A.reset();A.fetchWanted.clear();workerJobs.length=0;ctx.quality=1;ctx.fps=12;let own={...make(),x:0,z:0,ownedId:id,kind:k==='van'||k==='suv'?1:0};ctx.car=own;
 // Exact model keys can be chosen by established stable source identity;
 // inject representation directly to isolate player damage on every asset.
 const base=sourceModel(k,'mid',true),small=sourceModel(k,'tiny');A.bases.set(k+'-tiny',{model:small,frame:0});
 for(let f=0;f<6;f++)A.wanted.set('traffic'+f,{priority:1,frame:f});
 assert.equal(A.pick(own,base),base,k+' slow driver must retain actual mid body');assert.equal(workerJobs.length,1);
 finish();const d=A.pick(own,base);assert(d.wcMoreDamaged&&d.wcMoreLevel==='mid'&&crush(base,d)>.1);
 own.panelDamage[0]=0;assert.equal(A.pick(own,base),base);
}
A.reset();A.fetchWanted.clear();ctx.car={x:0,z:0,ownedId:'midnight'};ctx.quality=1;ctx.fps=12;
const detailed=sourceModel('black','mid',true),compact=sourceModel('black','tiny');A.bases.set('black-tiny',{model:compact,frame:0});A.bases.set('black-mid',{model:detailed,frame:0});assert.equal(A.choose(ctx.car),detailed);
for(let f=0;f<16;f++)A.fetchWanted.set('traffic'+f,{priority:1,frame:f});A.get('hyper','mid',10);A.get('hyper','mid',1);assert.equal(A.fetchWanted.size,16);assert.equal(A.fetchWanted.get('hyper-mid').priority,10);
console.log('PASS all eight damaged player UV-mid bodies at 12 FPS; repair, priority queue and full source body selection');
