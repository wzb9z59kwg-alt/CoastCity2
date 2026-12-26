/* Bounded GLB 2.0 decoding for Wurst City native geometry. */
(function(root){
"use strict";
function parseGLB(buffer,{maxBytes=64*1024*1024,maxJSON=4*1024*1024}={}){
  if(!(buffer instanceof ArrayBuffer)||buffer.byteLength<20||buffer.byteLength>maxBytes)throw new Error("GLB size");
  const d=new DataView(buffer);
  if(d.getUint32(0,true)!==0x46546c67||d.getUint32(4,true)!==2||d.getUint32(8,true)!==buffer.byteLength)throw new Error("GLB header");
  let doc=null,bin=null,chunks=0;
  for(let p=12;p<d.byteLength;){
    if(p+8>d.byteLength)throw new Error("GLB chunk header");
    const n=d.getUint32(p,true),type=d.getUint32(p+4,true);p+=8;
    if(n%4||n>d.byteLength-p)throw new Error("GLB chunk bounds");
    if(chunks++===0&&type!==0x4e4f534a)throw new Error("GLB JSON first");
    if(type===0x4e4f534a){
      if(doc||n>maxJSON)throw new Error("GLB JSON limit");
      doc=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(new Uint8Array(buffer,p,n)));
      if(!doc||typeof doc!=="object"||Array.isArray(doc)||doc.asset?.version!=="2.0")throw new Error("GLB document");
    }else if(type===0x004e4942){
      if(bin)throw new Error("GLB duplicate BIN");
      bin=buffer.slice(p,p+n);
    }
    p+=n;
  }
  if(!doc||!bin||!Array.isArray(doc.buffers)||doc.buffers.length!==1||doc.buffers[0].uri!=null)throw new Error("GLB embedded buffer required");
  const size=doc.buffers[0].byteLength;
  if(!Number.isSafeInteger(size)||size<0||size>bin.byteLength||bin.byteLength-size>3)throw new Error("GLB buffer length");
  return {doc,bin:bin.slice(0,size)};
}

function readAccessor(doc,bin,id,{maxValues=12000000}={}){
  const a=doc.accessors?.[id],v=doc.bufferViews?.[a?.bufferView];
  if(!Number.isInteger(id)||!a||!v||a.sparse||v.buffer!==0)throw new Error("GLB accessor reference");
  const n={SCALAR:1,VEC2:2,VEC3:3,VEC4:4}[a.type],size={5120:1,5121:1,5122:2,5123:2,5125:4,5126:4}[a.componentType];
  const count=a.count,offset=v.byteOffset??0,local=a.byteOffset??0,length=v.byteLength,stride=v.byteStride??n*size;
  if(!n||!size||![count,offset,local,length,stride].every(Number.isSafeInteger)||count<1||offset<0||local<0||length<0||stride<n*size||stride%size||(offset+local)%size||count*n>maxValues||offset+length>bin.byteLength||local+(count-1)*stride+n*size>length)throw new Error("GLB accessor bounds");
  if(v.byteStride!=null&&(stride<4||stride>252))throw new Error("GLB stride");
  if(a.normalized&&![5120,5121,5122,5123].includes(a.componentType))throw new Error("GLB normalized type");
  const d=new DataView(bin),out=new Float64Array(count*n),get={5120:"getInt8",5121:"getUint8",5122:"getInt16",5123:"getUint16",5125:"getUint32",5126:"getFloat32"}[a.componentType];
  for(let i=0,k=0;i<count;i++)for(let j=0;j<n;j++){
    let value=d[get](offset+local+i*stride+j*size,true);
    if(a.normalized)value=a.componentType===5120?Math.max(-1,value/127):a.componentType===5121?value/255:a.componentType===5122?Math.max(-1,value/32767):value/65535;
    if(!Number.isFinite(value))throw new Error("GLB nonfinite component");
    out[k++]=value;
  }
  return out;
}

function decodeGeometry(buffer,{maxVertices=1000000,maxNodes=4096}={}){
  const {doc,bin}=parseGLB(buffer);
  if(!Array.isArray(doc.meshes)||!Array.isArray(doc.nodes)||!Array.isArray(doc.scenes)||doc.nodes.length>maxNodes||doc.meshes.length>maxNodes)throw new Error("GLB scene limits");
  const scene=doc.scenes[doc.scene??0];if(!scene||!Array.isArray(scene.nodes))throw new Error("GLB scene");
  const active=new Set(),done=new Set(),instances=new Map();
  function visit(i,depth=0){
    if(!Number.isInteger(i)||!doc.nodes[i]||depth>128||active.has(i)||done.has(i))throw new Error("GLB node hierarchy");
    const node=doc.nodes[i];active.add(i);
    for(const [key,n] of [["matrix",16],["translation",3],["rotation",4],["scale",3]])if(node[key]!=null&&(!Array.isArray(node[key])||node[key].length!==n||!node[key].every(Number.isFinite)))throw new Error("GLB node transform");
    if(node.matrix!=null&&(node.translation!=null||node.rotation!=null||node.scale!=null))throw new Error("GLB mixed transform");
    if(node.mesh!=null){if(!Number.isInteger(node.mesh)||!doc.meshes[node.mesh])throw new Error("GLB mesh reference");instances.set(node.mesh,(instances.get(node.mesh)||0)+1);}
    if(node.children!=null&&!Array.isArray(node.children))throw new Error("GLB children");
    for(const j of node.children||[])visit(j,depth+1);
    active.delete(i);done.add(i);
  }
  for(const i of scene.nodes)visit(i);
  let total=0;
  const geometry=doc.meshes.map((mesh,meshId)=>{
    if(!Array.isArray(mesh.primitives)||!mesh.primitives.length)throw new Error("GLB primitive list");
    const positions=[],normals=[],colors=[];
    if(!instances.has(meshId))return {positions,normals,colors};
    for(const q of mesh.primitives){
      if((q.mode??4)!==4)throw new Error("GLB triangles required");
      const pa=doc.accessors?.[q.attributes?.POSITION];
      if(pa?.type!=="VEC3"||pa.componentType!==5126||pa.count>maxVertices)throw new Error("GLB position format");
      const pos=readAccessor(doc,bin,q.attributes.POSITION);
      let nor=null,vertexColor=null,colorSize=0;
      if(q.attributes.NORMAL!=null){
        const na=doc.accessors[q.attributes.NORMAL];
        if(na?.type!=="VEC3"||na.componentType!==5126||na.count!==pa.count)throw new Error("GLB normal format");
        nor=readAccessor(doc,bin,q.attributes.NORMAL);
      }
      if(q.attributes.COLOR_0!=null){
        const ca=doc.accessors[q.attributes.COLOR_0];
        if(!ca||!["VEC3","VEC4"].includes(ca.type)||ca.count!==pa.count||!(ca.componentType===5126||ca.normalized&&[5121,5123].includes(ca.componentType)))throw new Error("GLB color format");
        vertexColor=readAccessor(doc,bin,q.attributes.COLOR_0);colorSize=ca.type==="VEC3"?3:4;
      }
      let idx=null,count=pa.count;
      if(q.indices!=null){const ia=doc.accessors[q.indices];if(ia?.type!=="SCALAR"||![5121,5123,5125].includes(ia.componentType)||ia.normalized||ia.count>maxVertices)throw new Error("GLB index format");idx=readAccessor(doc,bin,q.indices);count=idx.length;}
      if(count%3||total+count*instances.get(meshId)>maxVertices)throw new Error("GLB triangle budget");
      total+=count*instances.get(meshId);
      const mat=q.material==null?null:doc.materials?.[q.material];
      if(q.material!=null&&!mat)throw new Error("GLB material reference");
      const color=mat?.pbrMetallicRoughness?.baseColorFactor??[1,1,1,1];
      if(!Array.isArray(color)||color.length!==4||!color.every(v=>Number.isFinite(v)&&v>=0&&v<=1))throw new Error("GLB material color");
      for(let k=0;k<count;k+=3){
        const ids=[0,1,2].map(j=>idx?idx[k+j]:k+j);
        if(ids.some(i=>!Number.isInteger(i)||i<0||i>=pa.count))throw new Error("GLB index bounds");
        const [a,b,c]=ids.map(i=>pos.subarray(i*3,i*3+3));
        const u=b.map((v,j)=>v-a[j]),v=c.map((v,j)=>v-a[j]),cross=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]],len=Math.hypot(...cross);
        if(len<1e-12)continue;
        for(const i of ids){
          positions.push(...pos.subarray(i*3,i*3+3));
          const normal=nor?Array.from(nor.subarray(i*3,i*3+3)):cross,nn=Math.hypot(...normal);
          normals.push(...(nn>1e-12?normal.map(v=>v/nn):cross.map(v=>v/len)));
          for(let j=0;j<3;j++)colors.push(color[j]*(vertexColor?Math.max(0,Math.min(1,vertexColor[i*colorSize+j])):1));
        }
      }
    }
    return {positions,normals,colors};
  });
  return {doc,geometry,vertices:total};
}
const api={parseGLB,readAccessor,decodeGeometry};
if(typeof module==="object"&&module.exports)module.exports=api;else root.WCAssets=Object.freeze(api);
})(typeof globalThis!=="undefined"?globalThis:this);
