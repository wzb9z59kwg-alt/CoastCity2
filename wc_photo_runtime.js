// Two existing sampler slots: v5 uses spare cell 15 for original CC0 sky photos.
// Mobile v4m keeps the same 4×4 material layout at 512px per cell and uses
// only 2048² pixels, half the size of the old 2k×4k v2 texture.
function wcPhotoStart(s){
 if(s.photoState)return;
 s.photoState='loading';
 const names=['albedo','normal-rough'],max=gl.getParameter(gl.MAX_TEXTURE_SIZE);
 const desktop=(typeof quality==='undefined'||quality>=2)&&(typeof navigator==='undefined'||!(navigator.maxTouchPoints>1)||navigator.deviceMemory>=8);
 const load=version=>Promise.all(names.map(n=>new Promise((resolve,reject)=>{
  const im=new Image();im.onload=()=>resolve(im);im.onerror=()=>reject(Error(n+' atlas'));
  im.src='/assets/wc-photo-'+version+'/'+n+'.jpg';
 }))).then(images=>({version,images}));
 // No new sampler units. Devices with 4K max but limited touch RAM load v4m
 // first; full-quality desktop still uses original 1K source cells.
 const versions=[];
 if(desktop&&max>=4096&&!s.noPhotoV5)versions.push('v5');
 if(max>=2048&&!s.noPhotoV5m)versions.push('v5m');
 if(desktop&&max>=4096&&!s.noPhotoV4)versions.push('v4');
 if(max>=2048&&!s.noPhotoV4m)versions.push('v4m');
 if(desktop&&max>=4096&&!s.noPhotoV3)versions.push('v3');
 if(max>=4096&&!s.noPhotoV2)versions.push('v2');
 if(max>=2048)versions.push('v1');
 const attempt=i=>i>=versions.length?Promise.reject(Error('no photo atlas fits')):load(versions[i]).catch(()=>{const v=versions[i];s['noPhoto'+v[0].toUpperCase()+v.slice(1)]=true;return attempt(i+1);});
 attempt(0).then(({version,images})=>{s.photoImages=images;s.photoVersion=version;s.photoState='decoded';}).catch(()=>{s.photoState='fallback';});
}
function wcPhotoUpload(s){
 if(s.photoState!=='decoded')return;
 const oldFlip=gl.UNPACK_FLIP_Y_WEBGL!==undefined?gl.getParameter(gl.UNPACK_FLIP_Y_WEBGL):false,texs=[],v=s.photoVersion,sourceSky=v==='v5'||v==='v5m',baked=sourceSky||v==='v4'||v==='v4m',full=v==='v5'||v==='v4'||v==='v3',extended=v==='v2'||full,height=extended?4096:2048,width=full?4096:2048;
 try{
  if(gl.getParameter(gl.MAX_TEXTURE_SIZE)<height||s.photoImages.some(im=>im.width!==width||im.height!==height))throw Error('photo atlas limits');
  if(gl.pixelStorei)gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);
  for(let i=0;i<2;i++){
   const tex=gl.createTexture();if(!tex)throw Error('photo allocation');texs.push(tex);
   gl.activeTexture(gl.TEXTURE0+2+i);gl.bindTexture(gl.TEXTURE_2D,tex);
   gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,s.photoImages[i]);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.generateMipmap(gl.TEXTURE_2D);
   if(gl.getError()!==gl.NO_ERROR)throw Error('photo atlas upload');
  }
  for(const old of s.tex)gl.deleteTexture(old);
  s.tex=texs;s.photoState='photo';s.photoLevel=sourceSky?6:baked?5:full?4:extended?3:2;
  if(typeof window!=='undefined')window.wcPhotoMaterialStatus=sourceSky?(v==='v5m'?'photo-source-sky-mobile':'photo-source-sky-full'):baked?(v==='v4m'?'photo-source-bakes-mobile':'photo-source-bakes-full'):full?'photo-complete-source-facades':extended?'photo-source-facades':'photo';
 }catch(e){
  for(const t of texs)gl.deleteTexture(t);
  if(v&&v!=='v1'){s['noPhoto'+v[0].toUpperCase()+v.slice(1)]=true;s.photoState=null;}
  else{s.photoState='fallback';if(typeof window!=='undefined')window.wcPhotoMaterialStatus='procedural';}
  console.warn('Photo texture fallback',e);
 }finally{s.photoImages=null;if(gl.pixelStorei)gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,oldFlip);gl.activeTexture(gl.TEXTURE0);}
}
