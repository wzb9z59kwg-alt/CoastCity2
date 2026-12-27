import {createNativeWorld as createArchitectureWorld,stepWalk} from './v12-native-world-architecture.mjs';
import {createParkingRuntime} from './v12-parking-runtime.mjs';
// Compose tested architecture/plaza world and optional static parking without altering the live multiplayer entry point.
export async function createLivingWorld(gl,base,{parkingManifest=null,...options}={}){
 const world=await createArchitectureWorld(gl,base,options);let parking=null;try{if(parkingManifest?.placement==='shop-only')parking=await createParkingRuntime(gl,base,parkingManifest,{fetcher:options.fetcher});}catch(e){world.dispose();throw e;}
 let closed=false;
 const ground=(x,z,ceiling=Infinity)=>{const a=world.ground(x,z,ceiling),b=parking?.height(x,z,ceiling);const h=[a,b].filter(Number.isFinite);return h.length?Math.max(...h):null;};
 const blocked=(x,z,r=.35)=>world.blocked(x,z,r)||Boolean(parking?.blocked(x,z,r));
 return {async update(x,z){if(closed)return;await Promise.all([world.update(x,z),parking?.update(x,z)]);},ground,blocked,walk:(p,dx,dz)=>stepWalk(p,dx,dz,{ground,blocked}),draw(drawMesh,offset=[0,0,0]){world.draw(drawMesh,offset);return parking?.draw(drawMesh,offset)??0;},stats(){const a=world.stats(),b=parking?.stats();return {...a,parking:b??null,legacyParkingDisabled:!!parkingManifest&&parkingManifest.placement!=='shop-only',errors:[...a.errors,...(b?.errors??[])]};},dispose(){if(closed)return;closed=true;parking?.dispose();world.dispose();}};
}
