/* Collision queries and transactional asset IO. */
(function(root){
"use strict";
function createNearbyIndex(Grid,{cell=32}={}){
  const cache=new WeakMap();
  function rebuild(list){
    const grid=new Grid([],cell),fallback=[];
    for(let i=0;i<list.length;i++){
      const o=list[i];
      if(!o||!Number.isFinite(o.x)||!Number.isFinite(o.z))continue;
      const w=o.w||0,d=o.d||0,radius=Math.hypot(w,d)*.5;
      if(!Number.isFinite(radius)){fallback.push({key:i,object:o});continue;}
      grid.set(i,{key:i,x:o.x,z:o.z,radius,object:o});
    }
    const index={grid,fallback,length:list.length};
    cache.set(list,index);return index;
  }
  function nearby(list,x,z,r=1){
    if(!Array.isArray(list))throw new TypeError("collision list");
    if(![x,z,r].every(Number.isFinite)||r<0)return list.slice();
    let index=cache.get(list);if(!index||index.length!==list.length)index=rebuild(list);
    return index.grid.query(x,z,r).concat(index.fallback).sort((a,b)=>a.key-b.key).map(row=>row.object);
  }
  nearby.invalidate=list=>cache.delete(list);
  return nearby;
}

function createUploadTransaction(upload,dispose){
  if(typeof upload!=="function"||typeof dispose!=="function")throw new TypeError("upload transaction");
  return function transaction(build){
    const created=[];
    try{
      return build((...args)=>{const mesh=upload(...args);created.push(mesh);return mesh;});
    }catch(error){
      for(const mesh of created.reverse()){try{dispose(mesh);}catch(_){}}
      throw error;
    }
  };
}

async function boundedResponse(response,{maxBytes=64*1024*1024}={}){
  if(!response?.ok)throw new Error("GLB HTTP "+(response?.status??"unknown"));
  if(!Number.isSafeInteger(maxBytes)||maxBytes<1)throw new RangeError("download budget");
  const declared=response.headers?.get?.("content-length");
  if(declared!=null&&declared!==""&&Number(declared)>maxBytes)throw new Error("GLB download limit");
  if(!response.body?.getReader){
    const data=await response.arrayBuffer();
    if(data.byteLength>maxBytes)throw new Error("GLB download limit");
    return data;
  }
  const reader=response.body.getReader(),parts=[];let total=0;
  try{
    while(true){
      const {done,value}=await reader.read();if(done)break;
      if(!(value instanceof Uint8Array))throw new Error("GLB response type");
      total+=value.byteLength;
      if(total>maxBytes){try{await reader.cancel();}catch(_){}throw new Error("GLB download limit");}
      parts.push(value);
    }
    const result=new Uint8Array(total);let offset=0;
    for(const part of parts){result.set(part,offset);offset+=part.byteLength;}
    return result.buffer;
  }finally{reader.releaseLock?.();}
}
const api={createNearbyIndex,createUploadTransaction,boundedResponse};
if(typeof module==="object"&&module.exports)module.exports=api;else root.WCGeometry=Object.freeze(api);
})(typeof globalThis!=="undefined"?globalThis:this);
