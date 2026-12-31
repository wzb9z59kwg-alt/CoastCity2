const fs=require('fs'),vm=require('vm'),zlib=require('zlib'),assert=require('assert/strict'),{Worker:NodeWorker}=require('worker_threads');
const source=fs.readFileSync(__dirname+'/wc_more_vehicles.js','utf8');
const range=(start,end)=>source.slice(source.indexOf(start),source.indexOf(end,source.indexOf(start)));
class BlobStub{constructor(parts){this.code=parts.join('');}}
let workerCode='';
class BrowserWorkerStub{
 constructor(){this.worker=new NodeWorker("const {parentPort}=require('worker_threads');global.self={postMessage:(v,t)=>parentPort.postMessage(v,t)};"+workerCode+"\nparentPort.on('message',d=>self.onmessage({data:d}));",{eval:true});this.worker.on('message',data=>this.onmessage?.({data}));this.worker.on('error',error=>this.onerror?.(error));}
 postMessage(v,t){this.worker.postMessage(v,t)}terminate(){return this.worker.terminate()}
}
const c=vm.createContext({Worker:BrowserWorkerStub,Blob:BlobStub,URL:{createObjectURL:b=>(workerCode=b.code,'blob:test'),revokeObjectURL(){}},Float32Array,Math,damageLevels:()=>[0,0,0,0]});
vm.runInContext(range('function wcMoreDamageState','function wcMoreUploadDamage')+range('let wcMoreDamageWorker=null','function wcMoreEvictDamage')+';this.deform=wcMoreDeform;this.state=wcMoreDamageState;this.create=wcMoreGetDamageWorker;',c);
const values=[0,2,3,12,25,43,65,88,100],expected=[0,0,1,2,3,4,5,6,6];
assert.deepEqual(values.map(v=>c.state({panelDamage:[v,0,0,0]}).levels[0]),expected);
const worker=c.create();assert(worker);
async function run(){
 for(const key of ['black','classic','luxury','sport','hyper','van','sedan','suv']){
  const name=['sedan','suv'].includes(key)?'wc_reference_'+key:'wc_morecar_'+key+'_near';
  const data=zlib.gunzipSync(fs.readFileSync(__dirname+'/'+name+'.bin.gz')),view=new DataView(data.buffer,data.byteOffset,data.byteLength);
  const a=new Float32Array(data.length/14*10);
  for(let i=0,j=0;i<data.length;i+=14,j+=10){a.set([view.getInt16(i,true)*.001,view.getInt16(i+2,true)*.001,view.getInt16(i+4,true)*.001,view.getInt8(i+6)/127,view.getInt8(i+7)/127,view.getInt8(i+8)/127,.125,.875,-1,view.getUint16(i+12,true)*.01],j);}
  const state={levels:[6,5,3,4],flat:15,burn:true};
  const copy=a.slice(),transferred=a.slice();const expected=c.deform(a,a.length,key,state,true);
  const result=await new Promise((resolve,reject)=>{worker.onmessage=e=>e.data.raw?resolve(new Float32Array(e.data.raw)):reject(Error(e.data.error));worker.onerror=reject;worker.postMessage({raw:transferred.buffer,ext:a.length,key,state,textured:true},[transferred.buffer]);});
  assert.equal(transferred.byteLength,0);assert.deepEqual(a,copy);assert.deepEqual(result,expected);
  let moved=0;for(let i=0;i<a.length;i+=10){assert.equal(result[i+6],a[i+6]);assert.equal(result[i+7],a[i+7]);assert(result[i+8]>=-1&&result[i+8]<=-.5499);assert.equal(result[i+9],a[i+9]);moved=Math.max(moved,Math.abs(result[i+2]-a[i+2]));}
  // All original non-wheel vertices that shared coordinates still meet, even
  // across different panel/glass materials. Check that the warp does not
  // collapse meaningful original triangles into mathematical zero area.
  const positions=new Map(),area=(v,i)=>{const ax=v[i+10]-v[i],ay=v[i+11]-v[i+1],az=v[i+12]-v[i+2],bx=v[i+20]-v[i],by=v[i+21]-v[i+1],bz=v[i+22]-v[i+2];return Math.hypot(ay*bz-az*by,az*bx-ax*bz,ax*by-ay*bx);};
  let seams=0,collapsed=0;
  for(let i=0;i<a.length;i+=10){if(a[i+9]>=99)continue;const k=[a[i],a[i+1],a[i+2]].join('|'),v=[result[i],result[i+1],result[i+2]],prior=positions.get(k);if(prior){assert.deepEqual(v,prior);seams++;}else positions.set(k,v);}
  for(let i=0;i<a.length;i+=30){if(area(a,i)>1e-5&&area(result,i)<1e-9)collapsed++;}
  assert(seams>1000&&collapsed===0,key+' seam/collapse '+seams+' '+collapsed);
  assert(moved>.45);console.log(key,'real worker transfer, exact deformation, UV and material preserved',a.length/30,'triangles');
 }
}
run().then(()=>{console.log('PASS actual Worker-thread geometry and damage thresholds for all eight near sources');return worker.terminate()}).catch(async e=>{console.error(e);await worker.terminate();process.exitCode=1;});
