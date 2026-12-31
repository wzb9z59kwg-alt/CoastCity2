// Two existing sampler slots: preserve the four original 1024px photo cells.
// A taller v2 atlas adds the four actual facade source maps without extra units.
function wcPhotoStart(s){
 if(s.photoState)return;
 s.photoState='loading';
 const names=['albedo','normal-rough'];
 const canExtend=!s.noPhotoV2&&gl.getParameter(gl.MAX_TEXTURE_SIZE)>=4096;
 // Full source texture set only on desktop/high-memory devices. v2 remains
 // the bounded mobile fallback, with exact source geometry in both cases.
 const desktop=typeof navigator==='undefined'||!(navigator.maxTouchPoints>1)||navigator.deviceMemory>=8;
 const canFull=canExtend&&desktop&&!s.noPhotoV3;
 const load=version=>Promise.all(names.map(n=>new Promise((resolve,reject)=>{
  const im=new Image();im.onload=()=>resolve(im);im.onerror=()=>reject(Error(n+' atlas'));
  im.src='/assets/wc-photo-'+version+'/'+n+'.jpg';
 }))).then(images=>({version,images}));
 const legacy=()=>canExtend?load('v2').catch(()=>{s.noPhotoV2=true;return load('v1');}):load('v1');
 (canFull?load('v3').catch(()=>{s.noPhotoV3=true;return legacy();}):legacy()).then(({version,images})=>{s.photoImages=images;s.photoVersion=version;s.photoState='decoded';}).catch(()=>{s.photoState='fallback';});
}
function wcPhotoUpload(s){
 if(s.photoState!=='decoded')return;
 const texs=[],full=s.photoVersion==='v3',extended=s.photoVersion==='v2'||full,height=extended?4096:2048,width=full?4096:2048;
 try{
  if(gl.getParameter(gl.MAX_TEXTURE_SIZE)<height||s.photoImages.some(im=>im.width!==width||im.height!==height))throw Error('photo atlas limits');
  for(let i=0;i<2;i++){
   const tex=gl.createTexture();if(!tex)throw Error('photo allocation');texs.push(tex);
   gl.activeTexture(gl.TEXTURE0+2+i);gl.bindTexture(gl.TEXTURE_2D,tex);
   gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,s.photoImages[i]);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.generateMipmap(gl.TEXTURE_2D);
   if(gl.getError()!==gl.NO_ERROR)throw Error('photo atlas upload');
  }
  for(const old of s.tex)gl.deleteTexture(old);
  s.tex=texs;s.photoState='photo';s.photoLevel=full?4:extended?3:2;window.wcPhotoMaterialStatus=full?'photo-complete-source-facades':extended?'photo-source-facades':'photo';
 }catch(e){for(const t of texs)gl.deleteTexture(t);if(full){s.noPhotoV3=true;s.photoState=null;}else if(extended){s.noPhotoV2=true;s.photoState=null;}else{s.photoState='fallback';window.wcPhotoMaterialStatus='procedural';}console.warn('Photo texture fallback',e);}
 finally{s.photoImages=null;gl.activeTexture(gl.TEXTURE0);}
}
