// The original full-detail GLB is stored in binary parts because of upload limits.
// This loader verifies lengths and digest before returning the byte-identical source.
export async function loadMountTheoSource(base,{fetcher=globalThis.fetch}={}){
 const root=new URL('assets/mount-theo/',base),r=await fetcher(new URL('manifest.json',root));
 if(!r.ok)throw Error('Mount Theo manifest HTTP '+r.status);
 const m=await r.json();if(m.name!=='Alpenberg_2400hm.glb'||m.height!==2400||m.parts.length!==14||m.bytes!==30497200||m.sha256!=='21b579bb9e22cbf9039e35af11d05d7ecd743d60a81f008173a593543c50c8a4')throw Error('Invalid original mountain manifest');
 const out=new Uint8Array(m.bytes);let offset=0;
 for(const [i,p] of m.parts.entries()){
  if(p.file!=='Alpenberg_2400hm.glb.part'+String(i).padStart(2,'0')||!Number.isInteger(p.bytes)||p.bytes<=0||offset+p.bytes>out.length)throw Error('Invalid mountain part');
  const q=await fetcher(new URL(p.file,root));if(!q.ok)throw Error('Mount Theo part HTTP '+q.status);
  const bytes=new Uint8Array(await q.arrayBuffer());if(bytes.length!==p.bytes)throw Error('Original mountain part size mismatch');
  out.set(bytes,offset);offset+=bytes.length;
 }
 const v=new DataView(out.buffer);
 if(offset!==out.length||v.getUint32(0,true)!==0x46546c67||v.getUint32(4,true)!==2||v.getUint32(8,true)!==out.byteLength)throw Error('Invalid original GLB');
 if(!globalThis.crypto?.subtle)throw Error('SHA-256 unavailable; use HTTPS or the offline assembler');
 const hash=Array.from(new Uint8Array(await globalThis.crypto.subtle.digest('SHA-256',out)),x=>x.toString(16).padStart(2,'0')).join('');if(hash!==m.sha256)throw Error('Original mountain SHA-256 mismatch');
 return out.buffer;
}
