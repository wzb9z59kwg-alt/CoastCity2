import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {resolve,sep} from 'node:path';
import {pathToFileURL} from 'node:url';
import {parseNativeGLB,nativeVertices} from './v12-native-mesh.mjs';
import {architecturalDetails} from './v12-architecture.mjs';
import {createNativeWorld} from './v12-native-world-architecture.mjs';
const base=pathToFileURL(resolve(process.argv[2]??'.')+sep),read=async p=>JSON.parse(await readFile(new URL(p,base),'utf8'));
const cat=await read('frontage/catalog.json');let pack=null,mesh=null,enhanced=0,triangles=0,counts={};
for(const a of cat){if(a.pack!==pack){pack=a.pack;mesh=parseNativeGLB(await readFile(new URL('packs/'+pack,base)));}const v=nativeVertices(mesh,a.sourceNodes,a.anchor).vertices,r=architecturalDetails(v,a);assert.equal(r.vertices.length%30,0);assert(r.vertices.every(Number.isFinite));if(r.vertices.length)enhanced++;triangles+=r.vertices.length/30;for(const [k,n] of Object.entries(r.counts))counts[k]=(counts[k]??0)+n;for(let i=0;i<r.vertices.length;i+=10){assert(Math.abs(r.vertices[i])<=a.width/2+.001);assert(Math.abs(r.vertices[i+2])<=a.depth/2+.001);}}
assert.equal(cat.length,500);assert(enhanced>100);assert(counts.roofVent>0&&counts.entrance>0&&counts.balcony>0&&counts.solarPanel>0);
const alive=new Set();let bound;const gl={ARRAY_BUFFER:1,STATIC_DRAW:2,createBuffer(){const b={};alive.add(b);return b},bindBuffer(_,b){bound=b},bufferData(_,v){assert(alive.has(bound)&&v.length%30===0)},deleteBuffer(b){assert(alive.delete(b))}};
const fetcher=async url=>{const b=await readFile(new URL(url));return{ok:true,json:async()=>JSON.parse(b),arrayBuffer:async()=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)}};
const world=await createNativeWorld(gl,base,{fetcher,drawRadius:85,loadPerUpdate:12,markingManifest:await read('markings/manifest.json')});for(let i=0;i<8;i++)await world.update(22752.63473561676,-16240.749663142245);const stats=world.stats();assert.equal(stats.errors.length,0);assert(stats.enhanced>0&&stats.renderable>=stats.enhanced);assert(stats.modelBytes<=80*1024*1024);let draws=0,extra=0;world.draw((m,x,y,z,yaw,a,b,layer)=>{assert(alive.has(m.b));draws++;if(layer===0&&yaw!==undefined)extra++;});assert(extra>=stats.enhanced);world.dispose();assert.equal(alive.size,0);console.log(JSON.stringify({models:cat.length,enhanced,triangles,counts,stats,draws,remainingBuffers:alive.size,scope:'original GLB geometry and simulated GPU'},null,2));
