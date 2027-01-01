// Run on real generated main and Peaceful module. Synthetic registry only
// scales the admission controller; rendering and model fits use source tests.
const fs=require('fs'),assert=require('node:assert/strict'),vm=require('vm');
const html=fs.readFileSync(process.argv[2],'utf8'),a=html.indexOf('const wcAuthorKeys='),b=html.indexOf('function wcMoreEvict',a);assert(a>=0&&b>a);
const keys=Array.from({length:100},(_,i)=>'car-'+String(i).padStart(3,'0'));keys[0]='fastback';const fit=Object.fromEntries(keys.map(k=>[k,{dimensions:[2,1.3,4.3]}]));
const textures=new Map(),cache=new Map(),damage=new Map(),wanted=new Map(),cars=[],deleted=[];
const env=vm.createContext({window:{},performance:{now:()=>1000},console,Map,Set,WeakMap,Math,wcMoreData:fit,wcMoreSourceFits:fit,wcMoreCache:cache,wcTexCarTextures:textures,wcMoreDamageCache:damage,wcMoreWanted:wanted,wcMoreDamageBytes:0,wcMoreActive:'',wcMoreTick:1000,car:null,cars,player:{x:0,z:0},wcTexCarDamagePending:r=>r.pending,wcTexCarDeleteModel:m=>deleted.push(['mesh',m.wcMoreKey]),gl:{deleteTexture:t=>deleted.push(['texture',t.key])}});
const code=html.slice(a,b).replace(/wcAuthorGroups=\{[^;]*\}/,'wcAuthorGroups='+JSON.stringify({ordinary:keys.slice(0,70),large:keys.slice(70)}));
vm.runInContext(code+'\nthis.plan=wcAuthorPlanPool;this.region=wcAuthorTileKeys;this.admit=wcAuthorRoom;this.drop=wcAuthorDrop;this.load=()=>wcAuthorLoadPlan;this.pin=()=>wcAuthorPinned;this.visual=(k,d)=>wcAuthorVisible.set(k,d);',env);
function add(k){const tex={key:k},ref={texture:tex,frame:1};textures.set(k,ref);for(const l of ['near','mid','tiny'])cache.set(k+'-'+l,{model:{wcMoreKey:k,wcSourceTexture:l==='tiny'?null:ref}});}
// All 100 source IDs must become eligible across the city, without 100 resident.
const seen=new Set();for(let x=-30;x<31;x++)for(let y=-30;y<31;y++){const r=env.region(x,y);assert.equal(r.length,6);assert.equal(new Set(r).size,6);r.forEach(k=>seen.add(k));}assert.equal(seen.size,100);
// First load starter and current region only. Hold a real active car while
// moving between regions; inactive families must free entire owned GPU sets.
let own={wcSourceModel:'fastback'};env.car=own;cars.push(own);add('fastback');env.plan();
let peak=0,visits=new Set(['fastback']);for(let step=0;step<500;step++){
 env.player.x=step*180;env.player.z=(step%13)*180;env.plan();for(const k of env.load()){
  if(textures.has(k))continue;if(env.admit(k)){add(k);visits.add(k);}assert(textures.size<=8);assert(cache.size<=24);
 }peak=Math.max(peak,textures.size);assert(textures.has('fastback'));assert.equal(cache.get('fastback-near').model.wcMoreKey,own.wcSourceModel);assert(!env.drop('fastback'));
}
assert(visits.size>80);assert(deleted.length>0);
// A pending damage job pins the atlas and a live local car never gets evicted.
for(const [k,v] of textures)if(k!=='fastback'){v.pending=true;assert(!env.drop(k));}
console.log('PASS 100-family source admission controller', seen.size,'eligible; visited',visits.size,'in 500 region steps; resident peak',peak,'families, safe whole-family evictions',deleted.length/4,'no active identity change');
