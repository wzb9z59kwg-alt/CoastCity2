import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createNativeWorld} from '../v12_stage4/v12-native-world.mjs';
import {parseNativeGLB,nativeVertices} from '../v12_stage4/v12-native-mesh.mjs';
const base=new URL('./',import.meta.url),read=async p=>JSON.parse(await readFile(new URL(p,base),'utf8'));
const alive=new Set();const gl={ARRAY_BUFFER:1,STATIC_DRAW:2,createBuffer(){const b={};alive.add(b);return b},bindBuffer(){},bufferData(){},deleteBuffer(b){assert(alive.delete(b))}};
const fetcher=async url=>{const pathname=new URL(url).pathname,local=pathname.slice(new URL('./',base).pathname.length),path=new URL((local.startsWith('paving/')||local.startsWith('markings/'))?'merged/'+local:'../v12_stage4/'+local,base);const b=await readFile(path);return {ok:true,json:async()=>JSON.parse(b),arrayBuffer:async()=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)}};
const manifest=await read('merged/paving/manifest.json'),paint=await read('merged/markings/manifest.json');assert.equal(manifest.tiles,1925);assert.equal(manifest.asphaltSlopeAudit['0.15'].triangles,0);assert.equal(paint.tiles,1919);
const world=await createNativeWorld(gl,base,{fetcher,drawRadius:65,loadPerUpdate:12,markingManifest:paint});
const roads=JSON.parse(await readFile(new URL('../v12_stage2/v12-graded-roads.json',base),'utf8')).roads;
const coords=[[25200,-18000],[15000,-21500],[30000,-16000],[23000,-25000]];
let report=[];
for(const [x,z] of coords){const road=roads.find(r=>r.points.some(p=>Math.hypot(p[0]-x,p[2]-z)<180));assert(road);const p=road.points[Math.floor(road.points.length/2)];for(let i=0;i<5;i++)await world.update(p[0],p[2]);const st=world.stats();assert(st.chunks>0&&st.visible>0&&st.renderable>0);assert.equal(st.errors.length,0);const h=world.ground(p[0],p[2]);assert(Number.isFinite(h));let draws=0;world.draw(()=>draws++);assert(draws>st.renderable);const moved=world.walk([p[0],h,p[2]],.2,0);assert(moved.every(Number.isFinite));report.push({spawn:[p[0],h,p[2]],draws,renderable:st.renderable,visible:st.visible,chunks:st.chunks,walkDistance:Math.hypot(moved[0]-p[0],moved[2]-p[2]),modelBytes:st.modelBytes,packBytes:st.packBytes});}
world.dispose();assert.equal(alive.size,0);console.log(JSON.stringify({scenes:report,remainingBuffers:alive.size,scope:'actual GLB data, simulated GPU'},null,2));
