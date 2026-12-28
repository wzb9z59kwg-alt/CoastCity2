import {mountTheoContains} from './mount-theo-layout.mjs';
import {parseNativeGLB} from './v12-native-mesh.mjs';
// Original 250,000 blades. One shared indexed mesh; no reduced/compact source.
const N=250000, SIZE=512, R=10, M=.075;
const mod=(n,d)=>(n%d+d)%d;
export function decodeGrass(input){
 const g=parseNativeGLB(input),node=g.doc.nodes.find(n=>n.name==='Grass_250000_blades');if(!node)throw Error('Full grass asset required');const p=g.doc.meshes[node.mesh].primitives[0];
 function view(id,Type,count,component){const a=g.doc.accessors[id],v=g.doc.bufferViews[a.bufferView],offset=(a.byteOffset??0)+(v.byteOffset??0);if(a.componentType!==component||a.count*({SCALAR:1,VEC3:3,VEC4:4}[a.type]??0)!==count||v.byteStride||offset+count*Type.BYTES_PER_ELEMENT>g.bin.byteLength)throw Error('Invalid original grass accessor');return new Type(g.bin.buffer,g.bin.byteOffset+offset,count);}
 const positions=view(p.attributes.POSITION,Float32Array,N*7*3,5126),colors=view(p.attributes.COLOR_0,Uint8Array,N*7*4,5121),indices=view(p.indices,Uint32Array,N*15,5125),groups=new Uint8Array(N),counts=new Uint32Array(100);
 for(let i=0;i<N;i++){const base=i*21,x=Math.floor(positions[base]),z=Math.floor(positions[base+2]),k=x*10+z;if(x<0||x>=10||z<0||z>=10||positions[base+1]!==0)throw Error('Invalid original blade');groups[i]=k;counts[k]+=15;for(let j=0;j<7;j++){const v=base+3*j;if(positions[v]<x-M||positions[v]>x+1+M||positions[v+2]<z-M||positions[v+2]>z+1+M)throw Error('Grass blade exceeds clearance margin');}for(let j=0;j<15;j++)if(Math.floor(indices[i*15+j]/7)!==i)throw Error('Invalid blade topology');}
 const starts=new Uint32Array(100);for(let i=1;i<100;i++)starts[i]=starts[i-1]+counts[i-1];const next=starts.slice(),ordered=new Uint32Array(indices.length);for(let i=0;i<N;i++){const k=groups[i];ordered.set(indices.subarray(i*15,i*15+15),next[k]);next[k]+=15;}
 return {positions,colors,indices:ordered,starts,counts,blades:N};
}
export function visibleGrassCells(x,z,getCell){
 if(!Number.isFinite(x)||!Number.isFinite(z))throw Error('Invalid grass camera');const cells=[];
 for(let i=Math.floor(x-R);i<=Math.floor(x+R);i++)for(let j=Math.floor(z-R);j<=Math.floor(z+R);j++){
  // Whole blade extent stays within the 10 m circle, not merely the cell centre.
  const dx=Math.max(Math.abs(i-M-x),Math.abs(i+1+M-x)),dz=Math.max(Math.abs(j-M-z),Math.abs(j+1+M-z));if(dx*dx+dz*dz>R*R)continue;if(mountTheoContains(i+.5,j+.5,1))continue;const q=getCell(i,j);if(!q||!q.every(Number.isFinite))continue;cells.push({x:i,z:j,y:q[0],dx:q[1],dz:q[2],sx:mod(i,10),sz:mod(j,10)});
 }return cells;
}
export async function createGrassRuntime(gl,base,{fetcher=globalThis.fetch}={}){
 const get=async(p,binary=false)=>{const r=await fetcher(new URL(p,base));if(!r.ok)throw Error('Grass data HTTP '+r.status);return binary?r.arrayBuffer():r.json();};
 const [raw,manifest]=await Promise.all([get('grass/Wurst_City_Gras_10x10.glb',true),get('grass-cells/manifest.json')]);if(manifest.tileSize!==SIZE||manifest.cellSize!==1||manifest.radius!==R||manifest.margin!==M)throw Error('Invalid grass mask');
 const g=decodeGrass(raw),buffers=[],vao=gl.createVertexArray();if(!vao)throw Error('Grass VAO allocation failed');const prior=gl.getParameter(gl.VERTEX_ARRAY_BINDING);let closed=false,busy=false,tiles=new Map(),cells=[];
 function upload(target,data){const b=gl.createBuffer();if(!b)throw Error('Grass buffer allocation failed');buffers.push(b);gl.bindBuffer(target,b);gl.bufferData(target,data,gl.STATIC_DRAW);return b;}
 try{gl.bindVertexArray(vao);upload(gl.ARRAY_BUFFER,g.positions);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,3,gl.FLOAT,false,0,0);gl.disableVertexAttribArray(1);upload(gl.ARRAY_BUFFER,g.colors);gl.enableVertexAttribArray(2);gl.vertexAttribPointer(2,4,gl.UNSIGNED_BYTE,true,0,0);gl.disableVertexAttribArray(3);upload(gl.ELEMENT_ARRAY_BUFFER,g.indices);}catch(e){for(const b of buffers)gl.deleteBuffer(b);gl.deleteVertexArray(vao);throw e;}finally{gl.bindVertexArray(prior);}
 const entries=new Map(manifest.files.map(f=>[f.key,f]));
 function lookup(x,z){const tx=Math.floor(x/SIZE),tz=Math.floor(z/SIZE),q=tiles.get(tx+','+tz);if(!q)return null;const p=(mod(x,SIZE)*SIZE+mod(z,SIZE))*3;return [q[p],q[p+1],q[p+2]];}
 function select(x,z){cells=visibleGrassCells(x,z,lookup);return cells;}
 return {async update(x,z){if(closed||busy)return;busy=true;try{const need=[];for(let i=Math.floor((x-R)/SIZE);i<=Math.floor((x+R)/SIZE);i++)for(let j=Math.floor((z-R)/SIZE);j<=Math.floor((z+R)/SIZE);j++){const f=entries.get(i+','+j);if(f)need.push(f);}const keys=new Set(need.map(f=>f.key));for(const k of tiles.keys())if(!keys.has(k))tiles.delete(k);for(const f of need){if(tiles.has(f.key))continue;const b=await get('grass-cells/'+f.file,true);if(closed)return;if(b.byteLength!==SIZE*SIZE*12)throw Error('Invalid grass tile byte length');tiles.set(f.key,new Float32Array(b));}select(x,z);}finally{busy=false;}},
 // Call after normal native draws, on the same bound material program. Camera is world XZ.
 draw(U,x,z,offset=[0,0,0]){if(closed)return 0;const now=select(x,z),prior=gl.getParameter(gl.VERTEX_ARRAY_BINDING);let blades=0;gl.bindVertexArray(vao);try{gl.vertexAttrib3f(1,0,1,0);gl.vertexAttrib1f(3,0);gl.uniform1i(U.surfaceLayer,0);gl.uniform2f(U.wind,0,0);for(const p of now){const k=p.sx*10+p.sz;gl.uniform4f(U.pose,p.x-p.sx-offset[0],p.y-p.sx*p.dx-p.sz*p.dz-offset[1],p.z-p.sz-offset[2],0);gl.uniformMatrix3fv(U.basis,false,[1,p.dx,0,0,1,0,0,p.dz,1]);gl.drawElements(gl.TRIANGLES,g.counts[k],gl.UNSIGNED_INT,g.starts[k]*4);blades+=g.counts[k]/15;}}finally{gl.bindVertexArray(prior);}return blades;},
 stats(){return {tiles:tiles.size,cells:cells.length,sourceBlades:N,visibleBlades:cells.reduce((n,p)=>n+g.counts[p.sx*10+p.sz]/15,0),gpuBytes:g.positions.byteLength+g.colors.byteLength+g.indices.byteLength,busy};},dispose(){if(closed)return;closed=true;tiles.clear();cells=[];for(const b of buffers)gl.deleteBuffer(b);gl.deleteVertexArray(vao);}};
}

