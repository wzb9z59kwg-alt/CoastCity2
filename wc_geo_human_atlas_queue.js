 const wcHumanMipApproved=/*WC_HUMAN_MIP_POLICY*/false;
 // Exact decoded source atlas; never expose a partly uploaded texture.
 function wcHumanImageState(texture,fn){
  const {gl}=gpu,active=gl.getParameter(gl.ACTIVE_TEXTURE),flip=gl.getParameter(gl.UNPACK_FLIP_Y_WEBGL),premul=gl.getParameter(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL);
  try{gl.activeTexture(gl.TEXTURE0+6);gl.bindTexture(gl.TEXTURE_2D,texture);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);return fn(gl);}
  finally{gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,flip);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,premul);gl.activeTexture(active);}
 }
 function wcHumanImageParams(gl,el=null,complete=false){
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
  const pot=n=>n>0&&(n&(n-1))===0;
  if(complete&&wcHumanMipApproved&&pot(el.width)&&pot(el.height)){gl.generateMipmap(gl.TEXTURE_2D);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);}
 }
 function wcHumanImageDirect(t,el){
  let texture=null;
  try{texture=gpu.gl.createTexture();if(!texture)throw Error('Human texture allocation');wcHumanImageState(texture,gl=>{gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,el);wcHumanImageParams(gl,el,true);});t.texture=texture;t.width=el.width;t.height=el.height;t.ready=true;}
  catch(e){if(texture)gpu.gl.deleteTexture(texture);t.error=e;}
 }
 async function wcHumanImageStep(){
  const job=coldImages[0];if(!job||coldImageBusy)return;const {t}=job;
  if(!job.el){
   coldImageBusy=true;const el=new Image();el.onload=()=>{job.el=el;coldImageBusy=false;};el.onerror=()=>{t.error=Error('texture not loaded');coldImages.shift();coldImageBusy=false;};el.src=BASE+job.path;return;
  }
  const {el}=job;coldImageBusy=true;let bitmap=null;
  try{
   if(typeof createImageBitmap!=='function'){wcHumanImageDirect(t,el);coldImages.shift();return;}
   if(!job.texture){job.texture=gpu.gl.createTexture();if(!job.texture)throw Error('Human texture allocation');wcHumanImageState(job.texture,gl=>{gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,el.width,el.height,0,gl.RGBA,gl.UNSIGNED_BYTE,null);wcHumanImageParams(gl);});return;}
   const h=Math.min(Math.max(1,Math.floor(262144/el.width)),el.height-job.y);
   bitmap=await createImageBitmap(el,0,job.y,el.width,h,{imageOrientation:'none',premultiplyAlpha:'none',colorSpaceConversion:'default'});
   wcHumanImageState(job.texture,gl=>gl.texSubImage2D(gl.TEXTURE_2D,0,0,job.y,gl.RGBA,gl.UNSIGNED_BYTE,bitmap));job.y+=h;
   if(job.y===el.height){if(wcHumanMipApproved)wcHumanImageState(job.texture,gl=>wcHumanImageParams(gl,el,true));t.texture=job.texture;t.width=el.width;t.height=el.height;t.ready=true;coldImages.shift();}
  }catch(e){if(job.texture)gpu.gl.deleteTexture(job.texture);wcHumanImageDirect(t,el);coldImages.shift();}
  finally{bitmap?.close?.();coldImageBusy=false;}
 }
