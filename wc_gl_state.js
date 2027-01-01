// Cache the small set of WebGL states read repeatedly by source vegetation,
// transparent car panels and particles. getParameter/isEnabled synchronize
// command buffers on some WebGL implementations. All mutations to these
// states still go through their original native setters; no draw is changed.
function wcInstallGLStateCache(context){
 const g=context;if(!g||typeof g.getParameter!=='function'||typeof g.isEnabled!=='function')return false;
 const native={},installed=[],values=new Map(),enabled=new Map(),linked=new WeakSet();
 const keys=['CURRENT_PROGRAM','ACTIVE_TEXTURE','DEPTH_WRITEMASK','BLEND_SRC_RGB','BLEND_DST_RGB','BLEND_SRC_ALPHA','BLEND_DST_ALPHA','CULL_FACE_MODE','UNPACK_FLIP_Y_WEBGL','UNPACK_PREMULTIPLY_ALPHA_WEBGL'];
 const enums=keys.map(k=>g[k]).filter(Number.isInteger),flags=[g.BLEND,g.CULL_FACE].filter(Number.isInteger);
 const methods=['getParameter','isEnabled','useProgram','activeTexture','depthMask','blendFunc','blendFuncSeparate','cullFace','pixelStorei','enable','disable','linkProgram','deleteProgram','getProgramParameter'];
 let live=true;
 try{
  for(const name of methods){if(typeof g[name]!=='function')return false;native[name]=g[name];}
  const query=p=>native.getParameter.call(g,p),isOn=p=>native.isEnabled.call(g,p);
  for(const p of enums)values.set(p,query(p));for(const p of flags)enabled.set(p,isOn(p));
  const limit=query(g.MAX_COMBINED_TEXTURE_IMAGE_UNITS),blendKeys=[g.BLEND_SRC_RGB,g.BLEND_DST_RGB,g.BLEND_SRC_ALPHA,g.BLEND_DST_ALPHA];
  // The actual engine uses these source-over/additive factors exclusively.
  // An unsupported combination invalidates the cache rather than guessing.
  const factors=new Set([g.ZERO,g.ONE,g.SRC_ALPHA,g.ONE_MINUS_SRC_ALPHA]);
  function blendSet(a,b,c,d){if([a,b,c,d].every(v=>factors.has(v))){values.set(blendKeys[0],a);values.set(blendKeys[1],b);values.set(blendKeys[2],c);values.set(blendKeys[3],d);}else for(const k of blendKeys)values.delete(k);}
  const install=(name,fn)=>{const desc=Object.getOwnPropertyDescriptor(g,name);g[name]=fn;if(g[name]!==fn)throw Error('GL state method unavailable');installed.push([name,desc]);};
  const wrap=(name,update)=>install(name,function(...args){const result=native[name].apply(this,args);if(live&&this===g)update(...args);return result;});
  install('getParameter',function(p){if(!live||this!==g||!enums.includes(p))return native.getParameter.apply(this,arguments);if(!values.has(p))values.set(p,query(p));return values.get(p);});
  install('isEnabled',function(p){if(!live||this!==g||!flags.includes(p))return native.isEnabled.apply(this,arguments);if(!enabled.has(p))enabled.set(p,isOn(p));return enabled.get(p);});
  install('getProgramParameter',function(p,q){const result=native.getProgramParameter.apply(this,arguments);if(live&&this===g&&p&&q===g.LINK_STATUS){if(result===true)linked.add(p);else linked.delete(p);}return result;});
  wrap('linkProgram',p=>{if(p)linked.delete(p);});
  wrap('deleteProgram',p=>{if(p)linked.delete(p);});
  wrap('useProgram',p=>{if(p===null||p&&linked.has(p))values.set(g.CURRENT_PROGRAM,p);else values.delete(g.CURRENT_PROGRAM);});
  wrap('activeTexture',p=>{if(Number.isInteger(p)&&p>=g.TEXTURE0&&p<g.TEXTURE0+limit)values.set(g.ACTIVE_TEXTURE,p);else values.delete(g.ACTIVE_TEXTURE);});
  wrap('depthMask',v=>values.set(g.DEPTH_WRITEMASK,!!v));
  wrap('blendFunc',(a,b)=>blendSet(a,b,a,b));
  wrap('blendFuncSeparate',blendSet);
  wrap('cullFace',v=>{if([g.BACK,g.FRONT,g.FRONT_AND_BACK].includes(v))values.set(g.CULL_FACE_MODE,v);else values.delete(g.CULL_FACE_MODE);});
  wrap('pixelStorei',(p,v)=>{if(p===g.UNPACK_FLIP_Y_WEBGL||p===g.UNPACK_PREMULTIPLY_ALPHA_WEBGL){if(v===0||v===1||v===true||v===false)values.set(p,!!v);else values.delete(p);}});
  wrap('enable',p=>{if(flags.includes(p))enabled.set(p,true);});
  wrap('disable',p=>{if(flags.includes(p))enabled.set(p,false);});
  // A restored context has reset WebGL state. Disable the cache permanently
  // on loss so the existing recovery path always queries the real context.
  g.canvas?.addEventListener?.('webglcontextlost',()=>{live=false;values.clear();enabled.clear();},{once:true});
  return true;
 }catch(_){for(const [name,desc] of installed.reverse())try{if(desc)Object.defineProperty(g,name,desc);else delete g[name];}catch(__){}return false;}
}
