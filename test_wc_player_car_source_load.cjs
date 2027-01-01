const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),zlib=require('node:zlib'),assert=require('node:assert/strict');
const root=process.env.WC_TEST_ASSETS||__dirname;
const s=fs.readFileSync(process.argv[2]||path.join(__dirname,'main_tex_midq.js'),'utf8');
const start=s.indexOf('async function wcTexCarFetch('),end=s.indexOf('function wcTexCarDecode(',start);assert(start>=0&&end>start,'actual installed route selection');
const keys=['black','classic','luxury','sport','hyper','van','sedan','suv'],context={console};
const requests=[],atlases=new Map();let driver=null;
Object.assign(context,{quality:2,fps:27,wcTexCarAssetRev:Object.fromEntries(keys.map(k=>[k,'test'])),wcTexCarCounts:Object.fromEntries(keys.map(k=>[k,1])),wcTexCarMidCounts:Object.fromEntries(keys.map(k=>[k,1])),wcTexCarTextures:atlases,wcMoreFailures:new Map(),wcMoreTick:0,wcTexCarDriverKey:()=>driver,wcTexCarAtlas:async k=>{requests.push('atlas:'+k);const ref={texture:{key:k}};atlases.set(k,ref);return ref;},fetch:async url=>{
 requests.push(url);const m=/\/assets\/(wc-(?:texcar|morecar))-([a-z]+)-(near|mid|tiny)-v1\.bin/.exec(url);assert(m,url);
 const raw=zlib.gunzipSync(fs.readFileSync(path.join(root,m[1].replace('wc-','wc_')+'_'+m[2]+'_'+m[3]+'.bin.gz')));
 return {ok:true,arrayBuffer:async()=>raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.byteLength)};
}});
vm.runInNewContext(s.slice(start,end)+'\nthis.get=wcTexCarFetch;',context);
(async()=>{
 for(const key of keys){
  atlases.clear();requests.length=0;driver=key;
  const mid=await context.get(key,'mid');assert(mid.ref===atlases.get(key));assert(mid.data.byteLength>150000);assert.equal(requests[0],'atlas:'+key);assert(requests[1].includes('wc-texcar-'+key+'-mid'));
  requests.length=0;const near=await context.get(key,'near');assert(near.ref===mid.ref||near.ref.texture.key===key);assert(near.data.byteLength>mid.data.byteLength);assert(requests.some(p=>p.includes('wc-texcar-'+key+'-near')));
  atlases.clear();requests.length=0;driver=null;
  const traffic=await context.get(key,'mid');assert(traffic instanceof ArrayBuffer||Object.prototype.toString.call(traffic)==='[object ArrayBuffer]');assert.equal(requests.length,1);assert(requests[0].includes('wc-morecar-'+key+'-mid'));
 }
 console.log('PASS all eight first driver source UV-mid and near binary requests at 27FPS; ordinary traffic keeps bounded coarse mid route');
})().catch(e=>{console.error(e);process.exit(1)});
