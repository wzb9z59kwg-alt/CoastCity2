/* Exact original foliage texture, cooperatively uploaded in source-resolution
 * rows. No mipmap/filter/material/geometry or texture byte downgrade. */
var wcStartupLeafBusy=false;
function wcStartupLeafSchedule(fn){requestAnimationFrame(()=>{try{fn();}catch(e){console.warn('Leaf upload scheduling:',e);}});}
function wcStartupLeafState(tex,fn){
 const unit=gl.getParameter(gl.ACTIVE_TEXTURE),flip=gl.getParameter(gl.UNPACK_FLIP_Y_WEBGL),premul=gl.getParameter(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL);
 try{gl.activeTexture(gl.TEXTURE0+7);gl.bindTexture(gl.TEXTURE_2D,tex);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);return fn();}
 finally{gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,flip);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,premul);gl.activeTexture(unit);}
}
function wcStartupLeafParams(){gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);}
function wcStartupLeafFail(e,tex){
 if(tex)gl.deleteTexture(tex);wcStartupLeafBusy=false;wcTreeLeafAsked=false;wcTreeLeafRetryAt=Date.now()+1500*(2**Math.max(0,wcTreeLeafAttempts-1));console.warn('Original leaf texture retry:',e);
}
function wcStartupLeafUpload(im){
 if(wcStartupLeafBusy||wcTreeLeafReady)return;wcStartupLeafBusy=true;
 let tex=null,y=0;const W=im.naturalWidth||im.width,H=im.naturalHeight||im.height;
 function finish(){wcTreeLeafTexture=tex;wcTreeLeafReady=true;wcStartupLeafBusy=false;if(typeof window!=='undefined')window.wcLeafUploadStats={width:W,height:H,rows:y,complete:true};}
 function direct(){try{tex=gl.createTexture();if(!tex)throw Error('leaf texture allocation');wcStartupLeafState(tex,()=>{gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,im);wcStartupLeafParams();gl.generateMipmap(gl.TEXTURE_2D);});y=H;finish();}catch(e){wcStartupLeafFail(e,tex);}}
 function fallback(e){if(tex)gl.deleteTexture(tex);tex=null;y=0;console.warn('Leaf bitmap fallback:',e);wcStartupLeafSchedule(direct);}
 async function row(){
  if(gl.isContextLost?.()){wcStartupLeafFail(Error('context lost'),tex);return;}
  if(y>=H){try{wcStartupLeafState(tex,()=>gl.generateMipmap(gl.TEXTURE_2D));finish();}catch(e){fallback(e);}return;}
  let bitmap=null;
  try{const h=Math.min(128,H-y);bitmap=await createImageBitmap(im,0,y,W,h,{imageOrientation:'none',premultiplyAlpha:'none',colorSpaceConversion:'default'});
   wcStartupLeafState(tex,()=>gl.texSubImage2D(gl.TEXTURE_2D,0,0,y,gl.RGBA,gl.UNSIGNED_BYTE,bitmap));y+=h;if(typeof window!=='undefined')window.wcLeafUploadStats={width:W,height:H,rows:y,complete:false};wcStartupLeafSchedule(row);
  }catch(e){fallback(e);}finally{bitmap?.close?.();}
 }
 if(typeof createImageBitmap!=='function'){wcStartupLeafSchedule(direct);return;}
 wcStartupLeafSchedule(()=>{try{if(!(W>0&&H>0))throw Error('leaf texture dimensions');tex=gl.createTexture();if(!tex)throw Error('leaf texture allocation');wcStartupLeafState(tex,()=>{gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,W,H,0,gl.RGBA,gl.UNSIGNED_BYTE,null);wcStartupLeafParams();});wcStartupLeafSchedule(row);}catch(e){fallback(e);}});
}
function wcTreeLeafRequest(){
 if(typeof Image==='undefined'||wcTreeLeafReady||wcTreeLeafAsked||wcTreeLeafAttempts>=4||Date.now()<wcTreeLeafRetryAt)return;
 wcTreeLeafAsked=true;wcTreeLeafAttempts++;const im=new Image();
 im.onload=()=>wcStartupLeafUpload(im);
 im.onerror=()=>wcStartupLeafFail(Error('source image unavailable'),null);
 im.src='/assets/wc-foliage-v4.png';
}
function wcStartupPrewarm(){
 // Network/decode starts after the usable main menu, not during the initial
 // synchronous world build. No source pixels or shader quality are reduced.
 const mode=new URLSearchParams(location.search).get('world');
 if(mode==='newcity'||mode==='wurst'||mode==='miami')return;
 wcTreeLeafRequest();wcOriginalLoad();
 requestAnimationFrame(()=>setTimeout(()=>{if(!document.hidden&&regionIndex===0&&(scene==='menu'||roomAt===home))ccIVPrepareCoastTexture();},0));
}
