const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
assert(process.argv[2],'pass generated game JS');const script=fs.readFileSync(process.argv[2],'utf8'),fn=script.slice(script.indexOf('async function wcTexCarFetch('),script.indexOf('function wcTexCarDecode('));
const o=vm.createContext({console,assert,Map});vm.runInContext(`
const wcTexCarTextures=new Map(),wcTexCarCounts={sedan:19326},wcTexCarMidCounts={sedan:3700},wcTexCarFailures=new Map(),wcMoreFailures=new Map(),wcTexCarAssetRev={sedan:'abc'};let wcMoreTick=1,quality=1,fps=60,fail=false,requests=[],allocations=0;
function fetch(path){requests.push(path);return Promise.resolve({ok:true,arrayBuffer:()=>Promise.resolve(path)});}
async function wcTexCarAtlas(key){allocations++;if(fail)throw Error('source texture cache budget');const ref={texture:{}};wcTexCarTextures.set(key,ref);return ref}
${fn}
this.run=async()=>{
 const p=await wcTexCarFetch('sedan','mid');assert(p.ref?.texture);assert(p.data.includes('wc-texcar-sedan-mid'));assert.equal(allocations,1);
 const q=await wcTexCarFetch('sedan','mid');assert(q.ref===p.ref);assert.equal(allocations,1);
 wcTexCarTextures.clear();quality=3;fps=60;const high=await wcTexCarFetch('sedan','mid');assert(high.includes('wc-morecar-sedan-mid'));assert.equal(allocations,1);
 quality=1;fail=true;const fallback=await wcTexCarFetch('sedan','mid');assert(fallback.includes('wc-morecar-sedan-mid'));assert(wcMoreFailures.has('sedan-mid'));
 assert(!requests.some(r=>r.includes('-near-')),'no near geometry request');};`,o);
o.run().then(()=>console.log('PASS actual runtime async UV mid fetch/cache reuse/fallback/no near fetch')).catch(e=>{console.error(e);process.exit(1)});
