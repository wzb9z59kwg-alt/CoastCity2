// Original Mint CC0 near car mesh + source UV atlas; same 10-float Mesh stride.
// C.xy is the original source UV; C.b=-1 is a source marker, negative magnitude encodes wear.
const wcTexCarCounts={sedan:19326,suv:19136,black:9568,classic:19192,luxury:19923,sport:16811,hyper:10699,van:19518};
const wcTexCarTextures=new Map();let wcTexCarSampler=null;
function wcMoreCopySourceTexture(base,model){
 const ref=base?.wcSourceTexture;if(!ref)return model;
 model.wcSourceTexture=ref;
 if(model.wcGlass){model.wcGlass.wcSourceTexture=ref;model.wcGlass.wcVehicle=true;}
 return model;
}
function wcTexCarBind(m){
 const ref=m?.wcSourceTexture;if(!ref?.texture)return;
 // Same 2D sampler as the character texture, not an additional WebGL sampler unit.
 // Character draw always rebinds its own texture to unit 6; source vehicle draw binds here.
 if(wcTexCarSampler===null)wcTexCarSampler=gl.getUniformLocation(prog,'wcHumanTex');
 gl.uniform1i(wcTexCarSampler,6);
 if(typeof wcBindSourceTexture==='function')wcBindSourceTexture(gl,6,ref.texture,gl.TEXTURE0);else{gl.activeTexture(gl.TEXTURE0+6);gl.bindTexture(gl.TEXTURE_2D,ref.texture);gl.activeTexture(gl.TEXTURE0);}
 ref.frame=wcMoreTick;
}
function wcTexCarDamagePending(ref){
 // The queue entry is removed as soon as the worker starts. Keep its atlas
 // pinned through that one active job too, including a scheduled idle fallback.
 if(typeof wcMoreDamageActive!=='undefined'&&wcMoreDamageActive?.base?.wcSourceTexture===ref)return true;
 for(const v of wcMoreDamageWanted.values())if(v.base?.wcSourceTexture===ref)return true;
 return false;
}
function wcTexCarReferenced(ref){
 for(const cache of [wcMoreCache,wcMoreDamageCache])for(const v of cache.values())if(v.model?.wcSourceTexture===ref)return true;
 return wcTexCarDamagePending(ref);
}
function wcTexCarDeleteModel(model){
 if(bound===model||bound===model.wcGlass)bound=null;
 gl.deleteBuffer(model.b);if(model.wcGlass)gl.deleteBuffer(model.wcGlass.b);
}
function wcTexCarPrune(force=false){
 for(const [key,ref] of wcTexCarTextures){
  if(ref.loading||wcMoreTick-ref.frame<120)continue;
  if(!force&&wcMoreTick-ref.frame<300)continue;
  // At the start of a load/frame, free inactive source variants before denying a different car its atlas.
  // Active draw models and queued damage geometry retain their reference; worker results expire at <=90 frames.
  if(force&&wcTexCarTextures.size>=4&&!wcTexCarDamagePending(ref)){
   for(const [id,v] of wcMoreDamageCache)if(v.model?.wcSourceTexture===ref&&wcMoreTick-v.frame>120){wcTexCarDeleteModel(v.model);wcMoreDamageBytes-=v.bytes;wcMoreDamageCache.delete(id);}
   for(const [id,v] of wcMoreCache)if(v.model?.wcSourceTexture===ref&&wcMoreTick-v.frame>120){wcTexCarDeleteModel(v.model);wcMoreCache.delete(id);}
  }
  if(wcTexCarReferenced(ref))continue;
  if(ref.texture){gl.deleteTexture(ref.texture);ref.texture=null;}
  wcTexCarTextures.delete(key);
 }
}
function wcTexCarDriverKey(){
 return typeof car!=='undefined'&&car&&typeof wcMoreSourceKey==='function'?wcMoreSourceKey(car):null;
}
function wcTexCarMakeRoom(key){
 const driver=wcTexCarDriverKey();
 // Reserve an atlas for the controllable car. Resident atlas lookups return
 // before this call; distant traffic cannot occupy the driver's last slot.
 const prioritized=typeof wcMorePriorityKeys!=='undefined'&&wcMorePriorityKeys.has(key);
 if(key!==driver&&!prioritized)return wcTexCarTextures.size<(driver&&wcTexCarTextures.has(driver)?4:3);
 const cap=key===driver||driver&&wcTexCarTextures.has(driver)?4:3;if(wcTexCarTextures.size<cap)return true;
 // A driver/model switch may displace a traffic atlas. Never free a loading
 // resource or one still used by a pending deformation job.
 const victim=[...wcTexCarTextures].filter(([id,ref])=>id!==driver&&!ref.loading&&!wcTexCarDamagePending(ref)&&(key===driver||!wcMorePriorityKeys.has(id))).sort((a,b)=>a[1].frame-b[1].frame)[0];
 if(!victim)return false;
 const [id,ref]=victim;
 for(const [k,v] of wcMoreDamageCache)if(v.model?.wcSourceTexture===ref){wcTexCarDeleteModel(v.model);wcMoreDamageBytes-=v.bytes;wcMoreDamageCache.delete(k);}
 for(const [k,v] of wcMoreCache)if(v.model?.wcSourceTexture===ref){wcTexCarDeleteModel(v.model);wcMoreCache.delete(k);}
 if(ref.texture){gl.deleteTexture(ref.texture);ref.texture=null;}
 wcTexCarTextures.delete(id);return true;
}
function wcTexCarAtlas(key){
 let cached=wcTexCarTextures.get(key);
 if(cached?.texture){cached.frame=wcMoreTick;return Promise.resolve(cached);}
 if(cached?.loading)return cached.loading;
 wcTexCarPrune(true);
 // Four resident 1024² RGBA atlases = at most ~22 MiB including mipmaps.
 // Existing mid/tiny geometry stays active if this budget is occupied.
 if(!wcTexCarMakeRoom(key))return Promise.reject(Error('source texture cache budget'));
 const ref={key,texture:null,frame:wcMoreTick,loading:null};wcTexCarTextures.set(key,ref);
 ref.loading=new Promise((ok,fail)=>{
  const im=new Image();
  im.onerror=()=>fail(Error('source vehicle atlas unavailable'));
  im.onload=()=>{
   let tex=null;const unit=gl.getParameter(gl.ACTIVE_TEXTURE),flip=gl.getParameter(gl.UNPACK_FLIP_Y_WEBGL),premul=gl.getParameter(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL);
   try{
    if(im.width!==1024||im.height!==1024)throw Error('source vehicle atlas size');
    tex=gl.createTexture();if(!tex)throw Error('source vehicle atlas GPU allocation');
    gl.activeTexture(gl.TEXTURE0+6);gl.bindTexture(gl.TEXTURE_2D,tex);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,im);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.generateMipmap(gl.TEXTURE_2D);
    ref.texture=tex;ref.frame=wcMoreTick;ok(ref);
   }catch(e){if(tex)gl.deleteTexture(tex);fail(e);}
   finally{gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,flip);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,premul);gl.activeTexture(unit);}
  };
  im.src='/assets/wc-texcar-'+key+'-v1.webp?v='+wcTexCarAssetRev[key];
 }).catch(e=>{wcTexCarTextures.delete(key);throw e;}).finally(()=>{ref.loading=null;});
 return ref.loading;
}
async function wcTexCarFetch(key,level){
 const get=path=>fetch(path).then(r=>{if(!r.ok)throw Error('source car HTTP '+r.status);return r.arrayBuffer();});
 if(level==='near'&&wcTexCarCounts[key]){
  try{
   const ref=await wcTexCarAtlas(key),data=await get('/assets/wc-texcar-'+key+'-near-v1.bin?v='+wcTexCarAssetRev[key]);
   if(!ref.texture)throw Error('source atlas expired');return {data,ref};
  }catch(e){if(e.message==='source texture cache budget')throw e;console.debug('Source vehicle texture fallback:',e.message);}
 }
 return get('/assets/wc-morecar-'+key+'-'+level+'-v1.bin');
}
function wcTexCarDecode(pack,key){
 const d=new DataView(pack.data),count=wcTexCarCounts[key],ext=count*3*15,cab=d.byteLength-ext;
 if(cab<=0||cab%42||cab>300000||!pack.ref?.texture)throw Error('source UV vehicle asset size/atlas mismatch');
 const b=new Mesh();
 for(let i=0;i<ext;i+=15){
  const x=d.getInt16(i,true)*.001,y=d.getInt16(i+2,true)*.001,z=d.getInt16(i+4,true)*.001;
  if(Math.abs(x)>1.15||y<-.01||y>1.86||Math.abs(z)>2.18)throw Error('source UV vehicle bounds');
  b.v.push(x,y,z,d.getInt8(i+6)/127,d.getInt8(i+7)/127,d.getInt8(i+8)/127,d.getUint16(i+9,true)/65535,d.getUint16(i+11,true)/65535,-1,d.getUint16(i+13,true)*.01);
 }
 // Actual compact Mint CC0 seat/dashboard source meshes, fitted inside each car roof.
 // No generated cabin boxes; source texture RGB is sampled into small-scale interior mesh.
 for(let i=ext;i<d.byteLength;i+=14){
  const x=d.getInt16(i,true)*.001,y=d.getInt16(i+2,true)*.001,z=d.getInt16(i+4,true)*.001;
  if(Math.abs(x)>.83||y<.12||y>1.76||Math.abs(z)>1.08)throw Error('source cabin bounds');
  b.v.push(x,y,z,d.getInt8(i+6)/127,d.getInt8(i+7)/127,d.getInt8(i+8)/127,d.getUint8(i+9)/255,d.getUint8(i+10)/255,d.getUint8(i+11)/255,0);
 }
 const model=wcMoreUploadFitted(b,key,count*3);
 model.wcMoreKey=key;model.wcMoreLevel='near';model.wcMoreExteriorVertices=count*3;
 return wcMoreCopySourceTexture({wcSourceTexture:pack.ref},model);
}
