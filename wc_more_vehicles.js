// CC0 Mint source meshes: source diffuse samples, selected glass and paint, four independent wheel groups.
// Original source geometry remains through collision damage; unloaded and entry-animation can use existing compatibility meshes.
const wcMoreData={"black":[11667,2455,1282],"classic":[11108,3141,1335],"luxury":[11785,2548,1329],"sport":[11515,3347,1364],"hyper":[12145,3267,1316],"van":[12290,2705,1498],"sedan":[13234,3370,1250],"suv":[13289,4023,1488]};
const wcMoreSpecial={'coast-luxury':'luxury','coast-lambo':'sport','coast-bolide':'hyper'};
const wcMoreCache=new Map(),wcMoreWanted=new Map(),wcMoreFailures=new Map(),wcMoreMidSet=new Set(),wcMoreVariantCache=new WeakMap();
let wcMoreTick=0,wcMoreBusy=false,wcMoreActive='',wcMoreDamageBuilds=1,wcMoreDamageBytes=0,wcMoreDamageBusy=false;
const wcMoreDamageCache=new Map(),wcMoreDamageWanted=new Map();
function wcMoreVehicleDecode(raw,key,level){
 const d=new DataView(raw),count=wcMoreData[key][level==='near'?0:level==='mid'?1:2];
 if(d.byteLength!==count*3*14)throw Error('source vehicle size mismatch');
 const b=new Mesh();
 for(let i=0;i<d.byteLength;i+=14){
  const x=d.getInt16(i,true)*.001,y=d.getInt16(i+2,true)*.001,z=d.getInt16(i+4,true)*.001;
  if(Math.abs(x)>1.15||y<-.01||y>1.86||Math.abs(z)>2.18)throw Error('source vehicle bounds');
  b.v.push(x,y,z,d.getInt8(i+6)/127,d.getInt8(i+7)/127,d.getInt8(i+8)/127,d.getUint8(i+9)/255,d.getUint8(i+10)/255,d.getUint8(i+11)/255,d.getUint16(i+12,true)*.01);
 }
 // The source files describe exterior geometry. Retain the game's seat/dash interiors.
 if(level==='tiny'){
  // Source exterior retains all four glass groups, paint and wheels. Distant
  // occupants remain behind those original windows; a compact cabin floor
  // prevents transparent sight through the entire chassis.
  b.box(0,.39,-.10,1.42,.09,1.90,[.075,.08,.09]);
  const seat=key==='van'||key==='suv'?.72:.51;
  for(const x of [-.35,.35]){b.box(x,seat,-.05,.46,.12,.43,[.15,.16,.17]);b.box(x,seat+.16,-.28,.45,.32,.11,[.15,.16,.17]);}
 }else if(key==='sport'||key==='hyper'){
  const carbon=[.065,.075,.09];
  b.box(0,.35,-.10,1.28,.07,1.30,carbon);
  for(const x of [-.31,.31]){
   b.box(x,.43,-.10,.47,.12,.48,carbon);b.ell(x,.57,-.15,.22,.06,.24,[.19,.20,.21],8,4);
   b.box(x,.51,-.32,.46,.38,.11,carbon);b.ell(x,.87,-.36,.13,.09,.07,carbon,8,4);
  }
  b.box(0,.56,.43,1.24,.15,.24,carbon);b.ell(.30,.76,.42,.15,.15,.028,carbon,10,5);
 }else wcCabinDetail(b,key==='van'||key==='suv',key==='van'||key==='suv'?1.02:key==='luxury'?.84:.73,key==='van'||key==='suv'?1.84:key==='luxury'?1.49:1.32,-1.3);
 const model=wcVehicleUpload(b);model.wcMoreKey=key;model.wcMoreLevel=level;model.wcMoreExteriorVertices=count*3;return model;
}
// Purely visual directional deformation of the original source vertices. The
// underlying fictional game collision, vehicle health, and mesh-based hit
// checks keep their existing APIs. No model switch after a normal crash.
function wcMoreDamageState(c){
 const old=damageLevels(c),p=Array.isArray(c.panelDamage)?c.panelDamage:old.map(v=>v*10);
 const levels=Array.from({length:4},(_,i)=>Math.max(0,Math.min(6,Math.round((Number(p[i])||0)/5))));
 return {levels,flat:(c.cc97Tires||0)&15,burn:c.cc93Wreck===2};
}
function wcMoreBuildDamage(base,state){
 const {levels,flat,burn}=state,original=base.cc99Vertices,ext=base.wcMoreExteriorVertices*10;
 if(!original||!ext)return base;
 const key=base.wcMoreKey,hood=key==='suv'||key==='van'?1.02:key==='luxury'?.84:.74;
 const b=new Mesh();b.v=Array.from(original);const v=b.v;
 const sm=(a,z,x)=>{const u=Math.max(0,Math.min(1,(x-a)/(z-a)));return u*u*(3-2*u);};
 // Shared position-based displacement keeps seams coincident between original
 // body, trim and pane triangles. Body zones: nose, tail, left, right.
 for(let i=0;i<v.length;i+=10){
  const x=original[i],y=original[i+1],z=original[i+2],tag=original[i+9];
  let X=x,Y=y,Z=z,bruise=0;
  if(i<ext&&tag<99){
   for(const sign of [1,-1]){
    const d=levels[sign>0?0:1]/6;if(!d)continue;const e=z*sign;
    const end=sm(1.02,2.13,e),tip=sm(1.45,2.13,e),upper=1-sm(hood+.20,hood+.68,y),lip=sm(.28,.65,y);
    // Progressive crumple: the original panel folds and compresses locally,
    // with an uneven metal crease instead of uniformly shrinking the model.
    const ridge=.68+.32*Math.sin((x+.08*sign)*8.4+e*5.2);
    Z-=sign*d*(.53*tip+.13*end*(1-tip))*(.82+.18*upper);
    Y+=d*end*upper*lip*(.06+.18*tip*ridge)-d*tip*(1-lip)*.08;
    X-=x*d*tip*.09;
    bruise=Math.max(bruise,d*end*.8);
   }
   for(const sign of [-1,1]){
    const d=levels[sign<0?2:3]/6;if(!d)continue;
    const side=sm(.50,1.04,x*sign),along=1-sm(.50,1.50,Math.abs(z)),height=sm(.19,.44,y)*(1-.65*sm(hood+.13,hood+.59,y));
    const local=side*along*height,fold=.66+.34*Math.cos(z*7.7+y*5.3);
    X-=sign*d*local*(.32+.14*fold);
    Y+=d*local*.085*Math.sin(z*12.4+y*4.2);
    Z+=d*local*.055*Math.sin(y*9.5+z*3.);
    bruise=Math.max(bruise,d*local);
   }
   // Source material assignments never change; localized scraped paint keeps
   // the original color visible instead of swapping the entire car texture.
   if(tag>2.5&&tag<3.5&&bruise>.05){const wear=.69+.31*Math.sin(x*27+z*19+y*13);for(let k=6;k<=8;k++)v[i+k]*=1-.28*bruise*wear;}
   if(tag>4.5&&tag<5.5&&bruise>.45){for(let k=6;k<=8;k++)v[i+k]*=1-.78*bruise;}
  }else if(i<ext&&tag>=99){
   const rear=tag>=199,index=(x<0?0:2)+(rear?0:1),tire=(tag-(rear?200:100))>35;
   if(tire&&(flat&(1<<index))){
    const hubZ=rear?-1.34:1.34,dy=y-.355,dz=z-hubZ,r=Math.hypot(dy,dz);
    // Preserve original rim and hub; collapse only the tire envelope.
    const collapse=sm(.19,.36,r)*.37;Y=.355+dy*(1-collapse);Z=hubZ+dz*(1-collapse);bruise=1;
   }
  }
  v[i]=X;v[i+1]=Math.max(.001,Y);v[i+2]=Z;
  if(burn){const soot=.12+.13*(.5+.5*Math.sin(x*15+z*9+y*22));for(let k=6;k<=8;k++)v[i+k]*=soot;}
 }
 // Keep authored smooth normals on untouched triangles. For damaged metal,
 // blend with the deformed source face normal to catch real creases in light.
 for(let i=0;i<ext;i+=30){
  let moved=0;for(let j of [0,10,20])moved=Math.max(moved,Math.hypot(v[i+j]-original[i+j],v[i+j+1]-original[i+j+1],v[i+j+2]-original[i+j+2]));
  if(moved<.006)continue;
  const ax=v[i+10]-v[i],ay=v[i+11]-v[i+1],az=v[i+12]-v[i+2],bx=v[i+20]-v[i],by=v[i+21]-v[i+1],bz=v[i+22]-v[i+2];
  let nx=ay*bz-az*by,ny=az*bx-ax*bz,nz=ax*by-ay*bx,L=Math.hypot(nx,ny,nz);if(L<1e-8)continue;
  nx/=L;ny/=L;nz/=L;const avgX=original[i+3]+original[i+13]+original[i+23],avgY=original[i+4]+original[i+14]+original[i+24],avgZ=original[i+5]+original[i+15]+original[i+25];
  if(nx*avgX+ny*avgY+nz*avgZ<0){nx=-nx;ny=-ny;nz=-nz;}
  const f=.28+.58*sm(.015,.18,moved);
  for(const j of [0,10,20]){const k=i+j+3,xx=original[k]*(1-f)+nx*f,yy=original[k+1]*(1-f)+ny*f,zz=original[k+2]*(1-f)+nz*f,n=Math.hypot(xx,yy,zz)||1;v[k]=xx/n;v[k+1]=yy/n;v[k+2]=zz/n;}
 }
 const m=wcVehicleUpload(b);m.wcMoreKey=base.wcMoreKey;m.wcMoreLevel=base.wcMoreLevel;m.wcMoreExteriorVertices=base.wcMoreExteriorVertices;m.wcMoreDamaged=true;m.wcMoreGlassDamage=state.burn?[1,1,1,1]:state.levels.map(v=>v/6);
 return m;
}
function wcMoreEvictDamage(){
 for(const [key,e] of wcMoreDamageCache){
  if(wcMoreDamageCache.size<=12&&wcMoreDamageBytes<=24000000)break;
  if(e.frame>=wcMoreTick-2)continue;
  const m=e.model;if(bound===m||bound===m.wcGlass)bound=null;gl.deleteBuffer(m.b);if(m.wcGlass)gl.deleteBuffer(m.wcGlass.b);
  wcMoreDamageBytes-=e.bytes;wcMoreDamageCache.delete(key);
 }
}
function wcMoreDamageKey(base,state){return [base.wcMoreKey,base.wcMoreLevel,state.levels.join(''),state.flat,state.burn?1:0].join(':');}
function wcMoreDamageHit(key){
 const hit=wcMoreDamageCache.get(key);
 if(hit){hit.frame=wcMoreTick;wcMoreDamageCache.delete(key);wcMoreDamageCache.set(key,hit);return hit.model;}return null;
}
function wcMoreDamageStore(base,state,key){
 if(wcMoreDamageCache.has(key))return wcMoreDamageHit(key);
 const model=wcMoreBuildDamage(base,state),bytes=model.cc99Vertices.byteLength*2;
 wcMoreDamageCache.set(key,{model,bytes,frame:wcMoreTick});wcMoreDamageBytes+=bytes;wcMoreEvictDamage();return model;
}
function wcMoreDamagePump(){
 if(wcMoreDamageBusy)return;
 let next=null;
 for(const [key,r] of wcMoreDamageWanted){
  if(wcMoreDamageCache.has(key)||wcMoreTick-r.frame>90){wcMoreDamageWanted.delete(key);continue;}
  if(!next||r.priority>next.priority)next={...r,key};
 }
 if(!next)return;
 wcMoreDamageWanted.delete(next.key);wcMoreDamageBusy=true;
 const build=()=>{try{if(wcMoreTick-next.frame<=90)wcMoreDamageStore(next.base,next.state,next.key);}catch(e){console.warn('Source damage cache:',e.message);}finally{wcMoreDamageBusy=false;}};
 // Large source meshes are never rebuilt synchronously in a render call.
 // While the richer mesh builds, the already compact damaged original is used.
 if(typeof requestIdleCallback==='function')requestIdleCallback(build,{timeout:350});
 else if(typeof setTimeout==='function')setTimeout(build,0);
 else wcMoreDamageBusy=false; // headless test harness has no scheduler
}
function wcMoreDamageModel(c,base){
 if(!base)return null;
 const state=wcMoreDamageState(c);
 if(!state.levels.some(Boolean)&&!state.flat&&!state.burn)return base;
 const key=wcMoreDamageKey(base,state),hit=wcMoreDamageHit(key);if(hit)return hit;
 if(base.wcMoreLevel==='tiny'){
  // Small source body can respond immediately, once per frame.
  if(wcMoreDamageBuilds<=0)return base;
  wcMoreDamageBuilds--;return wcMoreDamageStore(base,state,key);
 }
 if(quality>=2&&fps>=28&&(wcMoreDamageWanted.size<6||wcMoreDamageWanted.has(key))){
  wcMoreDamageWanted.set(key,{base,state,frame:wcMoreTick,priority:c===car?3:base.wcMoreLevel==='near'?2:1});
  wcMoreDamagePump();
 }
 const compact=wcMoreCache.get(base.wcMoreKey+'-tiny')?.model;
 if(compact)return wcMoreDamageModel(c,compact);
 return base; // no old body, even if source asset warming is incomplete
}
function wcMoreSourceKey(c){
 const own=c.ownedId||'',kind=c.kind?1:0,id=c.mpId??c.id??'',signature=own+'|'+kind+'|'+id;
 const old=wcMoreVariantCache.get(c);if(old&&old.signature===signature)return old.key;
 let key=wcMoreSpecial[own]||null;
 if(!key){
  if(own==='midnight')key='black';else if(own==='harbor')key='classic';
  else if(!own){
   // Stable network identity (not frame, location, color) yields consistent vehicle shapes.
   let h=2166136261;for(const ch of String(id))h=Math.imul(h^ch.charCodeAt(0),16777619)>>>0;
   if(id!=='') key=kind?(h%4===0?'van':'suv'):'sedan';
   else if(Array.isArray(c.t)){
    const colHash=c.t.reduce((v,ch,i)=>Math.imul(v^Math.round(ch*255+i*41),16777619)>>>0,2166136261);
    // Dark-source black paint is kept dark: tinting its original black
    // trim bright red produces discontinuous patches. White-source sedan
    // accepts colorful paint; the original blue sedan is used for blue.
    const [r,g,b]=c.t;
    key=kind?(colHash%4===0?'van':'suv'):(Math.max(...c.t)<.35?'black':b>r*1.3?'classic':r>.65&&g>.45&&b<.30&&colHash%4===0?'luxury':'sedan');
   }else if(kind)key='suv';
   else key='sedan';
  }
 }
 if(!key)key=kind?'suv':'sedan';wcMoreVariantCache.set(c,{signature,key});return key;
}
function wcMoreEvict(){
 // Models are only removed between rendered frames and never while recently in use.
 if(wcMoreCache.size<=16)return;
 for(const [id,v] of wcMoreCache){
  if(wcMoreCache.size<=16)break;
  if(id.endsWith('-tiny')||v.frame>=wcMoreTick-2)continue;
  const m=v.model;if(bound===m||bound===m.wcGlass)bound=null;
  gl.deleteBuffer(m.b);if(m.wcGlass)gl.deleteBuffer(m.wcGlass.b);wcMoreCache.delete(id);
 }
}
function wcMorePump(){
 if(wcMoreBusy)return;
 let next=null;
 for(const [id,v] of wcMoreWanted){
  if(wcMoreCache.has(id)||wcMoreTick-v.frame>90){wcMoreWanted.delete(id);continue;}
  if(!next||v.priority>next.priority)next={id,...v};
 }
 if(!next)return;
 wcMoreWanted.delete(next.id);wcMoreBusy=true;wcMoreActive=next.id;
 fetch('/assets/wc-morecar-'+next.key+'-'+next.level+'-v1.bin').then(r=>{
  if(!r.ok)throw Error('source car HTTP '+r.status);return r.arrayBuffer();
 }).then(data=>{
  // Do not decode multiple source buffers on a single render frame.
  return new Promise((ok,fail)=>{
   const decode=()=>{try{wcMoreCache.set(next.id,{model:wcMoreVehicleDecode(data,next.key,next.level),frame:wcMoreTick});ok();}catch(e){fail(e);}};
   if(typeof requestIdleCallback==='function')requestIdleCallback(decode,{timeout:500});else setTimeout(decode,0);
  });
 }).catch(e=>{wcMoreFailures.set(next.id,wcMoreTick+1800);console.warn('Vehicle source fallback:',e.message);}).finally(()=>{wcMoreBusy=false;wcMoreActive='';});
}
function wcMoreGet(key,level,priority){
 const id=key+'-'+level,v=wcMoreCache.get(id);
 if(v){v.frame=wcMoreTick;wcMoreCache.delete(id);wcMoreCache.set(id,v);return v.model;}
 if(wcMoreActive===id||(wcMoreFailures.get(id)||0)>wcMoreTick)return null;
 if(wcMoreWanted.size<16||wcMoreWanted.has(id))wcMoreWanted.set(id,{key,level,priority,frame:wcMoreTick});
 return null;
}
function wcMoreVehicleFrame(){
 wcMoreTick++;wcMoreDamageBuilds=1;wcMoreMidSet.clear();wcMoreEvict();wcMoreEvictDamage();wcMoreDamagePump();
 // A handful of compact source bodies should be available before high-detail uploads.
 if(typeof scene!=='undefined'&&scene==='play')for(const k of ['sedan','suv','black','classic','van'])wcMoreGet(k,'tiny',6);
 wcMorePump();
}
function wcMoreVehicleModel(c){
 if(!c||!Array.isArray(wcOriginalEye)||vehicleEntry?.c===c||roomAt||c.geoOwned==='flyer'||c.geoOwned==='tank')return null;
 const key=wcMoreSourceKey(c);if(!key)return null;
 const d=Math.hypot(c.x-wcOriginalEye[0],c.z-wcOriginalEye[2]),high=quality>=3,own=c===car;
 const near=d<=(high?29:19),nearCap=high&&fps>=30?2:1,midCap=high&&fps>=35?4:2;
 const maxRange=high?190:quality===2?190:165;
 if(d>maxRange&&!own)return null;
 const compact=wcMoreGet(key,'tiny',own?8:6);
 // Low graphics and poor frame pacing select shared original silhouettes instead
 // of the old procedural bodies. Nearest and player retain their normal tiers.
 if(quality<2&&!own||fps<25&&!own||d>(high?65:40)&&!own)return wcMoreDamageModel(c,compact);
 if(near&&(own||wcRefCarNear.has(c)||wcRefCarNear.size<nearCap)){
  const m=wcMoreGet(key,'near',own?5:3);
  if(m){wcRefCarNear.add(c);return wcMoreDamageModel(c,m);}
 }
 if(fps<25&&!own)return wcMoreDamageModel(c,compact);
 if(!own&&!wcMoreMidSet.has(c)&&wcMoreMidSet.size>=midCap)return wcMoreDamageModel(c,compact);
 const m=wcMoreGet(key,'mid',own?4:near?2:1);
 if(m){wcMoreMidSet.add(c);return wcMoreDamageModel(c,m);}
 return wcMoreDamageModel(c,compact);
}
