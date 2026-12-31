// Full original static meshes; all coordinates metres, Y up. No substitute assets.
export function indexFrontage(catalog,document,chunkSize=512){
 if(!Number.isFinite(chunkSize)||chunkSize<64||!Array.isArray(catalog)||!catalog.length||!Array.isArray(document?.placements))throw Error('Invalid frontage inputs');
 const names=new Set();for(const m of catalog){if(!m.id||names.has(m.id)||![m.width,m.depth,m.height].every(x=>Number.isFinite(x)&&x>0)||m.anchor?.length!==3||!m.anchor.every(Number.isFinite)||!m.sourceNodes?.length||!m.sourceNodes.every(x=>Number.isInteger(x)&&x>=0))throw Error('Invalid asset catalog');names.add(m.id);}
 if(document.report?.accepted!==document.placements.length)throw Error('Placement count mismatch');
 const chunks=new Map();for(const p of document.placements){if(!Array.isArray(p)||p.length!==12||!p.every(Number.isFinite)||!Number.isInteger(p[0])||!catalog[p[0]]||!Number.isInteger(p[1])||p[1]<0||![-1,1].includes(p[2])||p[7]<0||p.slice(8).some(h=>h>p[4]))throw Error('Invalid frontage placement');
  const [id,road,side,x,y,z,yaw]=p,m=catalog[id],cx=Math.floor(x/chunkSize),cz=Math.floor(z/chunkSize),key=cx+','+cz;let c=chunks.get(key);if(!c){c={key,origin:[cx*chunkSize,0,cz*chunkSize],rows:[],bounds:[Infinity,Infinity,-Infinity,-Infinity]};chunks.set(key,c);}c.rows.push(p);const rx=(Math.abs(Math.cos(yaw))*m.width+Math.abs(Math.sin(yaw))*m.depth)/2,rz=(Math.abs(Math.sin(yaw))*m.width+Math.abs(Math.cos(yaw))*m.depth)/2;c.bounds[0]=Math.min(c.bounds[0],x-rx);c.bounds[1]=Math.min(c.bounds[1],z-rz);c.bounds[2]=Math.max(c.bounds[2],x+rx);c.bounds[3]=Math.max(c.bounds[3],z+rz);
 }return chunks;
}
export function foundationBuffers(catalog,chunk){
 const positions=[],indices=[];for(const p of chunk.rows){const [id,, ,x,y,z,yaw]=p,m=catalog[id],c=Math.cos(yaw),s=Math.sin(yaw),w=m.width/2,d=m.depth/2,k=positions.length/3,local=[[-w,-d],[w,-d],[w,d],[-w,d]];
  for(let layer=0;layer<2;layer++)for(let i=0;i<4;i++){const [u,v]=local[i];positions.push(x+c*u+s*v-chunk.origin[0],layer?y:p[8+i]-.025,z-s*u+c*v-chunk.origin[2]);}
  indices.push(k+4,k+6,k+5,k+4,k+7,k+6);for(let i=0;i<4;i++){const j=(i+1)%4;indices.push(k+i,k+i+4,k+j,k+j,k+i+4,k+j+4);}
 }return {positions:new Float32Array(positions),indices:new Uint32Array(indices)};
}
export async function buildOriginalPrototypes(THREE,gltf,catalog){
 if(typeof gltf?.parser?.getDependency!=='function')throw Error('Original GLTF parser unavailable');const prototypes=[];
 for(const a of catalog){const parts=[],anchor=new THREE.Matrix4().makeTranslation(...a.anchor.map(v=>-v));for(const id of a.sourceNodes){const node=await gltf.parser.getDependency('node',id),root=node.clone(true);root.updateMatrixWorld(true);root.traverse(o=>{if(!o.isMesh)return;if(o.isSkinnedMesh||o.morphTargetInfluences?.length)throw Error('Unsupported animated building mesh: '+a.id);parts.push({geometry:o.geometry,material:o.material,matrix:new THREE.Matrix4().multiplyMatrices(anchor,o.matrixWorld)});});}if(!parts.length)throw Error('Missing original asset '+a.id);prototypes.push(parts);}return prototypes;
}
export function buildFrontageChunk(THREE,catalog,prototypes,chunk,foundationMaterial){
 const group=new THREE.Group();group.name='V12 frontage '+chunk.key;group.position.set(...chunk.origin);const batches=new Map();
 for(const p of chunk.rows){const [id,,,x,y,z,yaw]=p,parts=prototypes[id];if(!parts?.length)throw Error('Missing prototype '+id);const world=new THREE.Matrix4().makeRotationY(yaw);world.setPosition(x-chunk.origin[0],y,z-chunk.origin[2]);for(const part of parts){let mats=batches.get(part.geometry);if(!mats)batches.set(part.geometry,mats=new Map());let b=mats.get(part.material);if(!b)mats.set(part.material,b=[]);b.push(new THREE.Matrix4().multiplyMatrices(world,part.matrix));}}
 for(const [geo,mats] of batches)for(const [mat,matrices] of mats){const mesh=new THREE.InstancedMesh(geo,mat,matrices.length);for(let i=0;i<matrices.length;i++)mesh.setMatrixAt(i,matrices[i]);mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();mesh.castShadow=true;mesh.receiveShadow=true;group.add(mesh);}
 if(chunk.rows.length){if(!foundationMaterial)throw Error('Missing foundation material');const b=foundationBuffers(catalog,chunk),geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(b.positions,3));geo.setIndex(new THREE.BufferAttribute(b.indices,1));geo.computeVertexNormals();geo.computeBoundingSphere();const mesh=new THREE.Mesh(geo,foundationMaterial);mesh.userData.v12OwnedGeometry=true;mesh.receiveShadow=true;group.add(mesh);}return group;
}
export function disposeFrontageChunk(group){group.traverse(o=>{if(o.isInstancedMesh)o.dispose();if(o.userData.v12OwnedGeometry)o.geometry.dispose();});group.removeFromParent();}
