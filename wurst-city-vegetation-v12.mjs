// V12.18: original tree variants, spatial chunks, terrain-grounded placement.
export async function loadVegetation(THREE,loader,parent,{assetUrl,dataUrl,heightAt}){
 if(typeof heightAt!=="function")throw Error("Terrain sampler required");
 const [asset,response]=await Promise.all([loader.loadAsync(assetUrl),fetch(dataUrl)]);
 if(!response.ok)throw Error("Vegetation data unavailable");
 const data=await response.json(), variants=new Map(), groups=new Map();
 asset.scene.updateMatrixWorld(true);
 asset.scene.traverse(o=>{if(/^Tree_\d{3}$/.test(o.name))variants.set(Number(o.name.slice(5)),o)});
 for(const [x,z,id,s,yaw] of data.trees){
 const X=x*data.scale_m_per_map_unit,Z=z*data.scale_m_per_map_unit,Y=heightAt(X,Z);
 if(!Number.isFinite(Y)||!variants.has(id))continue;
 const key=[Math.floor(X/500),Math.floor(Z/500),id].join(":");
 if(!groups.has(key))groups.set(key,{id,rows:[]});groups.get(key).rows.push([X,Y,Z,s,yaw]);
 }
 const root=new THREE.Group(), dummy=new THREE.Object3D();
 for(const {id,rows} of groups.values()){
 const v=variants.get(id), inv=v.matrixWorld.clone().invert();
 v.traverse(o=>{if(!o.isMesh)return;const local=inv.clone().multiply(o.matrixWorld);
 const mesh=new THREE.InstancedMesh(o.geometry,o.material,rows.length);
 rows.forEach(([x,y,z,s,yaw],i)=>{dummy.position.set(x,y,z);dummy.rotation.set(0,yaw,0);dummy.scale.setScalar(s);dummy.updateMatrix();mesh.setMatrixAt(i,dummy.matrix.clone().multiply(local))});mesh.computeBoundingSphere();root.add(mesh);});
 }parent.add(root);return root;
}
export async function loadResortV1217(loader,parent,{url,x,y,z,previous}){const {scene}=await loader.loadAsync(url);scene.position.set(x,y,z);if(previous)previous.removeFromParent();parent.add(scene);return scene;}
// External GLB/JSON files must be hosted before activation. No live entrypoint changes.
