const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const s=fs.readFileSync(process.argv[2]||path.join(__dirname,'main_tex_midq.js'),'utf8'),a=s.indexOf('function wcTexCarQueueMid('),b=s.indexOf('function wcMoreVehicleFrame()',a),actual=s.slice(a,b);
const context={console,setTimeout};
vm.runInNewContext(`
const wcTexCarMidCounts={sedan:3194,suv:3799},wcTexCarTextures=new Map(),wcMoreCache=new Map(),wcMoreWanted=new Map(),wcMoreFailures=new Map();
let wcMoreBusy=false,wcMoreActive='',wcMoreTick=200;const deleted=[],loaded=[];
function wcTexCarFetch(key,level){loaded.push(key+'-'+level);return Promise.resolve({ref:wcTexCarTextures.get(key),data:{}})}
function wcTexCarDecode(pack,key,level){return {wcSourceTexture:pack.ref,wcMoreKey:key,wcMoreLevel:level};}
function wcMoreVehicleDecode(){throw Error('unexpected fallback');}
function wcTexCarDeleteModel(m){deleted.push(m);}
${actual}
this.setup=()=>{const old={old:true};wcMoreCache.set('sedan-mid',{model:old,frame:199});wcMoreCache.set('suv-mid',{model:{old:true},frame:199});wcTexCarTextures.set('sedan',{texture:{}});return old;};
this.get=(k)=>wcMoreGet(k,'mid',1);this.pump=wcMorePump;this.state=()=>({busy:wcMoreBusy,active:wcMoreActive,wanted:[...wcMoreWanted.keys()],queued:wcMoreWanted.get('sedan-mid'),deleted,loaded,model:wcMoreCache.get('sedan-mid').model});
`,context);
(async()=>{
 const old=context.setup();assert.equal(context.get('sedan'),old);assert.equal(context.state().queued.upgrade,true);context.get('suv');assert.equal(context.state().wanted.length,1);
 context.pump();assert.equal(context.state().active,'sedan-mid');assert.equal(context.get('sedan'),old);assert.equal(context.state().wanted.length,0);
 await new Promise(r=>setTimeout(r,25));const state=context.state();assert(!state.busy);assert(state.model.wcSourceTexture);assert.equal(state.model.wcMoreLevel,'mid');assert.equal(state.deleted.length,1);assert.equal(state.deleted[0],old);assert.equal(state.loaded.length,1);console.log('resident atlas upgrade, no duplicate fetch/old buffer retained until successful upload PASS');
})().catch(e=>{console.error(e);process.exit(1)});
