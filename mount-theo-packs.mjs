// Actual corrected geometry, compressed only for repository/transport limits.
// No fallback to the previous uncut mountain.
export async function loadMountTheoPacks(base,{fetcher=globalThis.fetch}={}){
 const root=new URL('mount-packs/',base);
 const read=async(url)=>{const r=await fetcher(url.href);if(!r.ok)throw Error('Mount Theo pack HTTP '+r.status);return r;};
 const manifest=await (await read(new URL('manifest.json',root))).json();
 async function decode(name){
  const m=manifest[name];
  if(!m||!Number.isSafeInteger(m.bytes)||m.bytes<=0||m.bytes>64*1024*1024||!Array.isArray(m.parts)||m.parts.length>32||!m.parts.length||!/^([0-9a-f]{64})$/.test(m.sha256))throw Error('Invalid corrected mountain manifest');
  const chunks=await Promise.all(m.parts.map(async(p,i)=>{
   if(p.file!==name+'.gz.part'+String(i).padStart(2,'0')||!Number.isSafeInteger(p.bytes)||p.bytes<=0||p.bytes>1024*1024)throw Error('Invalid mountain part');
   const b=await (await read(new URL(p.file,root))).arrayBuffer();if(b.byteLength!==p.bytes)throw Error('Mountain part length mismatch');return b;
  }));
  const out=await new Response(new Blob(chunks).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  if(out.byteLength!==m.bytes)throw Error('Corrected GLB length mismatch');
  const hash=Array.from(new Uint8Array(await globalThis.crypto.subtle.digest('SHA-256',out)),x=>x.toString(16).padStart(2,'0')).join('');
  if(hash!==m.sha256)throw Error('Corrected GLB digest mismatch');
  return out;
 }
 return Promise.all([decode('terrain'),decode('forest')]);
}
