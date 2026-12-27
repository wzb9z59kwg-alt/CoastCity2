import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {resolve,sep} from 'node:path';
import {pathToFileURL} from 'node:url';
import {buildTrafficGraph,junctionPhase} from './v12-traffic.mjs';
import {createSignalRenderer,signalGeometry,validateSignalRows} from './v12-signal-runtime.mjs';
import {createNativeWorld} from './v12-native-world.mjs';
const base=pathToFileURL(resolve(process.argv[2]??'.')+sep),signalBase=pathToFileURL(resolve(process.argv[3]??'.')+sep),read=async(url)=>JSON.parse(await readFile(url,'utf8'));
const graph=buildTrafficGraph((await read(new URL('traffic-roads.json',base))).roads),manifest=await read(new URL('manifest.json',signalBase));
const states=['red','amber','green'],geometry=states.map(signalGeometry);assert.equal(new Set(geometry.map(v=>v.length)).size,1);assert(geometry.every(v=>v.length%30===0&&v.every(Number.isFinite)));assert.notDeepEqual(geometry[0],geometry[2]);
let rows=0;const keys=new Set();for(const f of manifest.files){for(const r of validateSignalRows(await read(new URL(f.file,signalBase)),f,graph)){const key=r[0]+','+r[1];assert(!keys.has(key));keys.add(key);rows++;}}
const missing=await read(new URL('missing.json',signalBase));for(const r of missing){const key=r.join(',');assert(!keys.has(key));keys.add(key);}assert.equal(rows,manifest.placed);assert.equal(keys.size,manifest.expectedApproaches);for(const n of graph.nodes.values())if(n.out.length>=3)for(const a of n.out)assert(keys.has(n.id+','+a.edge.id));
const alive=new Set(),buffers=new Map();let bound;const gl={ARRAY_BUFFER:1,STATIC_DRAW:2,createBuffer(){const b={};alive.add(b);return b;},bindBuffer(_,b){bound=b;},bufferData(_,data){buffers.set(bound,data);},deleteBuffer(b){assert(alive.delete(b));buffers.delete(b);}};
const fetcher=async url=>{const b=await readFile(new URL(url));return{ok:true,json:async()=>JSON.parse(b),arrayBuffer:async()=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)}};
const world=await createNativeWorld(gl,base,{fetcher,markingManifest:await read(new URL('markings/manifest.json',base))});const renderer=await createSignalRenderer(gl,signalBase,graph,{fetcher,radius:180});let probes=0,drawCalls=0,phaseChecks=0,maxHeightDelta=0;const seenStates=new Set();
for(const [x,z] of [[25234.681,-18024.394],[15000,-21500],[30000,-16000],[23000,-25000]]){for(let i=0;i<8;i++)await world.update(x,z);await renderer.update(x,z);assert(renderer.stats().visible>0);const map=new Map();for(const f of manifest.files){if(Math.hypot(f.origin[0]+256-x,f.origin[2]+256-z)>550)continue;for(const r of await read(new URL(f.file,signalBase)))if(Math.hypot(r[2]-x,r[4]-z)<=180)map.set(r[2]+','+r[4],r);}
 for(let t=0;t<80;t+=2){const n=renderer.draw((m,px,py,pz,heading)=>{const r=map.get(px+','+pz);assert(r&&heading===r[5]);const state=junctionPhase(graph.nodes.get(r[0]),t).signals.find(s=>s.edge===r[1]).state;assert.deepEqual(buffers.get(m.b),geometry[states.indexOf(state)]);seenStates.add(state);phaseChecks++;if(t===0){assert(renderer.blocked(px,pz));const h=world.ground(px,pz);assert(Number.isFinite(h));maxHeightDelta=Math.max(maxHeightDelta,Math.abs(py-h));assert(Math.abs(py-h)<.002);probes++;}},t);assert(n===renderer.stats().visible);drawCalls+=n;}}
assert.equal(seenStates.size,3);await renderer.update(0,0);assert.equal(renderer.stats().visible,0);renderer.dispose();world.dispose();assert.equal(alive.size,0);
const report={rows,missing:missing.length,trianglesPerSignal:geometry[0].length/30,groundProbes:probes,phaseChecks,drawCalls,maxHeightDelta,states:[...seenStates],remainingBuffers:alive.size,scope:'actual GLB data, simulated GPU'};await writeFile(new URL('runtime-audit.json',signalBase),JSON.stringify(report,null,2));console.log(report);
