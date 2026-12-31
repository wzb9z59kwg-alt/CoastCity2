const assert=require('node:assert/strict'),fs=require('fs'),vm=require('vm');
// Run from the repository root: node tests/engine_integration_check.cjs
// Test the final generated game, not a separately maintained implementation.
const {execFileSync}=require('node:child_process');
const html=process.argv[2]?fs.readFileSync(process.argv[2],'utf8'):execFileSync(process.env.PYTHON||'python',['-c','import contextlib,sys;\nwith contextlib.redirect_stdout(sys.stderr): import server\nsys.stdout.buffer.write(server.HTML)'],{encoding:'utf8',maxBuffer:10*1024*1024});
const source=process.argv[2]?html:[...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script\s*>/gi)].map(m=>m[1]).sort((a,b)=>b.length-a.length)[0];
assert.ok(source && source.length>500000,'generated game script missing');
const range=(a,b)=>{const i=source.indexOf(a),j=source.indexOf(b,i);assert.ok(i>=0&&j>i,a);return source.slice(i,j);};
const ctx=vm.createContext({console,assert,TextDecoder,TextEncoder,performance, setTimeout,clearTimeout});
vm.runInContext(range('/* Wurst City V12 world runtime.','function wcV12DecodeGLB(buffer){'),ctx);
vm.runInContext(range('function cc36Nearby(list,x,z,r=1){','function nearestNode('),ctx);
vm.runInContext(range('function movePerson(p,dx,dz){','const TRAFFIC_MAX='),ctx);
vm.runInContext(range('function wcV12DecodeGLB(buffer){','function wcV12DrawAsset(')+
'\nfunction wcV12DrawAsset(){drawCount++} let drawCount=0,bound=null,disposed=0,uploaded=0,failUpload=false;const gl={deleteBuffer(){disposed++}};function wcV12NativeMesh(p,n,c){if(failUpload&&uploaded===1)throw Error("upload failed");uploaded++;return {b:{},p,n,c}};',ctx);
vm.runInContext(`
let seed=12345678;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
let blocks=Array.from({length:400},(_,i)=>({id:i,x:rand()*400-200,z:rand()*400-200,w:.1+rand()*18,d:.1+rand()*18,a:rand()*6.28}));
function clamp(v,a,b){return Math.max(a,Math.min(b,v));}
function hit(o,x,z,r){const dx=x-o.x,dz=z-o.z,X=Math.cos(o.a)*dx-Math.sin(o.a)*dz,Z=Math.sin(o.a)*dx+Math.cos(o.a)*dz;return Math.hypot(X-clamp(X,-o.w/2,o.w/2),Z-clamp(Z,-o.d/2,o.d/2))<r;}
for(let k=0;k<1000;k++){let x=rand()*400-200,z=rand()*400-200,r=rand()*7+.01;const brute=blocks.filter(o=>hit(o,x,z,r)).map(o=>o.id).join(',');const index=cc36Nearby(blocks,x,z,r).filter(o=>hit(o,x,z,r)).map(o=>o.id).join(',');assert.equal(index,brute);}
blocks.push({id:400,x:3,z:2,w:1,d:1,a:0});assert.ok(cc36Nearby(blocks,3,2,.1).some(o=>o.id===400));
let roomAt=null,people=[],doors=0,regionWorld={roadDist:()=>1};function ivAutoDoor(){doors++;return false;}function cc801FreeWalker(){}function cc94Walkable(p,x,z){return !(x>.47&&x<.7);}function cc48Safe(){return true;}
let p={x:0,z:0};movePerson(p,1,0);assert.ok(p.x>0&&p.x<.47);assert.equal(doors,1);p={x:0,z:0};movePerson(p,.1,.05);assert.equal(p.x,.1);assert.equal(p.z,.05);
function glb(){
 const positions=new Float32Array([0,0,0,1,0,0,0,1,0]);
 const d={asset:{version:"2.0"},buffers:[{byteLength:36}],bufferViews:[{buffer:0,byteLength:36}],accessors:[{bufferView:0,componentType:5126,type:"VEC3",count:3}],meshes:[{primitives:[{attributes:{POSITION:0}}]}],nodes:[{mesh:0,translation:[2,0,0]},{mesh:0,scale:[-1,1,1]}],scenes:[{nodes:[0,1]}]};
 const raw=new TextEncoder().encode(JSON.stringify(d)),n=(raw.length+3)&~3,b=new ArrayBuffer(12+8+n+8+36),v=new DataView(b);v.setUint32(0,0x46546c67,true);v.setUint32(4,2,true);v.setUint32(8,b.byteLength,true);v.setUint32(12,n,true);v.setUint32(16,0x4e4f534a,true);const u=new Uint8Array(b);u.fill(32,20,20+n);u.set(raw,20);v.setUint32(20+n,36,true);v.setUint32(24+n,0x004e4942,true);u.set(new Uint8Array(positions.buffer),28+n);return b;
}
const data=glb();const parts=wcV12UploadGLB(data);assert.equal(parts.length,2);assert.equal(parts[0].mesh.p[0],2);assert.equal(parts[1].mesh.p[3],0);assert.equal(parts[1].mesh.p[7],0);
uploaded=0;failUpload=true;assert.throws(()=>wcV12UploadGLB(data),/upload failed/);assert.equal(disposed,1);failUpload=false;
assert.throws(()=>wcV12UploadGLB(data.slice(0,19)),/GLB/);
console.log("1000 collider comparisons, movement substeps, GLB transform, malformed GLB and rollback passed");
`,ctx);
(async()=>{await vm.runInContext(`(async()=>{
 let loads=0;globalThis.fetch=async()=>({ok:true,headers:{get:()=>null},arrayBuffer:async()=>{loads++;return glb();}});
 const streamer=wcV12ChunkStreamer([{x:0,z:0,url:"test.glb"},{x:2,z:0,url:"test.glb"}],{radius:10,retain:15,maxPending:1});
 streamer.update(0,0);await new Promise(r=>setTimeout(r,10));streamer.render();assert.equal(loads,1);assert.equal(drawCount,2);streamer.update(100,0);assert.equal(streamer.stats().active,0);assert.equal(streamer.stats().assets,0);assert.equal(disposed,3);streamer.dispose();console.log("world streamer cache and disposal passed");
})()`,ctx)})().catch(e=>{console.error(e);process.exitCode=1;});
