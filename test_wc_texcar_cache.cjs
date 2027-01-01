const fs=require('fs'),vm=require('vm'),assert=require('assert');
const code=fs.readFileSync(__dirname+'/wc_texcar.js','utf8');
const sandbox={console};
vm.runInNewContext(`
const deleted=[],gl={deleteTexture:t=>deleted.push(['texture',t]),deleteBuffer:b=>deleted.push(['buffer',b])};
let bound=null,wcMoreTick=500,wcMoreDamageBytes=400,car=null;const wcMoreSourceKey=c=>c.key;
const wcMoreCache=new Map(),wcMoreDamageCache=new Map(),wcMoreDamageWanted=new Map(),wcMorePriorityKeys=new Set();
${code}
this.run=()=>{
 const put=(key,frame)=>{const ref={texture:key,frame,loading:null};wcTexCarTextures.set(key,ref);return ref;};
 const a=put('a',480),b=put('b',200),c=put('c',200),d=put('d',300);
 const m=(ref,k)=>({wcSourceTexture:ref,b:k+'buf',wcGlass:{b:k+'glass'}});
 wcMoreCache.set('a-near',{model:m(a,'a'),frame:480});
 wcMoreCache.set('b-near',{model:m(b,'b'),frame:200});
 wcMoreDamageCache.set('bdamage',{model:m(b,'bd'),frame:200,bytes:100});
 wcMoreDamageWanted.set('cqueued',{base:m(c,'c'),frame:480});
 wcMoreDamageCache.set('ddamage',{model:m(d,'dd'),frame:490,bytes:300});
 wcTexCarPrune(true);
 return {keys:[...wcTexCarTextures.keys()],cache:[...wcMoreCache.keys()],damage:[...wcMoreDamageCache.keys()],bytes:wcMoreDamageBytes,deleted};
};
this.driver=()=>{
 const put=(key,frame)=>{const ref={texture:key,frame,loading:null};wcTexCarTextures.set(key,ref);return ref;};
 wcTexCarTextures.clear();wcMoreCache.clear();wcMoreDamageCache.clear();wcMoreDamageWanted.clear();deleted.length=0;wcMoreDamageBytes=20;
 const a=put('a',480),b=put('b',481),c=put('c',482);
 const m=(ref,k)=>({wcSourceTexture:ref,b:k+'buf',wcGlass:{b:k+'glass'}});
 assertTest(!wcTexCarMakeRoom('d'),'three traffic slots only');
 car={key:'driver'};assertTest(wcTexCarMakeRoom('driver'),'reserved driver slot');
 const d=put('driver',500);
 car={key:'next'};
 wcMoreDamageWanted.set('a-pending',{base:m(a,'a')});wcMoreCache.set('b-near',{model:m(b,'b'),frame:481});wcMoreDamageCache.set('b-damage',{model:m(b,'bd'),frame:481,bytes:20});
 assertTest(wcTexCarMakeRoom('next'),'switch can obtain bounded slot');
 return {keys:[...wcTexCarTextures.keys()],bytes:wcMoreDamageBytes,deleted,cache:[...wcMoreCache.keys()]};
};
this.traffic=()=>{
 const put=(key,frame)=>{const ref={texture:key,frame,loading:null};wcTexCarTextures.set(key,ref);return ref;};
 car=null;wcMorePriorityKeys.clear();wcTexCarTextures.clear();wcMoreCache.clear();wcMoreDamageCache.clear();wcMoreDamageWanted.clear();deleted.length=0;
 const a=put('a',480),b=put('b',481),c=put('c',482);wcMorePriorityKeys.add('a');wcMorePriorityKeys.add('c');wcMorePriorityKeys.add('d');
 assertTest(wcTexCarMakeRoom('d'),'nearest priority atlas may displace only traffic atlas not in current rank');
 assertTest(!wcTexCarTextures.has('b'));assertTest(wcTexCarTextures.has('a')&&wcTexCarTextures.has('c'));put('d',500);
 const before=[...wcTexCarTextures.keys()];wcMorePriorityKeys.add('e');assertTest(!wcTexCarMakeRoom('e'),'all current ranked atlases remain protected');
 return {before,after:[...wcTexCarTextures.keys()],deleted};
};
`,Object.assign(sandbox,{assertTest:assert}));
const v=sandbox.run();assert.deepStrictEqual(Array.from(v.keys),['a','c','d']);assert.deepStrictEqual(Array.from(v.cache),['a-near']);assert.deepStrictEqual(Array.from(v.damage),['ddamage']);assert.equal(v.bytes,300);assert(v.deleted.some(x=>x[0]==='texture'&&x[1]==='b'));assert(!v.deleted.some(x=>x[1]==='a'||x[1]==='c'||x[1]==='d'));console.log('texture LRU: inactive source+damage released, active and queued retained PASS');

const d=sandbox.driver();assert.deepStrictEqual(Array.from(d.keys),['a','c','driver']);assert.equal(d.bytes,0);assert(d.deleted.some(x=>x[0]==='texture'&&x[1]==='b'));assert(!d.deleted.some(x=>x[1]==='a'));assert.equal(d.cache.length,0);console.log('PASS reserved driver atlas, bounded switch, worker-pin and eviction');
const t=sandbox.traffic();assert.deepStrictEqual(Array.from(t.before),['a','c','d']);assert.deepStrictEqual(Array.from(t.after),['a','c','d']);assert(t.deleted.some(x=>x[0]==='texture'&&x[1]==='b'));console.log('PASS current nearest-rank atlas protection and stale traffic replacement, no slot count increase');
