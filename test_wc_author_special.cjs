// Actual emitted main/Peaceful selection and bounded special prewarm.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const src=fs.readFileSync(process.argv[2],'utf8'),reg=JSON.parse(fs.readFileSync('wc_author_car_registry.json')),a=src.indexOf('const wcAuthorKeys='),b=src.indexOf('function wcMoreEvict',a);assert(a>=0&&b>a);
const peaceful=src.includes('wcAuthorSpecialAllowed=false'),special=Object.keys(reg).filter(k=>reg[k].trafficClass==='police'),cache=new Map(),fit=Object.fromEntries(Object.entries(reg).map(([k,v])=>[k,v.fit]));assert(special.length>=1);
const env=vm.createContext({window:{},performance:{now:()=>1},console,Math,Map,WeakMap,Set,wcMoreData:fit,wcMoreSourceFits:fit,wcMoreCache:cache,car:null,cars:[],player:{x:0,z:0}});
vm.runInContext(src.slice(a,b)+'\nthis.choose=wcAuthorChoose;this.region=wcAuthorTileKeys;this.plan=wcAuthorPlanPool;this.load=()=>wcAuthorLoadPlan;',env);
for(let x=-15;x<=15;x++)for(let y=-15;y<=15;y++)assert(env.region(x,y).every(k=>!special.includes(k)));
for(const k of special){assert(!env.window.wcAuthorRequestSpecial(k));env.plan();assert.equal(env.load().includes(k),!peaceful);for(const l of ['near','mid','tiny'])cache.set(k+'-'+l,{model:{wcSourceTexture:l==='tiny'?null:{texture:{}}}});assert.equal(env.window.wcAuthorRequestSpecial(k),!peaceful);assert.equal(env.choose({wcSourceModel:k},true),peaceful?null:k);}
// Even if special assets are the only resident models, ordinary fallback never uses them.
for(let i=0;i<100;i++)assert(!special.includes(env.choose({kind:i&1,id:i},true)));
console.log('PASS',peaceful?'Peaceful no police request or selection':'Main police request only after callout; no civilian selection',special.length,'source families');
