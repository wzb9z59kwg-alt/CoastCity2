/* Human V3: lazy-loading, textured GPU-skinned presentation only.
   Game movement, collision, car ownership, weapon rules and networking stay authoritative. */
const WCHumanV3=(()=>{
 const BASE='/assets/human-v3/',MAX_MODELS=14,MAX_REQUESTS=2;
 const clipNames=['idle','walk','run','dance','dance_alt','dance_macarena','aim','shoot','recoil','drawGear','carDoor','carPull','carStep','carSeat','carClose','carEntry','carExit','carDriver','seat','jump','land','lie','swim','climb','sneak','phone','wave','chat','look','sip','pet','punch','kick','push','wipe','action','entry'];
 const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
 // Art-only prop and arm rotation, in the same coordinates as the existing renderer.
 function carryAngles(human){return [human?.58:.54,human?.62:-.72];}
 function carryRotate(v,a){const [x,y,z]=v,[p,r]=a,c=Math.cos(p),s=Math.sin(p),u=Math.cos(r),w=Math.sin(r),Y=c*y-s*z,Z=s*y+c*z;return [u*x+w*Z,Y,-w*x+u*Z];}
 function choose(s){
  if(s.dead||s.mode==='lie')return ['lie',clamp(s.fall||1,0,1),false];
  if(s.carPose&&clipNames.includes(s.carPose))return [s.carPose,clamp(s.action||0,0,1),false];
  if(s.seated)return [s.driving?'carDriver':'seat',s.driving?s.time:1,s.driving];
  if(s.exit!=null)return ['carExit',clamp(s.exit,0,1),false];
  if(s.swim)return ['swim',s.time,true];
  if(s.jump!=null)return ['jump',clamp(s.jump,0,1),false];
  if(s.land!=null)return ['land',clamp(s.land,0,1),false];
  if(s.dance!=null)return [(['dance','dance_alt','dance_macarena'][s.danceStyle]||'dance'),s.dance,true];
  if(s.melee)return [s.melee==='kick'?'kick':'punch',s.meleePhase,false];
  if(s.other)return [clipNames.includes(s.other)?s.other:'action',s.otherPhase||s.time,!!s.otherLoop];
  if(s.drawing!=null)return ['drawGear',s.drawing,false];
  if(s.recoil!=null)return ['shoot',s.recoil,false];
  if(s.aim)return ['aim',s.carry?1:clamp(s.aimPhase??1,0,1),false];
  if(s.carry)return [s.speed>.22?(s.speed>5.3?'carryRun':'carryWalk'):'carryIdle',s.speed>.22?(s.gait??s.time):s.time,true];
  if(s.speed>.22)return [s.sneak?'sneak':s.speed>5.3?'run':'walk',s.gait??s.time,true];
  return ['idle',s.time,true];
 }
 function decode(buffer){
  const dv=new DataView(buffer);
  if(buffer.byteLength<12||dv.getUint32(0,true)!==0x33564857)throw Error('Human V3 header');
  const len=dv.getUint32(4,true),base=8+len;
  if(len>65536||base>buffer.byteLength||base%4)throw Error('Human V3 bounds');
  const meta=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,8,len)));
  if(meta.version!==3)throw Error('Human V3 version');
  return {meta,buffer,base};
 }
 const cache=new Map(),textures=new Map(),queue=[],identity=new WeakMap(),actorStates=new WeakMap();
 let motion=null,motionPromise=null,inflight=0,serial=0,gpu=null,failed=false;
 const get=path=>fetch(BASE+path,{cache:'force-cache'}).then(r=>{if(!r.ok)throw Error('Human V3 HTTP '+r.status);return r.arrayBuffer()});
 function init(gl,prog,A,U){
  if(gpu)return gpu;const loc=k=>gl.getUniformLocation(prog,k),attr=k=>gl.getAttribLocation(prog,k);
  gpu={gl,prog,A,U,uv:attr('wcHumanUV'),joint:attr('wcHumanJoint'),weight:attr('wcHumanWeight'),on:loc('wcHumanOn'),bones:loc('wcHumanBone[0]'),texOn:loc('wcHumanTexOn'),alpha:loc('wcHumanAlpha'),tex:loc('wcHumanTex')};
  if(gpu.uv<0||gpu.joint<0||gpu.weight<0||!gpu.on||!gpu.bones||!gpu.tex)throw Error('Human V3 unavailable in renderer');
  return gpu;
 }
 function preload(){
  if(!motionPromise)motionPromise=get('motion.whv').then(decode).then(o=>{
   if(o.meta.joints!==18||o.meta.clips.length!==37)throw Error('Human V3 rig mismatch');
   motion=new Map(o.meta.clips.map(c=>[c.name,{...c,mat:new Float32Array(o.buffer,o.base+c.offset,c.frames*18*16),hands:new Float32Array(o.buffer,o.base+c.hand,c.frames*3)}]));
   if(!clipNames.every(k=>motion.has(k)))throw Error('Human V3 missing animation');
  }).catch(e=>{failed=true;console.warn('Human V3 motion:',e);});
 }
 function image(path){
  if(!path)return null;let t=textures.get(path);if(t)return t;
  t={ready:false,texture:null};textures.set(path,t);
  const el=new Image();el.onload=()=>{try{const {gl}=gpu;t.texture=gl.createTexture();gl.activeTexture(gl.TEXTURE0+6);gl.bindTexture(gl.TEXTURE_2D,t.texture);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,el);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);gl.activeTexture(gl.TEXTURE0);t.ready=true;}catch(e){t.error=e;}};el.onerror=()=>{t.error=Error('texture not loaded');};el.src=BASE+path;
  return t;
 }
 function upload(o){
  const {gl}=gpu;
  if(!Array.isArray(o.meta.parts)||o.meta.parts.length>60||!o.meta.parts.length)throw Error('Human V3 parts');
  const parts=[];
  try{for(const p of o.meta.parts){
   if(!Number.isInteger(p.vertices)||p.vertices<1||p.vertices>=65536||!Number.isInteger(p.indices)||p.indices%3||p.indices<3||p.offset<0||p.indexOffset<0||o.base+p.offset+p.vertices*32>o.buffer.byteLength||o.base+p.indexOffset+p.indices*2>o.buffer.byteLength)throw Error('Human V3 mesh bounds');
   const vertices=new Uint8Array(o.buffer,o.base+p.offset,p.vertices*32),indices=new Uint16Array(o.buffer,o.base+p.indexOffset,p.indices);
   if(indices.some(v=>v>=p.vertices))throw Error('Human V3 index');
   const b=gl.createBuffer(),i=gl.createBuffer();if(!b||!i)throw Error('Human V3 GPU');
   gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,vertices,gl.STATIC_DRAW);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,i);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,indices,gl.STATIC_DRAW);
   parts.push({...p,b,i,tex:image(p.texture)});
  }}catch(e){for(const p of parts){gl.deleteBuffer(p.b);gl.deleteBuffer(p.i);}throw e;}
  return {wcHumanV3:true,name:o.meta.id,scale:o.meta.scale,clips:Object.fromEntries(clipNames.map(k=>[k,true])),gpu:{parts},hand:[.25,.95,.15],last:performance.now()};
 }
 function evict(){
  const {gl}=gpu;
  const ready=[...cache.entries()].filter(([k,v])=>v.model&&k!=='milo'&&k!=='lina').sort((a,b)=>a[1].model.last-b[1].model.last);
  while(ready.length>MAX_MODELS){const [k,v]=ready.shift();if(performance.now()-v.model.last<1800)break;for(const p of v.model.gpu.parts){gl.deleteBuffer(p.b);gl.deleteBuffer(p.i);}cache.delete(k);}
 }
 function pump(){
  while(inflight<MAX_REQUESTS&&queue.length){const id=queue.shift(),e=cache.get(id);if(!e||e.model)continue;inflight++;get(id+'.whv').then(decode).then(o=>{e.model=upload(o);evict();}).catch(error=>{e.error=error;e.retry=performance.now()+30000;console.warn('Human V3 actor:',id,error);}).finally(()=>{inflight--;pump();});}
 }
 function model(id,gl,prog,A,U){
  if(failed)return null;try{init(gl,prog,A,U);preload();}catch(e){failed=true;console.warn(e);return null;}
  let entry=cache.get(id);
  if(!entry||entry.error&&performance.now()>entry.retry){entry={};cache.set(id,entry);if(queue.length<MAX_MODELS*2){queue.push(id);pump();}else cache.delete(id);}
  if(entry.model&&!entry.model.disabled&&motion&&entry.model.gpu.parts.every(p=>!p.tex||p.tex.ready||p.tex.error)){entry.model.last=performance.now();return entry.model;}return null;
 }
 function npcId(p){
  if(Number.isInteger(p.wcPoliceIndex)&&p.wcPoliceIndex>=0&&p.wcPoliceIndex<50)return 'police-'+String(p.wcPoliceIndex).padStart(3,'0');
  if(!identity.has(p)){
   // Stable for the lifetime of a pedestrian; use the synchronized identity seed where available.
   const seed=p.identity?.seed??p.seed??p.id??++serial;
   let h=2166136261;for(const c of String(seed)){h=Math.imul(h^c.charCodeAt(0),16777619)>>>0;}
   identity.set(p,'npc-'+String(h%102).padStart(3,'0'));
  }return identity.get(p);
 }
 function sample(name,val,loop,mat,hand,carryId=1){
  const carry=name.startsWith('carry'),baseName=carry?name.slice(5).toLowerCase():name;
  const c=motion.get(baseName)||motion.get('idle');
  const u=loop?((val/c.duration)%1+1)%1:clamp(val,0,1),f=u*(c.frames-1),i=Math.floor(f),j=Math.min(c.frames-1,i+1),t=f-i;
  for(let k=0;k<288;k++)mat[k]=c.mat[i*288+k]*(1-t)+c.mat[j*288+k]*t;
  for(let k=0;k<3;k++)hand[k]=c.hands[i*3+k]*(1-t)+c.hands[j*3+k]*t;
  if(carry){
   const clip=motion.get('aim'),off=(clip.frames-1)*288,h=(clip.frames-1)*3;
   const bob=mat[13]-clip.mat[off+13],a=carryAngles(true);
   const shift=[0,1.34,.04],post=[0,1.34+bob,.04];
   for(const joint of [6,7,8,12,13,14]){
    const j0=joint*16;
    for(let k=0;k<4;k++){
     const v=[clip.mat[off+j0+k*4],clip.mat[off+j0+k*4+1],clip.mat[off+j0+k*4+2]];
     const q=carryRotate(k===3?v.map((x,i)=>x-shift[i]):v,a);
     for(let i=0;i<3;i++)mat[j0+k*4+i]=q[i]+(k===3?post[i]:0);
    }
   }
   const q=carryRotate([clip.hands[h]-shift[0],clip.hands[h+1]-shift[1],clip.hands[h+2]-shift[2]],a);
   for(let i=0;i<3;i++)hand[i]=q[i]+post[i];
   // Align the second palm to the game prop in the carry pose; keep shoulders in place.
   const rest=[.48824748,1.0815438,.20683002],i8=8*16;
   const support=[0,1,2].map(k=>mat[i8+k]*rest[0]+mat[i8+4+k]*rest[1]+mat[i8+8+k]*rest[2]+mat[i8+12+k]);
   const forward=carryRotate([0,0,1],a),spacing=[0,.09,.16,.21][carryId]||.09;
   const delta=hand.map((v,k)=>v+forward[k]*spacing+(k===1?.035:0)-support[k]);
   for(const [j,w] of [[6,.10],[7,.50],[8,1]])for(let k=0;k<3;k++)mat[j*16+12+k]+=delta[k]*w;
  }
  // No double translation for stages where the existing vehicle path moves the actor.
  if(name.startsWith('car')&&name!=='carDriver'){
   const root=mat[12],z=mat[14];if(name==='carEntry'||name==='carExit'||name==='carStep'){
    for(let k=0;k<18;k++){mat[k*16+12]-=root;mat[k*16+14]-=z;}hand[0]-=root;hand[2]-=z;
   }
  }
 }
 function render(m,p,s,where){
  const g=gpu,{gl,A,U}=g,now=performance.now(),[name,value,loop]=choose(s);
  let st=actorStates.get(p);if(!st){st={name,at:now,mat:new Float32Array(288),prev:new Float32Array(288),hand:new Float32Array(3),previousHand:new Float32Array(3)};sample(name,value,loop,st.mat,st.hand,s.carry);actorStates.set(p,st);}
  if(st.name!==name){st.name=name;st.at=now;st.prev.set(st.mat);st.previousHand.set(st.hand);}
  sample(name,value,loop,st.mat,st.hand,s.carry);
  const w=clamp((now-st.at)/160,0,1);if(w<1&&st.prev[15]!==0){const t=w*w*(3-2*w);for(let i=0;i<288;i++)st.mat[i]=st.prev[i]*(1-t)+st.mat[i]*t;for(let i=0;i<3;i++)st.hand[i]=st.previousHand[i]*(1-t)+st.hand[i]*t;}
  m.hand=Array.from(st.hand).map(v=>v*m.scale);
  // Blend the displayed prop on the same timeline as the pose.
  const target=name.startsWith('carry')?1:0;
  if(st.carryTarget!==target){st.carryFrom=st.carryMix??target;st.carryTarget=target;st.carryAt=now;}
  const ct=clamp((now-st.carryAt)/160,0,1);st.carryMix=st.carryFrom+(target-st.carryFrom)*ct*ct*(3-2*ct);
  m.carryMix=st.carryMix;
  const [x,y,z,a,size,tilt,roll]=where;
  gl.uniform4f(U.pose,x,y,z,a);gl.uniform3fv(U.scale,size.map(v=>v*m.scale));gl.uniform3f(U.tint,1,1,1);gl.uniform2f(U.bend,tilt||0,roll||0);gl.uniform4f(U.character,0,0,0,0);gl.uniform4f(U.joints,0,0,0,0);gl.uniform4f(U.face,0,0,0,0);
  gl.uniform1f(g.on,1);gl.uniformMatrix4fv(g.bones,false,st.mat);gl.uniform1i(g.tex,6);
  const attr=[g.uv,g.joint,g.weight];for(const k of attr)gl.enableVertexAttribArray(k);
  gl.disableVertexAttribArray(A.c);gl.disableVertexAttribArray(A.m);gl.vertexAttrib1f(A.m,0);
  try{for(const v of m.gpu.parts){
   gl.bindBuffer(gl.ARRAY_BUFFER,v.b);
   gl.vertexAttribPointer(A.p,3,gl.FLOAT,false,32,0);gl.vertexAttribPointer(A.n,3,gl.SHORT,true,32,12);
   gl.vertexAttribPointer(g.uv,2,gl.UNSIGNED_SHORT,true,32,18);gl.vertexAttribPointer(g.joint,4,gl.UNSIGNED_BYTE,false,32,22);gl.vertexAttribPointer(g.weight,4,gl.UNSIGNED_BYTE,true,32,26);
   gl.vertexAttrib3fv(A.c,v.color);gl.uniform1f(g.texOn,v.tex?.ready?1:0);gl.uniform1f(g.alpha,v.alpha?1:0);
   if(v.tex?.ready){gl.activeTexture(gl.TEXTURE0+6);gl.bindTexture(gl.TEXTURE_2D,v.tex.texture);gl.activeTexture(gl.TEXTURE0);}
   gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,v.i);gl.drawElements(gl.TRIANGLES,v.indices,gl.UNSIGNED_SHORT,0);
  }}finally{gl.uniform1f(g.on,0);gl.uniform1f(g.texOn,0);gl.uniform1f(g.alpha,0);for(const k of attr)gl.disableVertexAttribArray(k);gl.enableVertexAttribArray(A.c);gl.enableVertexAttribArray(A.m);}
 }
 return {choose,decode,model,npcId,render,carryAngles,carryRotate};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=WCHumanV3;
