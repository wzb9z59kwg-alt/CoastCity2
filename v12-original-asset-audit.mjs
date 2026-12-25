// Validate GLB containers before admitting original assets into world streaming.
export function auditGLB(buffer) {
  const bytes = buffer instanceof Uint8Array ? buffer : new Uint8Array(buffer);
  const v = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  if (bytes.length < 20 || v.getUint32(0,true)!==0x46546c67 || v.getUint32(4,true)!==2 || v.getUint32(8,true)!==bytes.length) throw Error("Invalid GLB header");
  let offset=12, doc, bin=0, count=0;
  while(offset<bytes.length){
    if(offset+8>bytes.length) throw Error("Truncated chunk header");
    const n=v.getUint32(offset,true), type=v.getUint32(offset+4,true);
    offset+=8;
    if(n%4 || n>bytes.length-offset) throw Error("Invalid chunk length");
    if(count++===0 && type!==0x4e4f534a) throw Error("Missing initial JSON chunk");
    if(type===0x4e4f534a){if(doc) throw Error("Duplicate JSON"); doc=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(bytes.subarray(offset,offset+n)));}
    if(type===0x004e4942) bin=n;
    offset+=n;
  }
  if(!doc || doc.asset?.version!=="2.0" || !doc.meshes?.length) throw Error("Missing original mesh data");
  if(doc.buffers?.[0] && !doc.buffers[0].uri && doc.buffers[0].byteLength>bin) throw Error("Missing binary data");
  return {meshes:doc.meshes.length, materials:doc.materials?.length??0, textures:doc.textures?.length??0, externalResources:[...(doc.buffers??[]),...(doc.images??[])].map(x=>x.uri).filter(x=>x && !x.startsWith("data:"))};
}
