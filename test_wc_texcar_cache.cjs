const fs=require('fs'),vm=require('vm'),assert=require('assert');
const code=fs.readFileSync(__dirname+'/wc_texcar.js','utf8');
const sandbox={console};
vm.runInNewContext(`
const deleted=[],gl={deleteTexture:t=>deleted.push(['texture',t]),deleteBuffer:b=>deleted.push(['buffer',b])};
let bound=null,wcMoreTick=500,wcMoreDamageBytes=400;
const wcMoreCache=new Map(),wcMoreDamageCache=new Map(),wcMoreDamageWanted=new Map();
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
`,sandbox);
const v=sandbox.run();assert.deepStrictEqual(Array.from(v.keys),['a','c','d']);assert.deepStrictEqual(Array.from(v.cache),['a-near']);assert.deepStrictEqual(Array.from(v.damage),['ddamage']);assert.equal(v.bytes,300);assert(v.deleted.some(x=>x[0]==='texture'&&x[1]==='b'));assert(!v.deleted.some(x=>x[1]==='a'||x[1]==='c'||x[1]==='d'));console.log('texture LRU: inactive source+damage released, active and queued retained PASS');
