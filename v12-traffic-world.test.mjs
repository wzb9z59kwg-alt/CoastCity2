import assert from 'node:assert/strict';
import {resolve,sep} from 'node:path';
import {pathToFileURL} from 'node:url';
import {readFile,writeFile} from 'node:fs/promises';
import {createNativeWorld} from './v12-native-world.mjs';
import {buildTrafficGraph} from './v12-traffic.mjs';
import {createTrafficSimulation,carPointDistance} from './v12-traffic-sim.mjs';
import {createCarRenderer,vehicleGroundPose} from './v12-vehicle-runtime.mjs';
const base=pathToFileURL(resolve(process.argv[2]??'.')+sep),read=async p=>JSON.parse(await readFile(new URL(p,base),'utf8'));
let alive=new Set();const gl={ARRAY_BUFFER:1,STATIC_DRAW:2,createBuffer(){const b={};alive.add(b);return b},bindBuffer(){},bufferData(){},deleteBuffer(b){assert(alive.delete(b))}};
const fetcher=async url=>{const b=await readFile(new URL(url));return {ok:true,json:async()=>JSON.parse(b),arrayBuffer:async()=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)}};
const x=25234.681,z=-18024.394,world=await createNativeWorld(gl,base,{fetcher,drawRadius:130,loadPerUpdate:12,markingManifest:await read('markings/manifest.json')}),renderer=await createCarRenderer(gl,new URL('cars/',base),{fetcher,loadPerUpdate:12});
const graph=buildTrafficGraph((await read('traffic-roads.json')).roads),sim=createTrafficSimulation(graph,renderer.catalog,{maxVehicles:60,obstacle:(v,a)=>carPointDistance(v,a,x,z)<.6});sim.spawnAround(x,z,230,36);sim.spawnAround(x,z,650,24,230);assert.equal(sim.vehicles.length,60);
for(let i=0;i<8;i++){await world.update(x,z);await renderer.update(sim.vehicles,x,z);}
assert(world.stats().renderable>0);let groundPoses=0,drawnFrames=0,drawnCars=0;
for(let i=0;i<600;i++){sim.step(.1);if(i%10===0){await renderer.update(sim.vehicles,x,z);for(const v of sim.vehicles){if(Math.hypot(v.x-x,v.z-z)>130)continue;const pose=vehicleGroundPose(v,renderer.catalog[v.asset],world.ground);assert(pose&&Number.isFinite(pose.y));groundPoses++;}let n=0;renderer.draw(sim.vehicles,(m,px,py,pz,a,basis)=>{assert(basis?.length===9&&basis.every(Number.isFinite)&&[px,py,pz,a].every(Number.isFinite));n++;},world.ground,[0,0,0],[x,z],130);drawnCars+=n;if(n>0)drawnFrames++;}}
assert(drawnFrames>30);assert(groundPoses>100);const report={groundPoses,drawnFrames,drawnCars,world:world.stats(),traffic:sim.stats(),carCache:renderer.stats()};renderer.dispose();world.dispose();assert.equal(alive.size,0);report.remainingBuffers=alive.size;console.log(JSON.stringify(report,null,2));await writeFile(new URL('traffic-world-audit.json',base),JSON.stringify(report,null,2));
