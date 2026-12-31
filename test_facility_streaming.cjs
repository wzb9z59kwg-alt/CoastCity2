const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm'),path=require('path');
const cp=require('child_process');
function actualFixture(file){return cp.execFileSync('python',['-c',`import sys
import wc_new_city_tiles as d
w=d.world()
name=sys.argv[1]
if name=='airport_terminal.bin':
 data=d.route('/api/wc-new-city/airport/2/4')[1]
elif name=='airport_runway.bin':
 data=b''.join(d.route(f'/api/wc-new-city/airport/{x}/{z}')[1] for x,z in [(1,1),(3,2),(3,3)])
elif name=='harbor.bin':
 data=b''.join(d.route(f'/api/wc-new-city/landmark/harbor/{x}/{z}')[1] for x,z in w.harbor['tiles'])
else:raise ValueError(name)
sys.stdout.buffer.write(data)`,file],{cwd:__dirname,maxBuffer:40*1024*1024});}
(async()=>{
 const s=fs.readFileSync(process.argv[2]||path.join(__dirname,'wc_local_world.js'),'utf8'),i=s.indexOf('const wcFacilityRGB='),j=s.indexOf('// Loading one original facility tile',i);let upload=null,uploads=0,yields=0;
 const c=vm.createContext({performance,setTimeout:(fn,ms)=>{yields++;return setTimeout(fn,ms)},gl:{ARRAY_BUFFER:1,STATIC_DRAW:2,createBuffer(){return{}},bindBuffer(){},bufferData(_,v){uploads++;upload=v}},bound:null});
 vm.runInContext(s.slice(i,j)+'\nthis.d=wcFacilityVertices;this.a=wcFacilityMeshFastAsync;',c);
 let r=actualFixture('airport_terminal.bin'),ab=r.buffer.slice(r.byteOffset,r.byteOffset+r.byteLength),n=ab.byteLength/21,start=performance.now();
 const expected=c.d(ab,1173,2415,'airport');let ticks=0,live=setInterval(()=>ticks++,10);
 let mesh=await c.a(ab,1173,2415,'airport',()=>true);clearInterval(live);
 assert.equal(mesh.n,n*3);assert.equal(mesh.bytes,expected.byteLength);assert.equal(upload.length,expected.length);
 for(let i=0;i<upload.length;i+=731)assert.equal(upload[i],expected[i]);
 assert(yields>15&&ticks>10,'decode did not yield');
 const old=uploads;let calls=0;mesh=await c.a(ab,1173,2415,'airport',()=>++calls<3);assert.equal(mesh,null);assert.equal(uploads,old);
 console.log('PASS asynchronous decoder exact sampled equivalence, stale cancellation/no upload,',yields,'yields',ticks,'10ms timer ticks during real largest tile',Math.round(performance.now()-start)+'ms incl sync comparison');
})().catch(e=>{console.error(e);process.exit(1)});
