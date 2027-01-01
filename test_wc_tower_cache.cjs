const fs=require('fs'),vm=require('vm'),cp=require('child_process'),assert=require('assert/strict'),crypto=require('crypto');
const local=fs.readFileSync('wc_local_world.js','utf8'),facade=fs.readFileSync('wc_facade_runtime.js','utf8'),assets=fs.readFileSync('wc_original_assets.js','utf8');
const data=JSON.parse(cp.execFileSync('python',['-B','-c',"import json;from wc_new_city_tiles import world;w=world();print(json.dumps([w.tile(14,x,z) for x,z in sorted(w.houses)]))"],{maxBuffer:20*1024*1024}).toString());
function run(raw,maxCount,maxBytes){
 let uploads=0,bytes=0,peakBytes=0,live=0,peak=0,deletes=0;const digest=crypto.createHash('sha256');
 const c=vm.createContext({console,Math,URLSearchParams,location:{search:'?world=newcity'},record:m=>digest.update(m.b.digest+':'+m.n+';'),gl:{ARRAY_BUFFER:1,STATIC_DRAW:2,createBuffer(){return {}},bindBuffer(_,b){this.b=b},bufferData(_,a){uploads++;bytes+=a.byteLength;this.b.bytes=a.byteLength;this.b.digest=crypto.createHash('sha256').update(Buffer.from(a.buffer,a.byteOffset,a.byteLength)).digest('hex');live+=a.byteLength;peakBytes=Math.max(peakBytes,live);peak=Math.max(peak,uploads-deletes)},deleteBuffer(b){deletes++;live-=b.bytes||0;}}});
 const range=(s,a,b)=>s.slice(s.indexOf(a),s.indexOf(b,s.indexOf(a)));
 const f=range(facade,'function wcArchAlt(','function wcArchTag(')+range(facade,'function wcArchTag(','function wcFacade');
 const asset=range(assets,'function wcAssetHash(','\n');
 vm.runInContext(f+'\n'+assets.split('\n').find(x=>x.startsWith('function wcAssetHash'))+'\n'+raw+'\nlet bound;function bbox(r){return [Math.min(...r.map(x=>x[0])),Math.min(...r.map(x=>x[1])),Math.max(...r.map(x=>x[0])),Math.max(...r.map(x=>x[1]))]}',c);
 c.data=data;c.maxCount=maxCount;c.maxBytes=maxBytes;
 vm.runInContext('const lots=data.flatMap(raw=>wcLocalTileDecode(raw).buildings.filter(f=>f.owned));',c);
 let result=[];
 for(const spot of [[-306,82],[-148,25],[0,0],[140,160]]){const start=uploads,startBytes=bytes;for(let frame=0;frame<24;frame++){c.eye=[spot[0]+frame*.20,2,spot[1]+frame*.15];vm.runInContext('for(const f of lots)if(Math.hypot(f.x-eye[0],f.z-eye[2])<=145&&wcLocalFacadeDistance(f,eye)<113)for(const part of wcLocalMassing(f))record(wcTowerLODBuffer({...part,seed:wcTowerSeed(f)}))',c)}result.push([spot,uploads-start,bytes-startBytes,live,peakBytes,peak])}
 return {result,uploads,bytes,peakBytes,peak,drawDigest:digest.digest('hex')};
}
const candidate=local.includes('wcTowerLODGPU.size>512')?local:local.replace('wcTowerLODGPU.size>48||(wcTowerLODBytes>8000000','wcTowerLODGPU.size>512||(wcTowerLODBytes>8000000');
const old=run(candidate.replace('wcTowerLODGPU.size>512||(wcTowerLODBytes>8000000','wcTowerLODGPU.size>48||(wcTowerLODBytes>8000000'),48,8000000);
const next=run(candidate,512,8000000);
assert.equal(next.drawDigest,old.drawDigest,'source mesh draw geometry changed');assert(next.uploads<old.uploads*.07);assert(next.bytes<old.bytes*.07);assert(next.peakBytes<=8000000);
console.log(JSON.stringify({old,next}));
