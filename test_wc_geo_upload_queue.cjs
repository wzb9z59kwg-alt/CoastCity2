// Actual module logic in an isolated deterministic VM. No source geometry is replaced.
const vm=require('vm'),fs=require('fs'),assert=require('assert/strict');
const src=fs.readFileSync(require('path').join(__dirname,'wc_geo_upload_queue.js'),'utf8');
(async()=>{
let calls=[],bound=null,mem=new Map(),seq=0,current=null;
const g={ARRAY_BUFFER:1,STATIC_DRAW:2,createBuffer(){return ++seq},bindBuffer(t,b){current=b},bufferData(t,len){mem.set(current,new Uint8Array(len))},bufferSubData(t,offset,a){mem.get(current).set(new Uint8Array(a.buffer,a.byteOffset,a.byteLength),offset)},deleteBuffer(b){mem.delete(b)}};
const c={gl:g,bound:null,console,wcOriginalColdActive:true,wcOriginalColdSerial:1,setTimeout,
 wcFurnitureBatch(cell,key,items){if(cell.gpu.has(key))return cell.gpu.get(key);calls.push({cell,key,items});const mesh={key};cell.gpu.set(key,mesh);return mesh;}};
vm.createContext(c);vm.runInContext(src+'\nthis.demand=wcFurnitureBatchDemand;this.pump=wcFurniturePump;this.upload=wcFacilityUploadProgressive;',c);
const a={gpu:new Map()},b={gpu:new Map()},items=[[{x:1},{count:4}]];
assert.equal(c.demand(a,'tiny',items,30),null);assert.equal(c.demand(b,'ultra',items,8),null);assert.equal(calls.length,0);
assert.equal(c.pump(),true);assert.equal(calls.length,1);assert.equal(calls[0].cell,b);assert.equal(calls[0].items,items);
assert.equal(c.demand(b,'ultra',[],8).key,'ultra');assert.equal(c.pump(),true);assert.equal(calls.length,2);
assert.equal(c.pump(),false);c.demand(a,'stale',items,1);c.wcOriginalColdSerial=20;assert.equal(c.pump(),false);
const buffer=new Float32Array(524310);for(let i=0;i<buffer.length;i++)buffer[i]=Math.sin(i*.012345);
const result=await c.upload(buffer,()=>true);assert.equal(result.n,buffer.length/10);assert.equal(result.bytes,buffer.byteLength);
assert.deepEqual(Buffer.from(mem.get(result.b)),Buffer.from(buffer.buffer));
let count=0;const cancelled=await c.upload(buffer,()=>++count<4);assert.equal(cancelled,null);assert.equal(mem.size,1);
console.log('PASS exact buffer bytes, no partial publish, cancellation, bounded one-pump furniture and exact priority');
})().catch(e=>{console.error(e);process.exitCode=1});
