// Asset catalog: 100 named shop roots, including Shop_027_Baeckerei.
export async function loadShopAssets(loader,url){
 const gltf=await loader.loadAsync(url);
 const catalog=new Map();
 gltf.scene.traverse(node=>{
  const match=/^Shop_(\d{3})(?:_|$)/.exec(node.name);
  if(match){const id=Number(match[1]);if(catalog.has(id))throw Error("Duplicate shop "+id);catalog.set(id,node);}
 });
 if(catalog.size!==100||Array.from({length:100},(_,i)=>i+1).some(id=>!catalog.has(id)))throw Error("Incomplete shop catalog");
 return catalog;
}
export function placeShop(THREE,catalog,id,site){
 const source=catalog.get(id);
 if(!source)throw Error("Unknown shop "+id);
 const model=source.clone(true);
 model.position.set(0,0,0);
 const group=new THREE.Group();
 group.add(model);
 group.updateMatrixWorld(true);
 const bounds=new THREE.Box3().setFromObject(model);
 if(bounds.isEmpty())throw Error("Empty shop "+id);
 const center=bounds.getCenter(new THREE.Vector3());
 model.position.x-=center.x;model.position.z-=center.z;model.position.y-=bounds.min.y;
 group.position.set(site.x,site.y,site.z);
 group.rotation.y=site.yaw??0;
 group.userData.shopId=id;
 return group;
}
// Requires the original GLB to be served and the world generator to call these functions.
// Collision and entrance validation remain pending.
