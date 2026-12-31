// New V12 road network, generated from original mainland terrain. No V10 fallback.
// Junction geometry and building relocation are separate unfinished steps.
export const roadPolicy = Object.freeze({"source":"V12_NEW","legacyV10":false,"units":"metres","laneWidth":3.25});
export function selectRoadNetwork(document){
 if(document?.report?.units!=="metres"||document.report.scope!=="mainland only"||!Array.isArray(document.roads)||!document.roads.length)throw new TypeError("New surveyed V12 road document required");
 const ids=new Set();
 for(const r of document.roads){
  if(!Number.isInteger(r.id)||ids.has(r.id)||!Number.isInteger(r.a)||!Number.isInteger(r.b)||r.a===r.b||![2,4].includes(r.lanes)||r.width!==r.lanes*3.25||!Number.isFinite(r.sidewalk)||r.sidewalk<1.5||!Array.isArray(r.points)||r.points.length<2)throw new Error("Invalid V12 road record");
  ids.add(r.id);
  for(let i=0;i<r.points.length;i++){const p=r.points[i];if(!Array.isArray(p)||p.length!==3||!p.every(Number.isFinite))throw new Error("Invalid road coordinate");if(i){const q=r.points[i-1];const d=Math.hypot(p[0]-q[0],p[2]-q[2]);if(d<.001||Math.abs(p[1]-q[1])/d>.102+1e-8)throw new Error("Road grade or segment invalid");}}
 }
 if(document.report.roads!==document.roads.length)throw new Error("Road count mismatch");
 return document.roads;
}

export function indexRoadChunks(roads,chunkSize=512){
 if(!Number.isFinite(chunkSize)||chunkSize<64)throw new RangeError("Invalid chunk size");
 const chunks=new Map();
 for(const road of roads){
  const first=road.points[0],last=road.points.at(-1),margin=road.width/2+road.sidewalk;
  const x=Math.floor((first[0]+last[0])/2/chunkSize),z=Math.floor((first[2]+last[2])/2/chunkSize),key=x+","+z;
  let c=chunks.get(key);if(!c){c={key,origin:[x*chunkSize,0,z*chunkSize],roads:[],bounds:[Infinity,Infinity,-Infinity,-Infinity]};chunks.set(key,c);}
  c.roads.push(road);
  for(const p of road.points){c.bounds[0]=Math.min(c.bounds[0],p[0]-margin);c.bounds[1]=Math.min(c.bounds[1],p[2]-margin);c.bounds[2]=Math.max(c.bounds[2],p[0]+margin);c.bounds[3]=Math.max(c.bounds[3],p[2]+margin);}
 }
 return chunks;
}

export function buildRoadBuffers(chunk){
 const out={asphalt:{positions:[],indices:[]},sidewalk:{positions:[],indices:[]},curb:{positions:[],indices:[]}};
 for(const r of chunk.roads){
  const p=r.points,a=p[0],b=p.at(-1),dx=b[0]-a[0],dz=b[2]-a[2],len=Math.hypot(dx,dz);if(len<.001)throw new Error("Zero length road");
  const nx=-dz/len,nz=dx/len,half=r.width/2;
  const strip=(target,left,right,h1,h2)=>{
   const m=out[target],base=m.positions.length/3;
   for(const v of p){m.positions.push(v[0]+nx*left-chunk.origin[0],v[1]+h1,v[2]+nz*left-chunk.origin[2],v[0]+nx*right-chunk.origin[0],v[1]+h2,v[2]+nz*right-chunk.origin[2]);}
   for(let i=1;i<p.length;i++){const k=base+2*i;m.indices.push(k-2,k,k-1,k-1,k,k+1);}
  };
  strip("asphalt",half,-half,0,0);
  strip("sidewalk",half+r.sidewalk,half,.16,.16);strip("sidewalk",-half,-half-r.sidewalk,.16,.16);
  strip("curb",half,half,0,.16);strip("curb",-half,-half,.16,0);
 }
 return Object.fromEntries(Object.entries(out).map(([k,v])=>[k,{positions:new Float32Array(v.positions),indices:new Uint32Array(v.indices)}]));
}

export function buildRoadChunk(THREE,chunk,materials){
 const group=new THREE.Group();group.name="V12 roads "+chunk.key;group.position.set(...chunk.origin);
 for(const [kind,b] of Object.entries(buildRoadBuffers(chunk))){if(!b.indices.length)continue;if(!materials[kind])throw new Error("Missing road material: "+kind);const g=new THREE.BufferGeometry();g.setAttribute("position",new THREE.BufferAttribute(b.positions,3));g.setIndex(new THREE.BufferAttribute(b.indices,1));g.computeVertexNormals();g.computeBoundingSphere();group.add(new THREE.Mesh(g,materials[kind]));}
 return group;
}

export async function loadRoadNetwork(url,{fetcher=globalThis.fetch}={}){
 const response=await fetcher(url);if(!response.ok)throw new Error("V12 road data fetch failed: "+response.status);return selectRoadNetwork(await response.json());
}
