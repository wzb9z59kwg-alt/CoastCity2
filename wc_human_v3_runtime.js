/* Human V3: lazy-loading, textured GPU-skinned presentation only.
   Game movement, collision, car ownership, weapon rules and networking stay authoritative. */
const WCHumanV3=(()=>{
 const BASE='/assets/human-v3/',MAX_MODELS=14,MAX_REQUESTS=2;
 const clipNames=['idle','walk','run','dance','dance_alt','dance_macarena','aim','shoot','recoil','drawGear','carDoor','carPull','carStep','carSeat','carClose','carEntry','carExit','carDriver','seat','jump','land','lie','swim','climb','sneak','phone','wave','chat','look','sip','pet','punch','kick','push','wipe','action','entry'];
 // Original Mint CC0 actor models keep existing NPC identity and shared motion.
 const sourceReferenceIds={f:["ref-f00", "ref-f01", "ref-f02", "ref-f03", "ref-f04", "ref-f05", "ref-f06", "ref-f07", "ref-f08", "ref-f09", "ref-f10", "ref-f11", "ref-f12", "ref-f13", "ref-f14", "ref-f15", "ref-f16"],m:["ref-m00", "ref-m01", "ref-m02", "ref-m03", "ref-m04", "ref-m05", "ref-m06", "ref-m07", "ref-m08", "ref-m09", "ref-m10", "ref-m11", "ref-m12", "ref-m13", "ref-m14", "ref-m15", "ref-m16", "ref-m17", "ref-m18"]};
 function referenceModelId(id) {
  const referencePolice=/^police-\d{3}$/.test(id);
  if(referencePolice){const n=Number(id.slice(-3));return n<25?'ref-p00':n%2===0?'ref-p01':'ref-p02';}
  if(!/^npc-\d{3}$/.test(id))return id;
  const n=Number(id.slice(-3)),i=n<51?n:n-51,list=sourceReferenceIds[n<51?'f':'m'];
  // New native-rig source alternates for stable designated identities; other identities preserve their clothing/face.
  if(n<51&&i%4<3)return ['ref-f17','ref-f18','ref-f19'][i%4];
  if(n>=51&&i%5<4)return ['ref-m19','ref-m21','ref-m22','ref-m23'][i%5];
  return list[i%list.length];
 }
 const sourceReferenceActive=typeof location!=='undefined';
 const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
 // Art-only prop and arm rotation, in the same coordinates as the existing renderer.
 function carryAngles(human){return [human?.36:.54,human?.91:-.72];}
 function carryRotate(v,a){const [x,y,z]=v,[p,r]=a,c=Math.cos(p),s=Math.sin(p),u=Math.cos(r),w=Math.sin(r),Y=c*y-s*z,Z=s*y+c*z;return [u*x+w*Z,Y,-w*x+u*Z];}
 function choose(s){
  if(s.dead||s.mode==='lie')return ['lie',clamp(s.fall||1,0,1),false];
  if(s.carPose&&clipNames.includes(s.carPose))return [s.carPose,clamp(s.action||0,0,1),false];
  if(s.seated)return [s.driving?'carDriver':'seat',s.driving?s.time:1,s.driving];
  if(s.exit!=null)return ['carExit',clamp(s.exit,0,1),false];
  if(s.swim)return ['swim',s.time,true];
  if(s.jump!=null)return ['jump',clamp(s.jump,0,1),false];
  if(s.land!=null)return ['land',clamp(s.land,0,1),false];
  if(s.dance!=null&&!(s.speed>.22))return [(['dance','dance_alt','dance_macarena'][s.danceStyle]||'dance'),s.dance,true];
  if(s.melee)return [s.melee==='kick'?'kick':'punch',s.meleePhase,false];
  if(s.other)return [clipNames.includes(s.other)?s.other:'action',(s.other==='wave'||s.other==='chat'&&typeof s.chatSpeaking==='boolean')?(s.otherPhase??s.time):(s.otherPhase||s.time),!!s.otherLoop];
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
 const lodPacks=new Map(),lodCache=new Map();
 const cache=new Map(),textures=new Map(),queue=[],identity=new WeakMap(),actorStates=new WeakMap();
 let motion=null,motionPromise=null,inflight=0,serial=0,gpu=null,failed=false;
 // Full packs retain their original two in-flight slots until GPU upload.
 // A frame materializes either one full body or two previously unseen LODs.
 let coldActive=false,lodBudget=Infinity,coldSerial=0;const coldFull=[];
 function beginFrame(blocked=false){
  coldActive=true;coldSerial++;lodBudget=blocked?0:2;if(blocked)return;
  if(coldFull.length){coldFull.sort((a,b)=>(b.entry.priority||0)-(a.entry.priority||0)||(b.entry.wanted||0)-(a.entry.wanted||0));const next=coldFull.shift();lodBudget=0;
   try{next.entry.model=upload(next.o);evict();next.resolve();}catch(e){next.reject(e);}}
 }
 function coldRemaining(){return coldActive?lodBudget:Infinity;}
 const get=path=>fetch(BASE+path+(path==='ref-lod.whv'?'?rev=20270101-native-rig2':path==='motion.whv'?'?rev=20270101-rocketbox-hero1':''),{cache:'force-cache'}).then(r=>{if(!r.ok)throw Error('Human V3 HTTP '+r.status);return r.arrayBuffer()});
 function init(gl,prog,A,U){
  if(gpu)return gpu;const loc=k=>gl.getUniformLocation(prog,k),attr=k=>gl.getAttribLocation(prog,k);
  gpu={gl,prog,A,U,uv:attr('wcHumanUV'),joint:attr('wcHumanJoint'),weight:attr('wcHumanWeight'),on:loc('wcHumanOn'),bones:loc('wcHumanBone[0]'),texOn:loc('wcHumanTexOn'),alpha:loc('wcHumanAlpha'),skin:loc('wcHumanSkin'),grip:loc('wcHumanGrip'),expression:loc('wcHumanExpression'),tex:loc('wcHumanTex'),detail:loc('wcHumanFaceDetail')};
  if(gpu.uv<0||gpu.joint<0||gpu.weight<0||!gpu.on||!gpu.bones||!gpu.tex)throw Error('Human V3 unavailable in renderer');
  return gpu;
 }
 function preload(){
  if(!motionPromise)motionPromise=get('motion.whv').then(decode).then(o=>{
   if(o.meta.joints!==18||![37,39,43,45,46,47,48,50,51,52,53,60].includes(o.meta.clips.length))throw Error('Human V3 rig mismatch');
   motion=new Map(o.meta.clips.map(c=>[c.name,{...c,name:c.mocap?.canonical||c.name,assetName:c.name,mat:new Float32Array(o.buffer,o.base+c.offset,c.frames*18*16),hands:new Float32Array(o.buffer,o.base+c.hand,c.frames*3)}]));
   if(!clipNames.every(k=>motion.has(k)))throw Error('Human V3 missing animation');
  }).catch(e=>{failed=true;console.warn('Human V3 motion:',e);});
 }
 function image(path){
  if(!path)return null;let t=textures.get(path);if(t)return t;
  t={ready:false,texture:null};textures.set(path,t);
  const el=new Image();el.onload=()=>{try{const {gl}=gpu;t.texture=gl.createTexture();gl.activeTexture(gl.TEXTURE0+6);gl.bindTexture(gl.TEXTURE_2D,t.texture);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,el);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);gl.activeTexture(gl.TEXTURE0);t.ready=true;t.width=el.width;t.height=el.height;}catch(e){t.error=e;}};el.onerror=()=>{t.error=Error('texture not loaded');};el.src=BASE+path;
  return t;
 }
 // The original female eye atlas has its irises displaced from the forward-facing
 // sphere surface. Recenter the UVs on both eyes; preserve the mesh and iris color.
 const FEMALE_EYE_CENTERS={"lina":[[0.68918,0.12984],[0.30825,0.53159]],"npc-000":[[0.68918,0.12984],[0.30825,0.53159]],"npc-001":[[0.70441,0.09874],[0.29284,0.50163]],"npc-002":[[0.63694,0.24664],[0.36156,0.64727]],"npc-003":[[0.68439,0.12221],[0.31294,0.52411]],"npc-004":[[0.70307,0.1035],[0.2942,0.50616]],"npc-005":[[0.67654,0.23889],[0.32192,0.63988]],"npc-006":[[0.68442,0.24298],[0.31409,0.64403]],"npc-007":[[0.69154,0.12449],[0.30586,0.52625]],"npc-008":[[0.68221,0.25834],[0.31643,0.65936]],"npc-009":[[0.71755,0.11177],[0.2799,0.51433]],"npc-010":[[0.70373,0.10308],[0.29355,0.50575]],"npc-011":[[0.66191,0.08716],[0.33473,0.49044]],"npc-012":[[0.68336,0.12681],[0.31402,0.52852]],"npc-013":[[0.70254,0.10673],[0.29476,0.50924]],"npc-014":[[0.67646,0.23951],[0.31808,0.64109]],"npc-015":[[0.71023,0.11253],[0.28719,0.51493]],"npc-016":[[0.70815,0.12586],[0.28933,0.52775]],"npc-017":[[0.69012,0.25934],[0.30854,0.66042]],"npc-018":[[0.69073,0.12778],[0.30669,0.52957]],"npc-019":[[0.70369,0.10301],[0.29358,0.50568]],"npc-020":[[0.67067,0.08014],[0.32596,0.48384]],"npc-021":[[0.71696,0.11532],[0.28051,0.5177]],"npc-022":[[0.70243,0.1083],[0.29487,0.51069]],"npc-023":[[0.66194,0.12988],[0.33534,0.53158]],"npc-024":[[0.66715,0.18116],[0.33076,0.58224]],"npc-025":[[0.71751,0.11337],[0.27994,0.51571]],"npc-026":[[0.67975,0.21079],[0.31846,0.61186]],"npc-027":[[0.71467,0.11867],[0.2828,0.52092]],"npc-028":[[0.72639,0.09996],[0.27108,0.50303]],"npc-029":[[0.62435,0.23464],[0.37401,0.6352]],"npc-030":[[0.68241,0.13192],[0.31502,0.53356]],"npc-031":[[0.74213,0.10033],[0.2555,0.50363]],"npc-032":[[0.68347,0.24784],[0.31509,0.64888]],"npc-033":[[0.67163,0.15747],[0.32601,0.55888]],"npc-034":[[0.70477,0.17045],[0.2931,0.57188]],"npc-035":[[0.681,0.26638],[0.31772,0.66738]],"npc-036":[[0.7251,0.11262],[0.27241,0.51523]],"npc-037":[[0.70376,0.10295],[0.29351,0.50563]],"npc-038":[[0.7198,0.09524],[0.27758,0.49848]],"npc-039":[[0.69107,0.1265],[0.30634,0.52829]],"npc-040":[[0.70285,0.10824],[0.29445,0.51065]],"npc-041":[[0.65697,0.11254],[0.34004,0.51464]],"npc-042":[[0.67656,0.24146],[0.32193,0.64244]],"npc-043":[[0.67908,0.15675],[0.31851,0.55822]],"npc-044":[[0.68309,0.2509],[0.31548,0.65193]],"npc-045":[[0.68171,0.13362],[0.31573,0.53523]],"npc-046":[[0.73621,0.09452],[0.26134,0.49797]],"npc-047":[[0.616,0.2304],[0.3823,0.63091]],"npc-048":[[0.7089,0.11623],[0.28853,0.51849]],"npc-049":[[0.7278,0.09861],[0.26968,0.5018]],"npc-050":[[0.68441,0.23994],[0.31407,0.641]],"police-000":[[0.68918,0.12984],[0.30825,0.53159]],"police-001":[[0.68439,0.12221],[0.31294,0.52411]],"police-002":[[0.68442,0.24298],[0.31409,0.64403]],"police-003":[[0.69154,0.12449],[0.30586,0.52625]],"police-004":[[0.71755,0.11177],[0.2799,0.51433]],"police-005":[[0.70373,0.10308],[0.29355,0.50575]],"police-006":[[0.68336,0.12681],[0.31402,0.52852]],"police-007":[[0.70254,0.10673],[0.29476,0.50924]],"police-008":[[0.70815,0.12586],[0.28933,0.52775]],"police-009":[[0.70369,0.10301],[0.29358,0.50568]],"police-010":[[0.70243,0.1083],[0.29487,0.51069]],"police-011":[[0.66194,0.12988],[0.33534,0.53158]],"police-012":[[0.71751,0.11337],[0.27994,0.51571]],"police-013":[[0.67975,0.21079],[0.31846,0.61186]],"police-014":[[0.72639,0.09996],[0.27108,0.50303]],"police-015":[[0.62435,0.23464],[0.37401,0.6352]],"police-016":[[0.68347,0.24784],[0.31509,0.64888]],"police-017":[[0.681,0.26638],[0.31772,0.66738]],"police-018":[[0.7198,0.09524],[0.27758,0.49848]],"police-019":[[0.69107,0.1265],[0.30634,0.52829]],"police-020":[[0.65697,0.11254],[0.34004,0.51464]],"police-021":[[0.67656,0.24146],[0.32193,0.64244]],"police-022":[[0.68309,0.2509],[0.31548,0.65193]],"police-023":[[0.68171,0.13362],[0.31573,0.53523]],"police-024":[[0.7089,0.11623],[0.28853,0.51849]]};
 function femaleEyes(src,id){
  const copy=new Uint8Array(src),dv=new DataView(copy.buffer);
  for(const side of [-1,1]){
   let front=-Infinity,back=Infinity,best=-1;
   for(let i=0;i<copy.length;i+=32){if(dv.getFloat32(i,true)*side<=0)continue;const z=dv.getFloat32(i+8,true);if(z>front){front=z;best=i;}back=Math.min(back,z);}
   if(best<0||front-back<.001)continue;
   const target=side<0?[.706,.294]:[.293,.706],center=FEMALE_EYE_CENTERS[id]?.[side<0?0:1]||[dv.getUint16(best+18,true)/65535,dv.getUint16(best+20,true)/65535],du=target[0]-center[0],dv0=target[1]-center[1];
   for(let i=0;i<copy.length;i+=32){if(dv.getFloat32(i,true)*side<=0)continue;const w=clamp((dv.getFloat32(i+8,true)-back)/(front-back)*1.8,0,1);const t=w*w*(3-2*w);
    dv.setUint16(i+18,Math.round(clamp(dv.getUint16(i+18,true)/65535+du*t,0,1)*65535),true);
    dv.setUint16(i+20,Math.round(clamp(dv.getUint16(i+20,true)/65535+dv0*t,0,1)*65535),true);
   }
  }return copy;
 }
 // Approximate the true skinned shoe support using the lowest source vertex per small
 // X/Z cell and bone-weight groups. No per-frame mesh scan or visual-only ground plane.
 function collectSupport(vertices,points,portrait){
  const d=new DataView(vertices.buffer,vertices.byteOffset,vertices.byteLength);
  for(let i=0;i<vertices.byteLength;i+=32){const y=d.getFloat32(i+4,true);if(portrait){portrait.min=Math.min(portrait.min,y);portrait.max=Math.max(portrait.max,y);}if(y>.28)continue;
   const x=d.getFloat32(i,true),z=d.getFloat32(i+8,true),j0=d.getUint8(i+22),j1=d.getUint8(i+23),w0=d.getUint8(i+26);
   const k=Math.floor(x/.018)+','+Math.floor(z/.018)+','+j0+','+j1+','+(w0>>5),old=points.get(k);
   if(old&&old[1]<=y)continue;
   const j=[j0,j1,d.getUint8(i+24),d.getUint8(i+25)],w=[w0,d.getUint8(i+27),d.getUint8(i+28),d.getUint8(i+29)],sum=w[0]+w[1]+w[2]+w[3];if(!sum)continue;
   points.set(k,[x,y,z,j[0]*16,j[1]*16,j[2]*16,j[3]*16,w[0]/sum,w[1]/sum,w[2]/sum,w[3]/sum]);
  }
 }
 function shoeMin(points,mat,sizeY){if(!points?.length)return 0;let low=Infinity;
  for(let i=0;i<points.length;i+=11){let y=0;const X=points[i],Y=points[i+1],Z=points[i+2];for(let j=0;j<4;j++){const w=points[i+7+j];if(w<=0)continue;const b=points[i+3+j];y+=w*(mat[b+1]*X+mat[b+5]*Y+mat[b+9]*Z+mat[b+13]);}low=Math.min(low,y*sizeY);}
  return low;
 }
 function shoeLift(points,mat,sizeY){const low=shoeMin(points,mat,sizeY);
  // Correct only penetration. Preserve real airborne phases of running, jumping etc.
  return low<0?clamp(-low+.003,0,.18):0;
 }
 const groundClips=new Set(['idle','walk','run','sneak','carryIdle','carryWalk','carryRun','chat','look','phone','wave']);
 function worldY(y,m,s,name,mat,size,tilt,roll){
  // Geographic render anchors are relative to its current surface/vehicle base. Ordinary
  // draw() already adds this once; direct WHV does not. Classic/indoor mode returns zero.
  const v=typeof window!=='undefined'&&typeof window.wcV3GeoOffset==='function'?window.wcV3GeoOffset():0;
  const geo=Number.isFinite(v)?v:0;
  const grounded=groundClips.has(name)&&!s.dead&&!s.carPose&&!s.seated&&s.exit==null&&s.jump==null&&!s.swim&&Math.abs(tilt||0)<.01&&Math.abs(roll||0)<.01;
  return y+geo+(grounded?shoeLift(m.support,mat,size[1]*m.scale):0);
 }
 function nativeMotion(o){
  const n=o.meta.nativeMotion;if(!n)return null;
  const available=o.buffer.byteLength-o.base,view=(off,num)=>{if(!Number.isInteger(off)||off<0||off%4||off+num*4>available)throw Error('Human native motion bounds');const a=new Float32Array(o.buffer,o.base+off,num);if(!a.every(Number.isFinite))throw Error('Human native motion finite');return a;};
  const basis=view(n.basis,288),clips=new Map();if(!Array.isArray(n.clips)||n.clips.length!==2)throw Error('Human native clips');
  for(const c of n.clips){if(!['walk','run'].includes(c.name)||!Number.isInteger(c.frames)||c.frames<2||c.frames>300||!Number.isFinite(c.duration)||c.duration<=0||clips.has(c.name))throw Error('Human native clip');clips.set(c.name,{...c,mat:view(c.offset,c.frames*288)});}
  const r=n.retarget;if(r?.version!==2||!Array.isArray(r.legacyMap)||r.legacyMap.length!==18||r.legacyMap.some(v=>!Number.isInteger(v)||v<0||v>=18))throw Error('Human native retarget');
  return {basis,clips,retarget:{idle:view(r.idle,288),positions:view(r.positions,54),inverse:view(r.inverse,288),legacyMap:r.legacyMap}};
 }
 function applyNativeBasis(mat,basis){const tmp=new Float32Array(16);for(let b=0;b<288;b+=16){for(let i=0;i<16;i++)tmp[i]=mat[b+i];for(let col=0;col<4;col++)for(let row=0;row<4;row++)mat[b+col*4+row]=tmp[row]*basis[b+col*4]+tmp[4+row]*basis[b+col*4+1]+tmp[8+row]*basis[b+col*4+2]+tmp[12+row]*basis[b+col*4+3];}}
 // 18 native joints use the source's actual hierarchy; the old palette's 3–5
 // are facial joints and cannot serve as torso/neck rotations.
 const nativeOrder=[0,1,3,4,5,2,6,7,8,9,10,11,12,13,14,15,16,17],nativeParents=[-1,0,5,1,3,4,4,6,7,0,9,10,4,12,13,0,15,16];
 const nativeOld=new Float32Array(288),nativeDelta=new Float32Array(288),nativePosed=new Float32Array(54),nativeF=new Float32Array(16);
 function mul4(a,ao,b,bo,out,oo){for(let c=0;c<4;c++)for(let r=0;r<4;r++)out[oo+c*4+r]=a[ao+r]*b[bo+c*4]+a[ao+4+r]*b[bo+c*4+1]+a[ao+8+r]*b[bo+c*4+2]+a[ao+12+r]*b[bo+c*4+3];}
 function ortho(m,o){
  let x=m[o],y=m[o+1],z=m[o+2],len=Math.hypot(x,y,z)||1;x/=len;y/=len;z/=len;
  let u=m[o+4],v=m[o+5],w=m[o+6],dot=u*x+v*y+w*z;u-=dot*x;v-=dot*y;w-=dot*z;len=Math.hypot(u,v,w)||1;u/=len;v/=len;w/=len;
  m[o]=x;m[o+1]=y;m[o+2]=z;m[o+4]=u;m[o+5]=v;m[o+6]=w;m[o+8]=y*w-z*v;m[o+9]=z*u-x*w;m[o+10]=x*v-y*u;
 }
 function applyNativeRetarget(mat,r){
  nativeOld.set(mat);
  for(const j of nativeOrder){const o=j*16,p=j*3;mul4(nativeOld,r.legacyMap[j]*16,r.inverse,o,nativeDelta,o);ortho(nativeDelta,o);
   const parent=nativeParents[j],origin=r.positions;if(parent<0){for(let k=0;k<3;k++)nativePosed[p+k]=nativeDelta[o+k]*origin[p]+nativeDelta[o+4+k]*origin[p+1]+nativeDelta[o+8+k]*origin[p+2]+nativeDelta[o+12+k];}
   else{const q=parent*3,a=parent*16,x=origin[p]-origin[q],y=origin[p+1]-origin[q+1],z=origin[p+2]-origin[q+2];for(let k=0;k<3;k++)nativePosed[p+k]=nativePosed[q+k]+nativeDelta[a+k]*x+nativeDelta[a+4+k]*y+nativeDelta[a+8+k]*z;}
   for(let k=0;k<16;k++)nativeF[k]=nativeDelta[o+k];
   for(let k=0;k<3;k++)nativeF[12+k]=nativePosed[p+k]-nativeF[k]*origin[p]-nativeF[4+k]*origin[p+1]-nativeF[8+k]*origin[p+2];
   nativeF[3]=nativeF[7]=nativeF[11]=0;nativeF[15]=1;
   mul4(nativeF,0,r.idle,o,mat,o);
  }
 }
 function upload(o){
  const {gl}=gpu;
  if(!Array.isArray(o.meta.parts)||o.meta.parts.length>60||!o.meta.parts.length)throw Error('Human V3 parts');
  const native=nativeMotion(o),parts=[],supportPoints=new Map(),headTop={max:-Infinity},handRest={8:[0,0,0,0],14:[0,0,0,0]},female=!o.meta.lod&&(o.meta.id==='lina'||/^npc-0(?:[0-4][0-9]|50)$/.test(o.meta.id)||/^police-0(?:[01][0-9]|2[0-4])$/.test(o.meta.id));
  try{for(const p of o.meta.parts){
   if(!Number.isInteger(p.vertices)||p.vertices<1||p.vertices>=65536||!Number.isInteger(p.indices)||p.indices%3||p.indices<3||p.offset<0||p.indexOffset<0||o.base+p.offset+p.vertices*32>o.buffer.byteLength||o.base+p.indexOffset+p.indices*2>o.buffer.byteLength)throw Error('Human V3 mesh bounds');
   const rawVertices=new Uint8Array(o.buffer,o.base+p.offset,p.vertices*32),vertices=female&&p.vertices===552&&parts.length===o.meta.parts.length-1?femaleEyes(rawVertices,o.meta.id):rawVertices,indices=new Uint16Array(o.buffer,o.base+p.indexOffset,p.indices);
   if(indices.some(v=>v>=p.vertices))throw Error('Human V3 index');
   const portrait=o.meta.lod?null:{min:Infinity,max:-Infinity};collectSupport(vertices,supportPoints,portrait);if(portrait)headTop.max=Math.max(headTop.max,portrait.max);
   if(native){const d=new DataView(vertices.buffer,vertices.byteOffset,vertices.byteLength);for(let z=0;z<vertices.byteLength;z+=32){const j=d.getUint8(z+22),w=d.getUint8(z+26);if((j===8||j===14)&&w>180){const a=handRest[j];for(let k=0;k<3;k++)a[k]+=d.getFloat32(z+k*4,true);a[3]++;}}}
   const b=gl.createBuffer(),i=gl.createBuffer();if(!b||!i)throw Error('Human V3 GPU');
   gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,vertices,gl.STATIC_DRAW);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,i);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,indices,gl.STATIC_DRAW);
   parts.push({...p,b,i,portrait:!!portrait&&portrait.max-portrait.min>.09,skin:/^ref-[fmp]\d{2}$/.test(o.meta.id)?2:female&&parts.length===0?1:0,expression:o.meta.id==='milo'&&p.texture==='862a26e335e958b7.jpg'?[1,1.5686]:o.meta.id==='claude'&&parts.length===0?[-1,1.5601]:[0,0],tex:image(p.texture)});
  }}catch(e){for(const p of parts){gl.deleteBuffer(p.b);gl.deleteBuffer(p.i);}throw e;}
  return {wcHumanV3:true,lod:!!o.meta.lod,name:o.meta.id,scale:o.meta.scale,clips:Object.fromEntries(clipNames.map(k=>[k,true])),gpu:{parts},support:new Float32Array([...supportPoints.values()].flat()),nativeMotion:native,headTop:headTop.max,handRest,hand:[.25,.95,.15],last:performance.now()};
 }
 function evict(){
  const {gl}=gpu;
  const ready=[...cache.entries()].filter(([k,v])=>v.model&&!['milo','niko','claude'].includes(k)).sort((a,b)=>a[1].model.last-b[1].model.last);
  while(ready.length>MAX_MODELS){const [k,v]=ready.shift();if(performance.now()-v.model.last<1800)break;for(const p of v.model.gpu.parts){gl.deleteBuffer(p.b);gl.deleteBuffer(p.i);}cache.delete(k);}
 }
 function pump(){
  while(inflight<MAX_REQUESTS&&queue.length){const id=queue.shift(),e=cache.get(id);if(!e||e.model)continue;inflight++;get(id+'.whv').then(decode).then(o=>{if(coldActive)return new Promise((resolve,reject)=>coldFull.push({entry:e,o,resolve,reject}));e.model=upload(o);evict();}).catch(error=>{e.error=error;e.retry=performance.now()+30000;console.warn('Human V3 actor:',id,error);}).finally(()=>{inflight--;pump();});}
 }
 function model(id,gl,prog,A,U){
  const priority=['milo','niko','claude','lina'].includes(id)?100:10;
  if(sourceReferenceActive)id=referenceModelId(id);
  if(failed)return null;try{init(gl,prog,A,U);preload();}catch(e){failed=true;console.warn(e);return null;}
  let entry=cache.get(id);
  if(!entry||entry.error&&performance.now()>entry.retry){entry={priority,wanted:coldSerial};cache.set(id,entry);if(queue.length<MAX_MODELS*2){queue.push(id);pump();}else cache.delete(id);}
  entry.priority=Math.max(entry.priority||0,priority);entry.wanted=coldSerial;
  if(entry.model&&!entry.model.disabled&&motion&&entry.model.gpu.parts.every(p=>!p.tex||p.tex.ready||p.tex.error)){entry.model.last=performance.now();return entry.model;}return null;
 }
 function lodModel(id,gl,prog,A,U){
  if(sourceReferenceActive)id=referenceModelId(id);
  const reference=/^ref-[fmp]\d{2}$/.test(id),referencePolice=id.startsWith('ref-p');
  if(failed)return null;try{init(gl,prog,A,U);preload();if(!reference)image('npc-lod-atlas.png');}catch(e){return null;}
  if(!reference&&!/^(npc|police)-\d{3}$/.test(id))return null;
  const n=Number(id.slice(-3)),group=referencePolice?5:reference?4:id.startsWith('police')?(n<25?2:3):(n<51?0:1);
  let pack=lodPacks.get(group);
  if(!pack||pack.error&&performance.now()>pack.retry){
   pack={};lodPacks.set(group,pack);
   get(referencePolice?'ref-police-lod.whv':reference?'ref-lod.whv':'npc-lod'+group+'.whv').then(buffer=>{
    const d=new DataView(buffer);if(d.byteLength<8||d.getUint32(0,true)!==0x444c4357)throw Error('NPC LOD header');
    const len=d.getUint32(4,true),base=8+len;if(len>65536||base>buffer.byteLength)throw Error('NPC LOD directory');
    const header=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,8,len)));
    if(header.version!==1)throw Error('NPC LOD version');
    pack.models=header.models;pack.buffer=buffer;pack.base=base;
   }).catch(e=>{pack.error=e;pack.retry=performance.now()+30000;console.warn('NPC LOD pack',group,e);});
  }
  if(!motion||!pack.models||(!reference&&!image('npc-lod-atlas.png')?.ready))return null;
  let m=lodCache.get(id);
  if(!m){
   const rec=pack.models[id];if(!rec)return null;
   const [start,len]=rec,base=pack.base+start;
   if(start<0||len<8||base+len>pack.buffer.byteLength)return null;
   if(coldActive&&lodBudget<=0)return null;if(coldActive)lodBudget--;
   try{const o=decode(pack.buffer.slice(base,base+len));if(o.meta.id!==id)throw Error('NPC LOD id');o.meta.lod=true;m=upload(o);lodCache.set(id,m);}
   catch(e){console.warn('NPC LOD actor',id,e);lodCache.set(id,{disabled:true});return null;}
  }
  if(m.disabled||(reference&&!m.gpu.parts.every(p=>!p.tex||p.tex.ready||p.tex.error)))return null;
  m.last=performance.now();return m;
 }
 function npcId(p){
  if(Number.isInteger(p.wcPoliceIndex)&&p.wcPoliceIndex>=0&&p.wcPoliceIndex<50)return 'police-'+String(p.wcPoliceIndex).padStart(3,'0');
  if(!identity.has(p)){
   // Stable for the lifetime of a pedestrian; use the synchronized identity seed where available.
   const seed=p.identity?.seed??p.seed??p.id??p.wcV2Seed??p.identity?.id??++serial;
   let h=2166136261;for(const c of String(seed)){h=Math.imul(h^c.charCodeAt(0),16777619)>>>0;}
   identity.set(p,'npc-'+String(h%102).padStart(3,'0'));
  }return identity.get(p);
 }
 function palmCenter(mat,j){
  const r=[j===8?.5115:-.5115,.99985,.27425],i=j*16;
  return [0,1,2].map(k=>mat[i+k]*r[0]+mat[i+4+k]*r[1]+mat[i+8+k]*r[2]+mat[i+12+k]);
 }
 function modelMotion(name,m,unarmed=true){const id=unarmed&&['milo','niko','claude'].includes(m?.name)?'hero'+name[0].toUpperCase()+name.slice(1):null;return id&&motion.has(id)?motion.get(id):motion.get(name);}
 const carryBodyClip=name=>['idle','walk','fastWalk','jog','run'].includes(name);
 function sample(name,val,loop,mat,hand,carryId=1,model=null,override=null){
  const carry=name.startsWith('carry'),baseName=override||(carry?name.slice(5).toLowerCase():name);
  const c=modelMotion(baseName,model,!carry||carryBodyClip(baseName))||motion.get('idle'),native=!c.mocap&&!carry&&model?.nativeMotion?.clips.get(baseName),clip=native||c;
  // The game gait controls spatial distance. Normalize using existing game cadence, then evaluate the source's native full cycle.
  const u=loop?((val/c.duration)%1+1)%1:clamp(val,0,1),f=u*(clip.frames-1),i=Math.floor(f),j=Math.min(clip.frames-1,i+1),t=f-i;
  for(let k=0;k<288;k++)mat[k]=clip.mat[i*288+k]*(1-t)+clip.mat[j*288+k]*t;
  const hf=u*(c.frames-1),hi=Math.floor(hf),hj=Math.min(c.frames-1,hi+1),ht=hf-hi;
  for(let k=0;k<3;k++)hand[k]=c.hands[hi*3+k]*(1-ht)+c.hands[hj*3+k]*ht;
  if(native)return;
  const displayShoulders=carry&&c.mocap?.heroNative&&carryBodyClip(baseName)?[6,12].map(j=>pivot(mat,j,weightPivots[j])):null;
  if(carry){
   const shoulders=displayShoulders,rig=weightPivots;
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
   // Preserve the existing upper-limb pose as a group, but attach its shoulder
   // midpoint to the new captured body rather than a fixed world-space rest.
   if(shoulders){const center=vmul(vadd(...shoulders),.5),current=vmul(vadd(pivot(mat,6,rig[6]),pivot(mat,12,rig[12])),.5),delta=vsub(center,current);
    for(const j of [6,7,8,12,13,14])for(let k=0;k<3;k++)mat[j*16+12+k]+=delta[k];}
  }
  // Cosmetic grip: keep the prop centered on the actual palm mesh, not the wrist joint.
  // This changes only drawing and skinning; all game input and hit logic stays unchanged.
  if(carryId&&(carry||name==='aim'||name==='shoot'||name==='recoil')){
   const a=carry?carryAngles(true):[0,0],primary=palmCenter(mat,14),support=palmCenter(mat,8);
   for(let k=0;k<3;k++)hand[k]=primary[k];
   const offset=carryRotate([.025,.012,[0,.06,.12,.17][carryId]||.06],a);
   const delta=primary.map((v,k)=>v+offset[k]-support[k]);
   for(const [j,w] of [[6,.08],[7,.48],[8,1]])for(let k=0;k<3;k++)mat[j*16+12+k]+=delta[k]*w;
  }
  if(displayShoulders&&carryId){restDisplayArms(mat,hand,displayShoulders);}
  // No double translation for stages where the existing vehicle path moves the actor.
  if(name.startsWith('car')&&name!=='carDriver'){
   const root=mat[12],z=mat[14];if(name==='carEntry'||name==='carExit'||name==='carStep'){
    for(let k=0;k<18;k++){mat[k*16+12]-=root;mat[k*16+14]-=z;}hand[0]-=root;hand[2]-=z;
   }
  }
  // Preserve all existing action clips via source-rest calibration instead of generic rest skinning.
  if(model?.nativeMotion){if(c.mocap&&!carry&&!c.mocap.seatedIdle)nativeMocap(mat,model);else applyNativeRetarget(mat,model.nativeMotion.retarget);}
 }
 // Original rig pivots reconstructed from parent-child matrices, <0.6mm residual.
 const weightPivots=[[0,.9,0],[0,1.0966,-.0156],[0,1.5044,.015],null,null,null,[.1882,1.3995,.0213],[.3549,1.2082,.0196],[.4875,1.0815,.2071],[.1096,.9333,-.0038],[.1532,.5077,.0307],[.1963,.0724,.0187],[-.1881,1.3996,.0214],[-.3554,1.2088,.019],[-.4886,1.0822,.2069],[-.1096,.9333,-.0037],[-.1519,.5074,.0309],[-.1961,.0725,.0188]];
 const vadd=(a,b)=>a.map((v,k)=>v+b[k]),vsub=(a,b)=>a.map((v,k)=>v-b[k]),vmul=(a,s)=>a.map(v=>v*s);
 const dot3=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],cross3=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit3=a=>vmul(a,1/(Math.hypot(...a)||1));
 const smooth=t=>{t=clamp(t,0,1);return t*t*(3-2*t);};
 const phase01=t=>((t%1)+1)%1;
 function pivot(mat,j,p=weightPivots[j]){const o=j*16;return [0,1,2].map(k=>mat[o+k]*p[0]+mat[o+4+k]*p[1]+mat[o+8+k]*p[2]+mat[o+12+k]);}
 function rotateV(v,from,to){const a=unit3(from),b=unit3(to),d=clamp(dot3(a,b),-1,1),c=cross3(a,b);
  if(d<-.9999){const axis=unit3(cross3(a,Math.abs(a[0])<.9?[1,0,0]:[0,1,0]));return vsub(vmul(axis,2*dot3(axis,v)),v);}
  return vadd(v,vadd(cross3(c,v),vmul(cross3(c,cross3(c,v)),1/(1+d))));
 }
 function setPivot(mat,j,p,rig=weightPivots){const o=j*16,q=rig[j];for(let k=0;k<3;k++)mat[o+12+k]=p[k]-mat[o+k]*q[0]-mat[o+4+k]*q[1]-mat[o+8+k]*q[2];}
 function boneFit(mat,j,p,oldDir,newDir,rig=weightPivots){const o=j*16;for(let i=0;i<3;i++){const c=o+i*4,r=rotateV([mat[c],mat[c+1],mat[c+2]],oldDir,newDir);mat.set(r,c);}ortho(mat,o);setPivot(mat,j,p,rig);}
 function relaxedHands(mat){
  // The mesh's original palm points diagonally down/forward. Align that
  // anatomical longitudinal direction to the forearm, preserving its roll.
  // Never rotate the hand independently around world X/Y (which opens palms).
  for(const [el,w,side] of [[7,8,1],[13,14,-1]]){
   const q=pivot(mat,w),u=unit3(vsub(q,pivot(mat,el))),o=w*16,e=el*16,rest=[side*.0403,-.079,.096],from=[0,1,2].map(k=>mat[e+k]*rest[0]+mat[e+4+k]*rest[1]+mat[e+8+k]*rest[2]);
   for(let c=0;c<3;c++){const a=e+c*4,v=rotateV([mat[a],mat[a+1],mat[a+2]],from,u);for(let r=0;r<3;r++)mat[o+c*4+r]=.12*mat[o+c*4+r]+.88*v[r];}
   ortho(mat,o);setPivot(mat,w,q);
  }
 }
 function strideFor(speed,run){return run?clamp(2.2+(speed-3.5)*.24,2.1,3.8):clamp(.85+.26*speed,.92,1.72);}
 function footPath(phase,stride,run,side){
  const q=phase01(phase+(side<0?.5:0)-(run?.86:.25)),stance=run?.31:.57,reach=stride*stance*.5;
  if(q<stance)return {point:[side*.104,.097,reach-stride*q],contact:1,q};
  const u=(q-stance)/(1-stance),h=Math.sin(Math.PI*u);return{point:[side*(.104+.018*h),.097+(run?.24:.155)*h*h,-reach+2*reach*smooth(u)],contact:0,q};
 }
 function weightLegs(mat,phase,stride,run,mix=1,travel=null,where=null,m=null){
  const desired=[footPath(phase,stride,run,1),footPath(phase,stride,run,-1)];
  if(travel&&where&&m){
   const [x,,z,a,size]=where,cos=Math.cos(a),sin=Math.sin(a),sx=size[0]*m.scale,sz=size[2]*m.scale;
   travel.plants??=[null,null];
   for(let i=0;i<2;i++){const f=desired[i];if(!f.contact){travel.plants[i]=null;continue;}
    const X=f.point[0]*sx,Z=f.point[2]*sz;let pin=travel.plants[i];
    if(!pin||pin.q>f.q){pin={x:x+cos*X+sin*Z,z:z-sin*X+cos*Z,q:f.q};travel.plants[i]=pin;}
    const dx=pin.x-x,dz=pin.z-z,px=(cos*dx-sin*dz)/sx,pz=(sin*dx+cos*dz)/sz;
    if(Math.hypot(px-f.point[0],pz-f.point[2])<.24){f.point[0]=px;f.point[2]=pz;}else{pin.x=x+cos*X+sin*Z;pin.z=z-sin*X+cos*Z;}
    pin.q=f.q;
   }
  }
  let down=0;const sideWeight=Math.cos(Math.PI*2*(phase-(run?.015:.525)))*.026*mix;
  for(const [i,h,k,f] of [[0,9,10,11],[1,15,16,17]]){
   const original=pivot(mat,f),target=desired[i].point.map((v,z)=>original[z]+(v-original[z])*mix),hip=vadd(pivot(mat,h),[sideWeight,0,0]),L=Math.hypot(...vsub(weightPivots[k],weightPivots[h]))+Math.hypot(...vsub(weightPivots[f],weightPivots[k]))-.012;
   desired[i].target=target;const d=vsub(target,hip),limit=Math.sqrt(Math.max(.02,L*L-d[0]*d[0]-d[2]*d[2]));down=Math.max(down,hip[1]-target[1]-limit);
  }
  down=clamp(down,0,.15);
  for(let j=0;j<18;j++){mat[j*16+12]+=sideWeight;mat[j*16+13]-=down;}
  for(const [i,h,k,f] of [[0,9,10,11],[1,15,16,17]]){
   const H=pivot(mat,h),K=pivot(mat,k),F=pivot(mat,f),t=desired[i].target,l1=Math.hypot(...vsub(weightPivots[k],weightPivots[h])),l2=Math.hypot(...vsub(weightPivots[f],weightPivots[k])),delta=vsub(t,H),d=clamp(Math.hypot(...delta),Math.abs(l1-l2)+.002,l1+l2-.002),u=unit3(delta),T=vadd(H,vmul(u,d));
   const along=(l1*l1-l2*l2+d*d)/(2*d),bend=Math.sqrt(Math.max(0,l1*l1-along*along)),v=unit3(vsub([0,0,1],vmul(u,u[2]))),N=vadd(H,vadd(vmul(u,along),vmul(v,bend)));
   boneFit(mat,h,H,vsub(K,H),vsub(N,H));boneFit(mat,k,N,vsub(F,K),vsub(T,N));
   if(desired[i].contact&&mix>.01){const o=f*16,c=motion?.get('idle')?.mat,edge=desired[i].q/(run?.31:.57),flat=smooth(Math.min(edge,1-edge)*5)*mix;
    if(c){for(let col=0;col<3;col++)for(let r=0;r<3;r++)mat[o+col*4+r]=mat[o+col*4+r]*(1-flat)+c[o+col*4+r]*flat;ortho(mat,o);}
   }setPivot(mat,f,T);
  }desired.shift=[sideWeight,-down,0];return desired;
 }
  // Actual XSens-captured locomotion. The original source cycles contain pelvis,
 // shoulder, and ankle roll; we only constrain measured contact frames to the
 // world and adapt stride to the authoritative movement speed.
 const capturedNames=new Set(['walk','fastWalk','jog','run']);
 function modelPivots(m){
  if(!m.nativeMotion)return weightPivots;
  if(m.motionPivots)return m.motionPivots;
  const r=m.nativeMotion.retarget;return m.motionPivots=Array.from({length:18},(_,j)=>{
   const o=j*16,p=j*3,d=[r.positions[p]-r.idle[o+12],r.positions[p+1]-r.idle[o+13],r.positions[p+2]-r.idle[o+14]];
   return [0,1,2].map(c=>r.idle[o+c*4]*d[0]+r.idle[o+c*4+1]*d[1]+r.idle[o+c*4+2]*d[2]);
  });
 }
 function fitAt(mat,j,p,oldDir,newDir,rig){boneFit(mat,j,p,oldDir,newDir,rig);}
 function nativeMocap(mat,m){
  const rig=modelPivots(m),orig=Array.from({length:18},(_,j)=>weightPivots[j]?pivot(mat,j):null);
  applyNativeRetarget(mat,m.nativeMotion.retarget);
  // Match measured world-space segment directions on each actual native rig;
  // the source's native lengths, mesh and textures are never replaced.
  for(const [h,k,f] of [[6,7,8],[12,13,14],[9,10,11],[15,16,17]]){
   const H=pivot(mat,h,rig[h]),K=pivot(mat,k,rig[k]),F=pivot(mat,f,rig[f]),u=unit3(vsub(orig[k],orig[h])),v=unit3(vsub(orig[f],orig[k])),N=vadd(H,vmul(u,Math.hypot(...vsub(rig[k],rig[h])))),T=vadd(N,vmul(v,Math.hypot(...vsub(rig[f],rig[k]))));
   fitAt(mat,h,H,vsub(K,H),vsub(N,H),rig);fitAt(mat,k,N,vsub(F,K),vsub(T,N),rig);
   if(h===6||h===12){const palm=m.handRest?.[f],rest=palm&&palm[3]>0?vsub(palm.slice(0,3).map(x=>x/palm[3]),rig[f]):null;if(rest&&Math.hypot(...rest)>.015){const o=k*16,w=f*16,dir=[0,1,2].map(j=>mat[o+j]*rest[0]+mat[o+4+j]*rest[1]+mat[o+8+j]*rest[2]);for(let c=0;c<3;c++){const a=o+c*4,rot=rotateV([mat[a],mat[a+1],mat[a+2]],dir,v);mat.set(rot,w+c*4);}ortho(mat,w);}}
   setPivot(mat,f,T,rig);
  }
 }
 function capturedLocomotionClip(s,previous=''){
  // Natural speed bands for the actual recorded strides. The old fastWalk
  // clip was present but unreachable, forcing moderately fast walkers to jog.
  // Distances, collision and input speed remain owned by physics.
  const speed=Math.max(0,Number(s.speed)||0);
  if(speed<1.38||(previous==='walk'&&speed<1.53))return 'walk';
  if(speed<2.65||(previous==='fastWalk'&&speed<2.80))return 'fastWalk';
  if(speed<4.50||s.normalWalk&&!s.carry||s.carry&&speed<=6.2)return 'jog';
  return 'run';
 }
 function captureStride(m,c,speed){
  const r=modelPivots(m),leg=Math.hypot(...vsub(r[10],r[9]))+Math.hypot(...vsub(r[11],r[10])),base=c.mocap.stride*clamp(leg/.868,.7,1.3),natural=base/c.duration;
  // Game sprint speed is higher than this captured actor ran: lengthen the
  // cycle before accelerating cadence, and respect original leg reach.
  if(c.mocap.heroNative&&c.name==='walk')return clamp(base*Math.sqrt(Math.max(.45,speed/natural)),base*.72,base*.86);
  if(c.name==='fastWalk')return c.mocap.heroNative?clamp(base*(.62+.025*speed/natural),base*.63,base*.70):clamp(base*(.57+.035*speed/natural),base*.60,base*.67);
  return (c.name==='run'||(c.name==='jog'&&speed>4.5))?clamp(base*(.8+.38*(speed/natural)),base*.95,Math.min(3.2,base*1.95)):
   clamp(base*Math.sqrt(Math.max(.45,speed/natural)),base*.72,base*(c.name==='walk'?1.14:1.30));
 }
 function contactAt(c,phase,k){const v=c.mocap?.contact?.[k];return !!v&&v[Math.round((c.mocap?.transition?clamp(phase,0,1):phase01(phase))*(v.length-1))]==='1';}
 function contactWeight(c,phase,k){if(!contactAt(c,phase,k))return 0;const n=c.frames-1;let q=1;const edge=c.mocap?.heroNative?1:2;for(let i=1;i<=edge;i++){if(!contactAt(c,phase-i/n,k)||!contactAt(c,phase+i/n,k)){q=i/(edge+1);break;}}return q;}
 function matchedPhase(oldName,next,phase,m,unarmed){
  const o=modelMotion(oldName,m,unarmed),c=modelMotion(next,m,unarmed);if(!o?.mocap||!c?.mocap)return phase;
  const b=[contactAt(o,phase,0),contactAt(o,phase,1)];let best=phase,score=10;
  for(let i=0;i<c.frames-1;i++){const u=i/(c.frames-1),diff=Math.abs(u-phase),s=Math.min(diff,1-diff)+(contactAt(c,u,0)!==b[0]?.55:0)+(contactAt(c,u,1)!==b[1]?.55:0);if(s<score){score=s;best=u;}}
  return best;
 }
 function standingPelvis(m,rig){
  if(Number.isFinite(m.standPelvis))return m.standPelvis;
  const pose=new Float32Array(288),hand=new Float32Array(3);sample('idle',0,true,pose,hand,0,m,'idle');
  return m.standPelvis=pivot(pose,0,rig[0])[1];
 }
 function capturedLegs(mat,m,c,travel,where,continuity=null){
  const rig=modelPivots(m),[x,,z,a,size]=where,cos=Math.cos(a),sin=Math.sin(a),sx=size[0]*m.scale,sz=size[2]*m.scale,legs=[[9,10,11],[15,16,17]],desired=[],pins=travel.plants??=[null,null];
  const leg=Math.hypot(...vsub(rig[10],rig[9]))+Math.hypot(...vsub(rig[11],rig[10])),base=c.mocap.stride*clamp(leg/.868,.7,1.3),stretch=clamp(travel.stride/base,c.name==='fastWalk'?.56:.72,1.65);let down=0;
  for(let i=0;i<2;i++){
   const [h,k,f]=legs[i],H=pivot(mat,h,rig[h]),K=pivot(mat,k,rig[k]),F=pivot(mat,f,rig[f]),l1=Math.hypot(...vsub(rig[k],rig[h])),l2=Math.hypot(...vsub(rig[f],rig[k]));
   let target=[F[0],F[1],clamp(F[2]*stretch,-.60,.60)],w=continuity?.relaxPins?0:contactWeight(c,travel.phase,i);
   if(w>0){
    const X=target[0]*sx,Z=target[2]*sz;let pin=pins[i];
    if(!pin)pin=pins[i]={x:x+cos*X+sin*Z,z:z-sin*X+cos*Z,phase:travel.phase};
    const dx=pin.x-x,dz=pin.z-z,px=(cos*dx-sin*dz)/sx,pz=(sin*dx+cos*dz)/sz;
    const ex=px-target[0],ez=pz-target[2],e=Math.hypot(ex,ez),limit=Math.min(1,.33/(e||1));target[0]+=ex*w*limit;target[2]+=ez*w*limit;if(e>.33){pin.x+=(x+cos*X+sin*Z-pin.x)*.18;pin.z+=(z-sin*X+cos*Z-pin.z)*.18;}
    pin.phase=travel.phase;
   }else pins[i]=null;
   // At a captured start/turn/settle, cap the world-space ankle correction
   // across the blend, rather than snapping from a released plant to idle.
   if(continuity?.history?.feet?.[i]){
    const prev=continuity.history.feet[i],dt=clamp((continuity.now-continuity.history.at)/1000,0,.10),X=target[0]*sx,Z=target[2]*sz,wx=x+cos*X+sin*Z,wz=z-sin*X+cos*Z,dx=wx-prev[0],dz=wz-prev[2],limit=Math.max(2.8,continuity.speed*2.65)*dt,k=Math.min(1,limit/(Math.hypot(dx,dz)||1)),px=prev[0]+dx*k-x,pz=prev[2]+dz*k-z;
    target[0]=(cos*px-sin*pz)/sx;target[2]=(sin*px+cos*pz)/sz;
    const sy=size[1]*m.scale,dy=target[1]*sy-prev[1];target[1]=(prev[1]+clamp(dy,-Math.max(1.7,continuity.speed)*dt,Math.max(1.7,continuity.speed)*dt))/sy;
   }
   const d=vsub(target,H),maxL=l1+l2-.004,limit=Math.sqrt(Math.max(.01,maxL*maxL-d[0]*d[0]-d[2]*d[2]));
   down=Math.max(down,H[1]-target[1]-limit);desired.push({target,H,K,F,l1,l2});
  }
  // Keep the walking pelvis upright without moving the actor or shoe targets.
  const upright=c.name==='walk'||c.name==='fastWalk'||c.mocap?.heroNative&&c.name==='jog'&&travel.normalWalk>.5;let rise=0;
  if(upright){const root=pivot(mat,0,rig[0])[1],floor=standingPelvis(m,rig)-.055;
   rise=clamp(floor-root,0,.12);for(const d of desired)rise=Math.min(rise,Math.max(0,d.l1+d.l2-.006-(d.H[1]-d.target[1])));
   down=0;for(const d of desired){const q=vsub(d.target,d.H),L=d.l1+d.l2-.004,Ly=Math.sqrt(Math.max(.01,L*L-q[0]*q[0]-q[2]*q[2]));down=Math.max(down,d.H[1]+rise-d.target[1]-Ly);}
   down=clamp(down,0,Math.max(0,Math.min(.045,root+rise-floor)));
  }else {down=clamp(down,0,.135);if(travel.normalWalk&&(c.name==='run'||c.name==='jog')){const root=pivot(mat,0,rig[0])[1],floor=standingPelvis(m,rig)-.055;rise=clamp(floor-root+down,0,.12)*travel.normalWalk;for(const d of desired){const q=vsub(d.target,d.H),L=d.l1+d.l2-.004,Ly=Math.sqrt(Math.max(.001,L*L-q[0]*q[0]-q[2]*q[2]));rise=Math.min(rise,Math.max(0,Ly-(d.H[1]-down-d.target[1])));}}}
  for(let j=0;j<18;j++)mat[j*16+13]+=rise-down;
  for(let i=0;i<2;i++){
   const [h,k,f]=legs[i],d=desired[i],H=pivot(mat,h,rig[h]),K=pivot(mat,k,rig[k]),F=pivot(mat,f,rig[f]);
   if(upright){const dx=d.target[0]-H[0],dz=d.target[2]-H[2],dy=d.target[1]-H[1],L=d.l1+d.l2-.004,reach=Math.sqrt(Math.max(.001,L*L-dy*dy)),horizontal=Math.hypot(dx,dz);if(horizontal>reach){const t=reach/horizontal;d.target[0]=H[0]+dx*t;d.target[2]=H[2]+dz*t;if(pins[i]){const X=d.target[0]*sx,Z=d.target[2]*sz;pins[i].x=x+cos*X+sin*Z;pins[i].z=z-sin*X+cos*Z;}}}
   const delta=vsub(d.target,H),u=unit3(delta),l=clamp(Math.hypot(...delta),Math.abs(d.l1-d.l2)+.002,d.l1+d.l2-.002),T=vadd(H,vmul(u,l)),along=(d.l1*d.l1-d.l2*d.l2+l*l)/(2*l),bend=Math.sqrt(Math.max(0,d.l1*d.l1-along*along)),old=vsub(K,H),rawPole=unit3(vsub(old,vmul(u,dot3(old,u)))),front=unit3(vsub([0,0,1],vmul(u,u[2]))),lateral=vsub(rawPole,vmul(front,dot3(rawPole,front))),q=Math.min(.52,Math.hypot(...lateral)),v=c.mocap?.heroNative?unit3(vadd(vmul(front,Math.sqrt(1-q*q)),vmul(unit3(lateral),q))):rawPole;
   const N=vadd(H,vadd(vmul(u,along),vmul(v,bend)));fitAt(mat,h,H,vsub(K,H),vsub(N,H),rig);fitAt(mat,k,N,vsub(F,K),vsub(T,N),rig);setPivot(mat,f,T,rig);
  }
  return down-rise;
 }
 function locomotionPhase(st,s,where,now,name,m){
  const [x,,z,a,size]=where,active=['walk','run','sneak','fastWalk','jog'].includes(name),old=st.travel,c=modelMotion(name,m,!s.carry||carryBodyClip(name));
  let stride=c?.mocap&&active?captureStride(m,c,s.speed||0):strideFor(s.speed||0,name==='run');
  if(s.normalWalk&&!s.carry&&(c?.name==='run'||c?.name==='jog'))stride*=.83;
  if(!old||old.model!==m.name){const phase=c?.mocap&&active?(st.diversity??.25):m.nativeMotion&&active?phase01((s.gait??s.time)/motion.get(name).duration):name==='run'?.86:.25;st.travel={x,z,a,at:now,phase,stride,model:m.name,active,name,plants:[null,null]};return st.travel;}
  const dt=(now-old.at)/1000,d=Math.hypot(x-old.x,z-old.z);
  if(dt>0){if(old.name!==name){if(active&&c?.mocap){old.phase=old.active?matchedPhase(old.name,name,old.phase,m,!s.carry||carryBodyClip(name)):(st.diversity??old.phase);}else if(active&&old.active&&!m.nativeMotion){old.phase=phase01(old.phase+(name==='run'?.86:.25)-(old.name==='run'?.86:.25));}else if(active&&!old.active&&!m.nativeMotion){old.phase=name==='run'?.86:.25;}old.plants=[null,null];old.name=name;}const pace=clamp(Number(s.speed)||0,0,15),maxTravel=Math.max(4,Math.min(18,(pace*1.35+.9)*Math.min(dt,3)+.25));
   // Render gaps alone must not restart a walking clip at the same sample.
   // Preserve the measured world-distance phase on plausible slow frames,
   // but release a stale planted-foot anchor and never extrapolate teleports.
   if(active&&dt<4&&d<maxTravel){if(dt>=.30||d>=4)old.plants=[null,null];old.stride+=(stride-old.stride)*Math.min(1,dt*7);old.phase=phase01(old.phase+d/Math.max(.15,old.stride*size[2]*m.scale));}
   else if(dt>=.5||d>=4){old.phase=c?.mocap?(st.diversity??.25):name==='run'?.86:.25;old.stride=stride;old.plants=[null,null];}
   old.x=x;old.z=z;old.a=a;old.at=now;old.active=active;
  }return old;
 }
 // Genuine non-looping capture poses layered over the authoritative walk state.
 // No root motion or actor yaw is applied by the animation layer.
 function transitionPlan(st,s,where,now,gait,m){
  const [x,,z,a]=where,moving=gait==='walk'||gait==='run',eligible=moving||gait==='idle',ready=motion?.has('startMove')&&motion.has('stopMove')&&motion.has('turnLeft')&&motion.has('turnRight');
  if(!eligible||!ready){st.motionTrack=null;st.transition=null;st.footHistory=null;st.smoothUntil=0;return null;}
  let tr=st.motionTrack,t=st.transition;
  if(!tr||tr.model!==m.name){st.motionTrack={x,z,a,at:now,moving,speed:s.speed||0,model:m.name,turn:0,turnLock:0};st.transition=null;return null;}
  const dt=(now-tr.at)/1000,d=Math.hypot(x-tr.x,z-tr.z);
  if(dt>.55||d>4){st.motionTrack={x,z,a,at:now,moving,speed:s.speed||0,model:m.name,turn:0,turnLock:0};st.transition=null;st.footHistory=null;st.smoothUntil=0;return null;}
  if(dt>.001){
   const da=Math.atan2(Math.sin(a-tr.a),Math.cos(a-tr.a));
   if(Math.abs(da)/dt>1.2)tr.turn=Math.sign(da)===Math.sign(tr.turn)?tr.turn+da:da;else tr.turn*=Math.exp(-dt*12);
   let name=null,duration=0,amount=1;
   if(moving&&!tr.moving){name='startMove';duration=(s.speed||0)>3.0?280:480;amount=(s.speed||0)>3.0?.65:.92;tr.turn=0;}
   else if(!moving&&tr.moving){name='stopMove';duration=tr.speed>3?440:600;amount=.95;tr.turn=0;}
   else if(moving&&tr.moving&&Math.abs(tr.turn)>.14&&now>=tr.turnLock&&(!t||now-t.at>t.duration*.75)){
    name=tr.turn>0?'turnRight':'turnLeft';duration=(s.speed||0)>3?300:460;amount=(s.speed||0)>3?.62:.87;tr.turn=0;tr.turnLock=now+duration+140;
   }
   if(name){t=st.transition={name,at:now,duration,amount,travel:{phase:0,stride:motion.get(name).mocap.stride,plants:[null,null]}};}
   Object.assign(tr,{x,z,a,at:now,moving,speed:s.speed||0});
  }
  if(!t)return null;const phase=clamp((now-t.at)/t.duration,0,1);
  if(phase>=1){st.transition=null;return null;}
  return {state:t,clip:t.name,phase,weight:t.amount*smooth(phase*4)*smooth((1-phase)*3)};
 }
 function blendRigPose(dst,src,w,rig,legs=1){
  for(let j=0;j<18;j++){
   const off=j*16,p=rig[j],a=p?pivot(dst,j,p):null,b=p?pivot(src,j,p):null,k=(j>=9&&j<=11||j>=15)?w*legs:w;
   for(let i=0;i<16;i++)dst[off+i]+=(src[off+i]-dst[off+i])*k;
   ortho(dst,off);if(p)setPivot(dst,j,a.map((v,i)=>v+(b[i]-v)*k),rig);
  }
 }
 function uprightUpperBody(mat,hand,m,mix=1,maxDegrees=15){
  const rig=modelPivots(m),H=pivot(mat,0,rig[0]),S=pivot(mat,2,rig[2]),pitch=Math.atan2(S[2]-H[2],Math.max(.001,S[1]-H[1])),lim=maxDegrees*Math.PI/180,delta=(clamp(pitch,-lim,lim)-pitch)*mix;
  if(Math.abs(delta)<.00001)return;
  const c=Math.cos(delta),s=Math.sin(delta);
  for(const j of [1,2,3,4,5,6,7,8,12,13,14]){const o=j*16;for(let k=0;k<4;k++){const a=o+k*4,origin=k===3?H:[0,0,0],y=mat[a+1]-origin[1],z=mat[a+2]-origin[2];mat[a+1]=c*y-s*z+origin[1];mat[a+2]=s*y+c*z+origin[2];}}
  const y=hand[1]-H[1],z=hand[2]-H[2];hand[1]=c*y-s*z+H[1];hand[2]=s*y+c*z+H[2];
 }
 function naturalArmSwing(mat,hand,m,st,travel,mix,clipName){
  const armClip=clipName==='walk'?'walk':'fastWalk',c=modelMotion(armClip,m,true)||motion.get('walk');if(!c||!c.mocap)return;
  // Actual unarmed walk-capture arm swing. Keep the current shoulders and source
  // segment lengths; lower-body contacts and authoritative travel are untouched.
  const am=st.armMat??=new Float32Array(288),ah=st.armHand??=new Float32Array(3);
  sample(armClip,travel.phase*c.duration,true,am,ah,0,m,armClip);
  const rig=modelPivots(m);
  for(const [h,k,f] of [[6,7,8],[12,13,14]]){
   const H=pivot(mat,h,rig[h]),K=pivot(mat,k,rig[k]),F=pivot(mat,f,rig[f]),A=pivot(am,h,rig[h]),B=pivot(am,k,rig[k]),C=pivot(am,f,rig[f]),l1=Math.hypot(...vsub(rig[k],rig[h])),l2=Math.hypot(...vsub(rig[f],rig[k]));
   const u=unit3(vadd(vmul(unit3(vsub(K,H)),1-mix),vmul(unit3(vsub(B,A)),mix))),v=unit3(vadd(vmul(unit3(vsub(F,K)),1-mix),vmul(unit3(vsub(C,B)),mix))),N=vadd(H,vmul(u,l1)),T=vadd(N,vmul(v,l2));
   fitAt(mat,h,H,vsub(K,H),vsub(N,H),rig);fitAt(mat,k,N,vsub(F,K),vsub(T,N),rig);
   const o=f*16;for(let i=0;i<12;i++)mat[o+i]+=(am[o+i]-mat[o+i])*mix;ortho(mat,o);setPivot(mat,f,T,rig);
   if(f===14)for(let i=0;i<3;i++)hand[i]+=T[i]-F[i];
  }
 }
 function restDisplayArms(mat,hand,shoulders){
  // Generic visual object-rest retarget: bring the carried mesh and the two
  // attached hands closer to the body while shoulders stay on the source
  // torso. Retain the existing relative hand pose and actual arm lengths.
  const rig=weightPivots,center=vmul(vadd(...shoulders),.5),mid=vmul(vadd(palmCenter(mat,8),palmCenter(mat,14)),.5),D=[center[0]-mid[0],0,center[2]-mid[2]],distance=Math.hypot(D[0],D[2]),shift=vmul(D,Math.min(.24,.105/(distance||1)));
  for(const [h,k,f,i] of [[6,7,8,0],[12,13,14,1]]){
   const H=shoulders[i],oldH=pivot(mat,h,rig[h]),oldK=pivot(mat,k,rig[k]),oldF=pivot(mat,f,rig[f]),target=vadd(oldF,shift),l1=Math.hypot(...vsub(rig[k],rig[h])),l2=Math.hypot(...vsub(rig[f],rig[k]));
   const delta=vsub(target,H),axis=unit3(delta),l=clamp(Math.hypot(...delta),Math.abs(l1-l2)+.002,l1+l2-.002),T=vadd(H,vmul(axis,l)),along=(l1*l1-l2*l2+l*l)/(2*l),bend=Math.sqrt(Math.max(0,l1*l1-along*along)),prior=vsub(oldK,H),pole=unit3(vsub(prior,vmul(axis,dot3(prior,axis)))),N=vadd(H,vadd(vmul(axis,along),vmul(pole,bend)));
   fitAt(mat,h,H,vsub(oldK,oldH),vsub(N,H),rig);fitAt(mat,k,N,vsub(oldF,oldK),vsub(T,N),rig);setPivot(mat,f,T,rig);
  }
  const p=palmCenter(mat,14);for(let i=0;i<3;i++)hand[i]=p[i];
 }
 function blendDisplayLegs(st,m,c,travel,where,mix,moving){
  const rig=modelPivots(m),gait=st.displayLegMat??=new Float32Array(288),gh=st.displayLegHand??=new Float32Array(3);
  sample(c.name,travel.phase*c.duration,true,gait,gh,0,m,c.name);
  // Only the already-recorded lower-body joints are layered over the existing
  // upper-body action. Keep the two original hip attachment points together.
  for(const [h,k,f] of [[9,10,11],[15,16,17]]){
   const delta=vsub(pivot(st.mat,h,rig[h]),pivot(gait,h,rig[h]));
   for(const j of [h,k,f]){
    const o=j*16,A=pivot(st.mat,j,rig[j]),B=vadd(pivot(gait,j,rig[j]),delta);
    for(let i=0;i<12;i++)st.mat[o+i]+=(gait[o+i]-st.mat[o+i])*mix;
    ortho(st.mat,o);setPivot(st.mat,j,A.map((v,i)=>v+(B[i]-v)*mix),rig);
   }
  }
  // Existing measured foot contact solver, no change to physical movement.
  const shift=capturedLegs(st.mat,m,c,travel,where,moving?null:{relaxPins:true});st.hand[1]-=shift;
 }
 function render(m,p,s,where){
  const g=gpu,{gl,A,U}=g,now=performance.now();let [name,value,loop]=choose(s);
  const gaitName=name.startsWith('carry')?name.slice(5).toLowerCase():name,walking=['walk','run','sneak'].includes(gaitName);
  // Only the two actual fitted-cabin render paths provide cabinFootLift. Never
  // replace a door/entry stage, restaurant chair, or driver pose.
  const passengerIdle=name==='carSeat'&&s.seated&&!s.driving&&s.action===0&&Number.isFinite(s.cabinFootLift)&&motion.has('passengerIdleCapture');if(passengerIdle){value=s.time;loop=true;}
  let st=actorStates.get(p);let diversity=st?.diversity??.25;
  if(!st&&/^ref-|^npc-|^police-/.test(m.name)){let seed=2166136261;for(const k of String(p.identity?.seed??p.wcV2Seed??p.seed??p.id??npcId(p)))seed=Math.imul(seed^k.charCodeAt(0),16777619)>>>0;diversity=(seed%997)/997;}
  // Distinct real standing capture for civilian NPCs, with a stable identity
  // offset. Wait for the original stop/recovery animation before selecting it.
  const waitingIdle=name==='idle'&&/^ref-[fm]/.test(m.name)&&diversity<.55&&motion.has('waitingCapture')&&(!st||st.name==='idle|waitingCapture'||st.name==='idle|idle'&&now-st.at>=1000);
  if(waitingIdle)value+=diversity*motion.get('waitingCapture').duration;
  const socialClip=s.chatSpeaking?'chatSpeakCapture':'chatListenCapture',clipName=passengerIdle?'passengerIdleCapture':waitingIdle?'waitingCapture':!s.carry&&gaitName==='phone'&&loop&&!(s.speed>.22)&&motion.has('phoneCapture')?'phoneCapture':!s.carry&&gaitName==='chat'&&!loop&&typeof s.chatSpeaking==='boolean'&&motion.has(socialClip)?socialClip:!s.carry&&gaitName==='wave'&&!loop&&motion.has('waveCapture')?'waveCapture':!s.carry&&gaitName==='dance_alt'&&motion.has('freestyleCapture')?'freestyleCapture':!s.carry&&gaitName==='dance'&&motion.has('twistCapture')?'twistCapture':!s.carry&&['jump','land'].includes(gaitName)&&motion.has(gaitName+'Capture')?gaitName+'Capture':walking&&motion.get('fastWalk')&&gaitName!=='sneak'?capturedLocomotionClip(s,st?.name?.split('|')[1]):gaitName,c=modelMotion(clipName,m,!s.carry||name.startsWith('carry')&&carryBodyClip(clipName)),key=name+'|'+clipName;
  if(!st){st={name:key,at:now,diversity,mat:new Float32Array(288),prev:new Float32Array(288),hand:new Float32Array(3),previousHand:new Float32Array(3)};sample(name,value,loop,st.mat,st.hand,s.carry,m,clipName);actorStates.set(p,st);}
  if(st.name!==key){st.fromPhone=st.name.endsWith('|phoneCapture');st.fromCapturedAction=st.name.endsWith('Capture');st.danceTravel=null;st.name=key;st.at=now;st.prev.set(st.mat);st.previousHand.set(st.hand);st.sampleAt=-Infinity;}
  // The actual car-entry/board transition has already finished when the
  // physical seat reserves a measured fitted cabin. A standing bone blend
  // at the lowered seated anchor can put the driver's head through the
  // original roof. Use the existing source seated pose on that first frame.
  const fittedCabin=Boolean(s.seated&&Number.isFinite(s.cabinFootLift));
  if(fittedCabin&&!st.fittedCabin){st.prev.fill(0);st.previousHand.set(st.hand);st.sampleAt=-Infinity;}
  st.fittedCabin=fittedCabin;
  const lowerMoving=name==='aim'&&s.speed>.22,lowerClip=lowerMoving?capturedLocomotionClip(s,st.displayLegClip):null;
  const trans=transitionPlan(st,s,where,now,gaitName,m),travel=locomotionPhase(st,s,where,now,lowerClip||clipName,m);const normalTarget=!!s.normalWalk&&!s.carry?1:0;if(st.normalTarget!==normalTarget){st.normalFrom=st.normalMix??normalTarget;st.normalAt=now;st.normalTarget=normalTarget;}const nt=clamp((now-st.normalAt)/180,0,1);st.normalMix=st.normalFrom+(normalTarget-st.normalFrom)*smooth(nt);travel.normalWalk=st.normalMix;if(walking)value=travel.phase*c.duration;
  if(trans)st.smoothUntil=now+240;if(st.fromCapturedAction&&(walking||gaitName==='idle')&&now-st.at<160)st.smoothUntil=st.at+240;const recovery=!!(c?.mocap&&now<(st.smoothUntil||0)&&(walking||gaitName==='idle')),continuity=recovery&&st.footHistory?{history:st.footHistory,now,speed:s.speed||0,relaxPins:!walking&&(!trans||trans.weight<.2)}:null;
  const capturedAction=!!c?.mocap?.action,capturedDance=!!c?.mocap?.dance,capturedGesture=!!c?.mocap?.gesture,capturedWaiting=!!c?.mocap?.idleVariant,capturedPhone=!!c?.mocap?.phone,actionRecovery=st.fromCapturedAction&&(walking||gaitName==='idle'),danceExit=st.fromCapturedAction&&['dance_alt','dance_macarena'].includes(gaitName),w=clamp((now-st.at)/(capturedPhone||st.fromPhone?280:capturedDance||capturedWaiting?240:c?.mocap?.social?220:capturedGesture?130:capturedAction?(st.fromCapturedAction?65:100):160),0,1),t=w*w*(3-2*w),captureBlend=!!(danceExit||c?.mocap&&(walking||trans||recovery||capturedAction||actionRecovery||capturedDance||capturedGesture||capturedWaiting||capturedPhone));
  // Prevent floating-point 30Hz boundary misses on the captured gesture and new rapid-footwork dance.
  if(!m.lod||now-(st.sampleAt??-Infinity)>=1000/30-((capturedGesture||capturedWaiting||capturedPhone||st.fromPhone&&w<1||clipName==='freestyleCapture')?.05:0)){
   sample(name,value,loop,st.mat,st.hand,s.carry,m,clipName);
   if(trans&&trans.weight>.0001){
    const tm=st.transitionMat??=new Float32Array(288),th=st.transitionHand??=new Float32Array(3);
    sample(name,trans.phase,false,tm,th,s.carry,m,trans.clip);
    // Keep source gait support timing while moving; layer the transition's
    // body anticipation and smaller measured leg adjustment over it.
    blendRigPose(st.mat,tm,trans.weight,modelPivots(m),walking?.38:1);for(let i=0;i<3;i++)st.hand[i]+=(th[i]-st.hand[i])*trans.weight;
   }
   if(captureBlend&&w<1&&st.prev[15]!==0){blendRigPose(st.mat,st.prev,1-t,modelPivots(m));for(let i=0;i<3;i++)st.hand[i]=st.previousHand[i]*(1-t)+st.hand[i]*t;}
   if(capturedDance||capturedGesture||capturedWaiting||capturedPhone){
    // The twist capture marks only low-speed stance portions; its real foot
    // pivots and lifted heel movement survive outside those captured contacts.
    const rig=modelPivots(m),leg=Math.hypot(...vsub(rig[10],rig[9]))+Math.hypot(...vsub(rig[11],rig[10]));
    // Blending different arm angles must not shrink the upper arm/forearm.
    // Re-project onto the original model's fixed segment lengths, retaining wrist roll.
    for(const [h,k,f] of [[6,7,8],[12,13,14]]){const H=pivot(st.mat,h,rig[h]),K=pivot(st.mat,k,rig[k]),F=pivot(st.mat,f,rig[f]),N=vadd(H,vmul(unit3(vsub(K,H)),Math.hypot(...vsub(rig[k],rig[h])))),T=vadd(N,vmul(unit3(vsub(F,K)),Math.hypot(...vsub(rig[f],rig[k]))));fitAt(st.mat,h,H,vsub(K,H),vsub(N,H),rig);fitAt(st.mat,k,N,vsub(F,K),vsub(T,N),rig);setPivot(st.mat,f,T,rig);if(f===14)for(let k=0;k<3;k++)st.hand[k]+=T[k]-F[k];}
    const phase=capturedGesture?clamp(value,0,1):phase01(value/c.duration),stride=c.mocap.stride*clamp(leg/.868,.7,1.3),tr=st.danceTravel??={phase,stride,plants:[null,null],model:m.name};
    if(tr.model!==m.name||!capturedWaiting&&!capturedPhone&&phase<tr.phase&&tr.phase-phase>.5){tr.plants=[null,null];tr.model=m.name;}tr.phase=phase;tr.stride=stride;
    const d=capturedLegs(st.mat,m,c,tr,where);st.hand[1]-=d;
    // Both feet may swivel while supporting the body. Align the lowest sole
    // to the actual ground, not the pelvis, retaining natural knee flexion.
    const [,,,,size]=where;const dy=clamp(-shoeMin(m.support,st.mat,1)+.003/(size[1]*m.scale),-.30,.30);
    for(let j=0;j<18;j++)st.mat[j*16+13]+=dy;st.hand[1]+=dy;
   }else if(capturedAction){
    // The actor's physical jump Y is already supplied by the game. Remove only
    // the local source sole elevation, leaving the full captured body motion.
    const [,,,,size]=where;const dy=clamp(-shoeMin(m.support,st.mat,1)+.003/(size[1]*m.scale),-.30,.30);
    for(let j=0;j<18;j++)st.mat[j*16+13]+=dy;st.hand[1]+=dy;
   }else if(c?.mocap&&walking){const d=capturedLegs(st.mat,m,c,travel,where,continuity);st.hand[1]-=d;}
   else if(trans?.clip==='stopMove'){const c0=motion.get(trans.clip),tr=trans.state.travel;tr.phase=trans.phase;const d=capturedLegs(st.mat,m,c0,tr,where,continuity);st.hand[1]-=d;}
   else if(recovery&&gaitName==='idle'){const tr=st.idleTravel??={phase:0,stride:c.mocap.stride,plants:[null,null]};const d=capturedLegs(st.mat,m,c,tr,where,continuity);st.hand[1]-=d;}
   else if(!m.nativeMotion&&!c?.mocap){if(['walk','run','sneak','idle'].includes(name))relaxedHands(st.mat);if(walking){const r=weightLegs(st.mat,travel.phase,travel.stride,gaitName==='run',1,travel,where,m);for(let z=0;z<3;z++)st.hand[z]+=r.shift[z];}}
   if(!s.carry&&name==='idle'&&!capturedWaiting){if(c?.mocap&&!c.mocap.heroNative&&!m.nativeMotion)relaxedHands(st.mat);uprightUpperBody(st.mat,st.hand,m,1,6);}
   if(st.normalMix>0&&!s.carry&&walking){uprightUpperBody(st.mat,st.hand,m,st.normalMix,11);if(!c?.mocap?.heroNative||clipName==='jog')naturalArmSwing(st.mat,st.hand,m,st,travel,st.normalMix,clipName);if(c?.mocap&&!c.mocap.heroNative&&!m.nativeMotion)relaxedHands(st.mat);}
   // A carried decorative object does not require the walking body to lean
   // differently. Keep the whole display rig and attachment moving together.
   if(name.startsWith('carry')&&c?.mocap?.heroNative)uprightUpperBody(st.mat,st.hand,m,1,walking?11:6);
   st.sampleAt=now;
  }
  if(!captureBlend&&w<1&&st.prev[15]!==0){for(let i=0;i<288;i++)st.mat[i]=st.prev[i]*(1-t)+st.mat[i]*t;for(let i=0;i<3;i++)st.hand[i]=st.previousHand[i]*(1-t)+st.hand[i]*t;}
  // The stationary upper-body pose still uses its original animation and
  // timing. Blend only the visual leg layer with measured movement.
  const lowerTarget=lowerMoving?1:0;
  if(st.displayLegTarget!==lowerTarget){st.displayLegFrom=st.displayLegMix??0;st.displayLegTarget=lowerTarget;st.displayLegAt=now;}
  st.displayLegMix=st.displayLegFrom+(lowerTarget-st.displayLegFrom)*smooth((now-st.displayLegAt)/120);
  if(lowerMoving)st.displayLegClip=lowerClip;
  if(name!=='aim'){st.displayLegMix=0;st.displayLegTarget=0;st.displayLegClip=null;}
  const lowerSource=st.displayLegMix>0&&modelMotion(st.displayLegClip,m,true);
  if(lowerSource?.mocap&&st.sampleAt===now)blendDisplayLegs(st,m,lowerSource,travel,where,st.displayLegMix,lowerMoving);
  m.captureLegLocomotion=lowerSource?st.displayLegClip:null;m.captureLegPhase=lowerSource?travel.phase:null;m.captureLegMix=st.displayLegMix;
  m.captureSourceClip=c?.mocap?.heroNative?c.assetName:null;m.captureLocomotion=walking?clipName:null;m.captureLocomotionPhase=walking?travel.phase:null;m.captureIdle=waitingIdle;m.capturePhone=capturedPhone; m.captureTransition=trans?{clip:trans.clip,phase:trans.phase,weight:trans.weight}:null;
  if(c?.mocap&&(walking||gaitName==='idle')){const [x,,z,a,size]=where,cos=Math.cos(a),sin=Math.sin(a),rig=modelPivots(m);st.footHistory={at:now,feet:[11,17].map(j=>{const p=pivot(st.mat,j,rig[j]),X=p[0]*size[0]*m.scale,Z=p[2]*size[2]*m.scale;return [x+cos*X+sin*Z,p[1]*size[1]*m.scale,z-sin*X+cos*Z];})};}else{st.footHistory=null;st.smoothUntil=0;}
  m.hand=Array.from(st.hand).map(v=>v*m.scale);
  // Blend the displayed prop on the same timeline as the pose.
  const target=name.startsWith('carry')?1:0;
  if(st.carryTarget!==target){st.carryFrom=st.carryMix??target;st.carryTarget=target;st.carryAt=now;}
  const ct=clamp((now-st.carryAt)/160,0,1);st.carryMix=st.carryFrom+(target-st.carryFrom)*ct*ct*(3-2*ct);
  m.carryMix=st.carryMix;m.grip=!!s.carry&&(name.startsWith('carry')||name==='aim'||name==='shoot'||name==='recoil')?1:0;
  const [x,y,z,a,size,tilt,roll]=where;
  const renderedY=worldY(y,m,s,lowerSource?'walk':name,st.mat,size,tilt,roll),geoOffset=typeof window!=='undefined'&&typeof window.wcV3GeoOffset==='function'?window.wcV3GeoOffset():0;
  m.wcPresentationLift=renderedY-y-(Number.isFinite(geoOffset)?geoOffset:0);
  gl.uniform4f(U.pose,x,renderedY,z,a);gl.uniform3fv(U.scale,size.map(v=>v*m.scale));gl.uniform3f(U.tint,1,1,1);gl.uniform2f(U.bend,tilt||0,roll||0);gl.uniform4f(U.character,0,0,0,0);gl.uniform4f(U.joints,0,0,0,0);gl.uniform4f(U.face,0,0,0,0);
  gl.uniform1f(g.on,1);gl.uniform1f(g.grip,m.grip);gl.uniformMatrix4fv(g.bones,false,st.mat);gl.uniform1i(g.tex,6);
  const attr=[g.uv,g.joint,g.weight];for(const k of attr)gl.enableVertexAttribArray(k);
  gl.disableVertexAttribArray(A.c);gl.disableVertexAttribArray(A.m);gl.vertexAttrib1f(A.m,0);
  try{for(const v of m.gpu.parts){
   gl.bindBuffer(gl.ARRAY_BUFFER,v.b);
   gl.vertexAttribPointer(A.p,3,gl.FLOAT,false,32,0);gl.vertexAttribPointer(A.n,3,gl.SHORT,true,32,12);
   gl.vertexAttribPointer(g.uv,2,gl.UNSIGNED_SHORT,true,32,18);gl.vertexAttribPointer(g.joint,4,gl.UNSIGNED_BYTE,false,32,22);gl.vertexAttribPointer(g.weight,4,gl.UNSIGNED_BYTE,true,32,26);
   gl.vertexAttrib3fv(A.c,v.color);gl.uniform1f(g.texOn,v.tex?.ready?1:0);gl.uniform1f(g.alpha,v.alpha?1:0);gl.uniform1f(g.skin,v.skin||0);gl.uniform2fv(g.expression,v.expression||[0,0]);
   // Only original high-resolution head/body/hair source parts use portrait detail.
   // Dedicated eye/eyelash surfaces, remote LODs, cutouts and the shadow geometry stay authoritative.
   if(g.detail&&!m.lod){const t=v.tex,detail=v.portrait&&t?.ready&&t.width>=128&&t.height>=128&&Number.isFinite(m.headTop);gl.uniform4f(g.detail,detail?m.headTop:0,detail?1/t.width:0,detail?1/t.height:0,detail?1:0);}
   if(v.tex?.ready){if(typeof wcBindSourceTexture==='function')wcBindSourceTexture(gl,6,v.tex.texture,gl.TEXTURE0);else{gl.activeTexture(gl.TEXTURE0+6);gl.bindTexture(gl.TEXTURE_2D,v.tex.texture);gl.activeTexture(gl.TEXTURE0);}}
   gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,v.i);gl.drawElements(gl.TRIANGLES,v.indices,gl.UNSIGNED_SHORT,0);
  }}finally{gl.uniform1f(g.on,0);gl.uniform1f(g.texOn,0);gl.uniform1f(g.alpha,0);gl.uniform1f(g.skin,0);gl.uniform1f(g.grip,0);gl.uniform2f(g.expression,0,0);if(g.detail&&!m.lod)gl.uniform4f(g.detail,0,0,0,0);for(const k of attr)gl.disableVertexAttribArray(k);gl.enableVertexAttribArray(A.c);gl.enableVertexAttribArray(A.m);}
 }
 return {choose,decode,modelMotion,model,lodModel,npcId,referenceModelId,render,beginFrame,coldRemaining,nativeMotion,applyNativeBasis,applyNativeRetarget,collectSupport,shoeLift,worldY,carryAngles,carryRotate,femaleEyes,FEMALE_EYE_CENTERS,weightLegs,footPath,relaxedHands,locomotionPhase,pivot,strideFor,modelPivots,captureStride,capturedLocomotionClip,contactAt,contactWeight,nativeMocap,capturedLegs,transitionPlan,blendRigPose};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=WCHumanV3;

