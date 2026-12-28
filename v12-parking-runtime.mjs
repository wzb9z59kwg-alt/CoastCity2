import {mountTheoContains} from './mount-theo-layout.mjs';
import {createPlazaRuntime} from './v12-plaza-runtime.mjs';
import {createCarRenderer,vehicleGroundPose} from './v12-vehicle-runtime.mjs';
// Static off-street parking. No vehicle entry or driving across uncut curbs.
export async function createParkingRuntime(gl,base,manifest,{fetcher=globalThis.fetch,radius=180,maxTiles=16}={}){
 if(!Number.isFinite(radius)||radius<=0||!Array.isArray(manifest?.files)||!Number.isInteger(manifest.parkedCars))throw Error('Invalid parking manifest');
 if(manifest.placement!=='shop-only')throw Error('Only shop parking is permitted');
 const b=await fetcher(new URL('frontage/catalog.json',base).href);if(!b.ok)throw Error('Building catalog missing');const buildings=await b.json();if(!Array.isArray(buildings)||manifest.files.some(f=>!Array.isArray(f.sites)||f.sites.some(site=>site.buildingKind!=='shop'||buildings[site.buildingAsset]?.kind!=='shop'||!Number.isFinite(site.buildingDistance)||site.buildingDistance<0||site.buildingDistance>3)))throw Error('Non-shop parking site');
 const renderer=await createCarRenderer(gl,new URL('cars/',base),{fetcher,maxModelBytes:24*1024*1024,maxPackBytes:8*1024*1024,loadPerUpdate:8});
 let surfaces=null;try{
  const all=[];for(const f of manifest.files){if(!Array.isArray(f.cars)||f.cars.length!==f.colliders?.length)throw Error('Parking collider count mismatch');for(let i=0;i<f.cars.length;i++){const v=f.cars[i],a=renderer.catalog[v.asset],c=f.colliders[i];if(!a||![v.x,v.z,v.heading].every(Number.isFinite)||v.contacts?.length!==4||!v.contacts.every(Number.isFinite)||Math.floor(v.x/512)+','+Math.floor(v.z/512)!==f.key||c[0]!==v.x||c[1]!==v.z||Math.abs(c[2]-a.width)>1e-8||Math.abs(c[3]-a.length)>1e-8||c[4]!==v.heading)throw Error('Invalid original parking record');all.push(v);}}
  if(all.length!==manifest.parkedCars)throw Error('Parking car count mismatch');
  surfaces=createPlazaRuntime(gl,manifest,new URL('parking/',base),{fetcher,radius,maxTiles});let visible=[],closed=false,busy=false,errors=[];
  const ground=(x,z)=>surfaces.height(x,z);
  return {async update(x,z){if(closed||busy)return;busy=true;errors=[];try{await surfaces.update(x,z);if(closed)return;visible=all.filter(v=>!mountTheoContains(v.x,v.z,3)&&Math.hypot(v.x-x,v.z-z)<=radius&&vehicleGroundPose(v,renderer.catalog[v.asset],ground));await renderer.update(visible,x,z,radius);}catch(e){if(!closed)errors.push(String(e));}finally{busy=false;}},
   draw(drawMesh,offset=[0,0,0]){surfaces.draw(drawMesh,offset);return renderer.draw(visible,drawMesh,ground,offset);},height:(x,z,ceiling=Infinity)=>surfaces.height(x,z,ceiling),blocked:(x,z,r=.35)=>surfaces.blocked(x,z,r),stats(){return {visible:visible.length,surfaces:surfaces.stats(),models:renderer.stats(),errors:[...errors,...surfaces.stats().errors]};},dispose(){if(closed)return;closed=true;renderer.dispose();surfaces.dispose();visible=[];}};
 }catch(e){renderer.dispose();surfaces?.dispose();throw e;}
}

