// CC0 Mint source meshes: source diffuse samples, selected glass and paint, four independent wheel groups.
// Original source geometry remains through collision damage; unloaded and entry-animation can use existing compatibility meshes.
const wcMoreData={"black":[11667,2455,1282],"classic":[11108,3141,1335],"luxury":[11785,2548,1329],"sport":[11515,3347,1364],"hyper":[12145,3267,1316],"van":[12290,2705,1498],"sedan":[13234,3370,1250],"suv":[13289,4023,1488]};
const wcMoreSpecial={'coast-luxury':'luxury','coast-lambo':'sport','coast-bolide':'hyper'};
const wcMoreCache=new Map(),wcMoreWanted=new Map(),wcMoreFailures=new Map(),wcMoreMidSet=new Set(),wcMoreVariantCache=new WeakMap();
let wcMoreTick=0,wcMoreBusy=false,wcMoreActive='',wcMoreDamageBuilds=1,wcMoreDamageBytes=0,wcMoreDamageBusy=false;
const wcMoreDamageCache=new Map(),wcMoreDamageWanted=new Map(),wcMoreLastDamage=new WeakMap();
let wcMoreDamageActive=null; // one active worker/idle job retains its source UV atlas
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
 const old=damageLevels(c),p=Array.isArray(c.panelDamage)?c.panelDamage:old.map(v=>v*20);
 // Calibrated against the real existing impact damage curve: one fast
 // crash bends the source metal substantially, two major crashes can reach
 // full crumple. The underlying 0..100 vehicle health and network remain unchanged.
 const thresholds=[2,5,11,18,30,55];
 const levels=Array.from({length:4},(_,i)=>thresholds.reduce((n,t)=>n+(Math.max(0,Number(p[i])||0)>=t?1:0),0));
 return {levels,flat:(c.cc97Tires||0)&15,burn:c.cc93Wreck===2};
}
// DOM/GPU independent; this same routine runs in a worker for detailed cars.
// The source texture path retains its UV values, including all glazing seams.
function wcMoreDeform(original,ext,key,state,textured){
 const {levels,flat,burn}=state,hood=key==='suv'||key==='van'?1.02:key==='luxury'?.84:.74;
 const v=new Float32Array(original),front=levels[0]/6,rear=levels[1]/6,left=levels[2]/6,right=levels[3]/6;
 const sm=(a,z,x)=>{const u=Math.max(0,Math.min(1,(x-a)/(z-a)));return u*u*(3-2*u);};
 const bias=(right-left)*.13;
 // Deflated rubber has a folded/bulging sidewall rather than a uniformly
 // shrunken tread floating above the ground. Keep original shared rim seam
 // vertices anchored: they must still meet the rigid wheel after deformation.
 const rimSeams=flat?new Set():null,wheelWidth=flat?[0,0,0,0]:null,rigidKnown=flat?[false,false,false,false]:null;
 if(flat)for(let i=0;i<ext;i+=10){
  const tag=original[i+9];if(tag<99)continue;
  const x=original[i],back=tag>=199,index=(x<0?0:2)+(back?0:1);
  if(!(flat&(1<<index)))continue;
  wheelWidth[index]=Math.max(wheelWidth[index],Math.abs(x));
  if(tag-(back?200:100)<=35){rigidKnown[index]=true;rimSeams.add(index+':'+x+':'+original[i+1]+':'+original[i+2]);}
 }
 for(let i=0;i<v.length;i+=10){
  const x=original[i],y=original[i+1],z=original[i+2],tag=original[i+9];
  let X=x,Y=y,Z=z,bruise=0;
  if(i<ext&&tag<99){
   const sign=z>=0?1:-1,d=z>=0?front:rear,e=Math.abs(z);
   if(d&&e>.85){
    const end=sm(.85,2.13,e),tip=sm(1.05,2.13,e),
      upper=1-sm(hood+.18,hood+.74,y),lip=sm(.20,.64,y);
    const corner=1+bias*x*sign,crease=.55+.45*Math.sin((x+.08*sign)*7.4+e*5.2);
    // Continuous crush field: broad nose/rear compression, localized hood
    // buckling, bumper sag. No disconnected material triangles or mesh swap.
    Z-=sign*d*(sign>0?.68:.61)*tip*corner*(.84+.16*upper);
    Y+=d*end*upper*lip*(.06+.22*tip*crease)-d*tip*(1-lip)*.12;
    X-=x*d*tip*.10;
    bruise=Math.max(bruise,d*end*.87);
   }
   const sideSign=x<0?-1:1,sd=x<0?left:right;
   if(sd&&Math.abs(x)>.45){
    const side=sm(.45,1.04,Math.abs(x)),along=1-sm(.45,1.62,Math.abs(z)),
      height=sm(.18,.44,y)*(1-.70*sm(hood+.12,hood+.60,y));
    const local=side*along*height,fold=.66+.34*Math.cos(z*7.7+y*5.3);
    X-=sideSign*sd*local*(.37+.14*fold);
    Y+=sd*local*.085*Math.sin(z*12.4+y*4.2);
    Z+=sd*local*.045*Math.sin(y*9.5+z*3.);
    bruise=Math.max(bruise,sd*local);
   }
   if(textured&&original[i+8]<0){
    // UV.xy encode the actual source texture, never scale those coordinates.
    if(bruise>.05){const wear=.69+.31*Math.sin(x*27+z*19+y*13);v[i+8]=-Math.max(.55,Math.abs(original[i+8])*(1-.28*bruise*wear));}
   }else{
    if(tag>2.5&&tag<3.5&&bruise>.05){const wear=.69+.31*Math.sin(x*27+z*19+y*13);const f=1-.28*bruise*wear;v[i+6]*=f;v[i+7]*=f;v[i+8]*=f;}
    if(tag>4.5&&tag<5.5&&bruise>.45){const f=1-.78*bruise;v[i+6]*=f;v[i+7]*=f;v[i+8]*=f;}
   }
  }else if(i<ext&&tag>=99){
   const back=tag>=199,index=(x<0?0:2)+(back?0:1),tire=(tag-(back?200:100))>35;
   if(tire&&(flat&(1<<index))){
    const hubZ=back?-1.34:1.34,dy=y-.355,dz=z-hubZ,r=Math.sqrt(dy*dy+dz*dz);
    if(r>.001&&!rimSeams.has(index+':'+x+':'+y+':'+z)){
     // Preserve the outer tread/contact envelope at every spin angle.
     // The sidewall folds/bulges sideways with a
     // bounded extra width; the rigid rim/axle/body stay exactly in place.
     // A few old compact meshes label every wheel vertex as rubber.
     // Without a distinct rigid tag, leave their entire inner ring untouched
     // and only bulge the outer sidewall band; no speculative rim deformation.
     const bulge=.063*(rigidKnown[index]?sm(.14,.20,r)*(1-sm(.31,.345,r)):sm(.30,.315,r)*(1-sm(.33,.345,r)));
     X=(x<0?-1:1)*Math.min(Math.abs(x)+bulge,wheelWidth[index]+.035);
    }
   }
  }
  v[i]=X;v[i+1]=Y===y?Y:Math.max(.001,Y);v[i+2]=Z;
  if(burn){
   if(i<ext&&textured&&original[i+8]<0){v[i+8]=-Math.max(.55,Math.abs(v[i+8])*.6);}
   else{const soot=.12+.13*(.5+.5*Math.sin(x*15+z*9+y*22));v[i+6]*=soot;v[i+7]*=soot;v[i+8]*=soot;}
  }
 }
 // Keep authored smooth normals on untouched triangles. The strongest folds
 // contribute gradually to lighting rather than turning the car low-poly.
 for(let i=0;i<ext;i+=30){
  let moved=0;for(let j=0;j<30;j+=10){const dx=v[i+j]-original[i+j],dy=v[i+j+1]-original[i+j+1],dz=v[i+j+2]-original[i+j+2];moved=Math.max(moved,dx*dx+dy*dy+dz*dz);}
  if(moved<.000036)continue;moved=Math.sqrt(moved);
  const ax=v[i+10]-v[i],ay=v[i+11]-v[i+1],az=v[i+12]-v[i+2],bx=v[i+20]-v[i],by=v[i+21]-v[i+1],bz=v[i+22]-v[i+2];
  let nx=ay*bz-az*by,ny=az*bx-ax*bz,nz=ax*by-ay*bx,L=Math.sqrt(nx*nx+ny*ny+nz*nz);if(L<1e-8)continue;
  nx/=L;ny/=L;nz/=L;const avgX=original[i+3]+original[i+13]+original[i+23],avgY=original[i+4]+original[i+14]+original[i+24],avgZ=original[i+5]+original[i+15]+original[i+25];
  if(nx*avgX+ny*avgY+nz*avgZ<0){nx=-nx;ny=-ny;nz=-nz;}
  const f=.17+.37*sm(.015,.23,moved);
  for(let j=0;j<30;j+=10){const k=i+j+3,xx=original[k]*(1-f)+nx*f,yy=original[k+1]*(1-f)+ny*f,zz=original[k+2]*(1-f)+nz*f,n=Math.sqrt(xx*xx+yy*yy+zz*zz)||1;v[k]=xx/n;v[k+1]=yy/n;v[k+2]=zz/n;}
 }
 return v;
}
function wcMoreUploadDamage(base,state,v){
 const b=new Mesh();b.v=v;const m=wcVehicleUpload(b);
 m.wcMoreKey=base.wcMoreKey;m.wcMoreLevel=base.wcMoreLevel;m.wcMoreExteriorVertices=base.wcMoreExteriorVertices;m.wcMoreDamaged=true;
 m.wcMoreGlassDamage=state.burn?[1,1,1,1]:state.levels.map(v=>v/6);
 // The lamp anchors follow the actual cached mesh's damage, even while a
 // newer collision's detailed geometry is still being generated.
 if(state.levels.some(Boolean)){m.wcMoreLampLevels=state.levels.slice();m.wcMoreLampMarkers=new Map();}
 if(typeof wcMoreCopySourceTexture==='function')wcMoreCopySourceTexture(base,m);
 return m;
}
function wcMoreDamageLampPoint(model,x,y,z){
 const levels=model?.wcMoreLampLevels,cache=model?.wcMoreLampMarkers;
 if(!levels||!cache)return null; // pristine, flat-only, burn-only, legacy
 const id=x+':'+y+':'+z,hit=cache.get(id);if(hit)return hit;
 // Evaluate the same original source deformation field used by the mesh at
 // this local marker. Three coincident marker vertices are not uploaded or
 // drawn; the degenerate normal-rebuild step safely skips them.
 const seed=new Float32Array(30);
 for(let i=0;i<30;i+=10){seed[i]=x;seed[i+1]=y;seed[i+2]=z;seed[i+4]=1;}
 const q=wcMoreDeform(seed,seed.length,model.wcMoreKey,{levels,flat:0,burn:false},false),point=[q[0],q[1],q[2]];
 // Current lamps use ten possible markers; cap independently of caller.
 if(cache.size<12)cache.set(id,point);
 return point;
}
function wcMoreBuildDamage(base,state){
 const original=base.cc99Vertices,ext=base.wcMoreExteriorVertices*10;
 if(!original||!ext)return base;
 return wcMoreUploadDamage(base,state,wcMoreDeform(original,ext,base.wcMoreKey,state,!!base.wcSourceTexture));
}
let wcMoreDamageWorker=null,wcMoreDamageWorkerDisabled=false;
function wcMoreGetDamageWorker(){
 if(wcMoreDamageWorkerDisabled||typeof Worker!=='function'||typeof Blob!=='function'||typeof URL==='undefined')return null;
 if(wcMoreDamageWorker)return wcMoreDamageWorker;
 let url;
 try{
  url=URL.createObjectURL(new Blob([wcMoreDeform.toString()+"\nself.onmessage=e=>{const d=e.data;try{const v=wcMoreDeform(new Float32Array(d.raw),d.ext,d.key,d.state,d.textured);self.postMessage({raw:v.buffer},[v.buffer]);}catch(err){self.postMessage({error:String(err)});}};"],{type:'text/javascript'}));
  wcMoreDamageWorker=new Worker(url);return wcMoreDamageWorker;
 }catch(e){wcMoreDamageWorkerDisabled=true;return null;}
 finally{if(url)URL.revokeObjectURL(url);}
}
function wcMoreEvictDamage(){
 for(const [key,e] of wcMoreDamageCache){
  if(wcMoreDamageCache.size<=12&&wcMoreDamageBytes<=24000000)break;
  if(e.frame>=wcMoreTick-2)continue;
  const m=e.model;if(bound===m||bound===m.wcGlass)bound=null;gl.deleteBuffer(m.b);if(m.wcGlass)gl.deleteBuffer(m.wcGlass.b);
  wcMoreDamageBytes-=e.bytes;wcMoreDamageCache.delete(key);
 }
}
function wcMoreDamageKey(base,state){return [base.wcMoreKey,base.wcMoreLevel,base.wcSourceTexture?'uv':'legacy',state.levels.join(''),state.flat,state.burn?1:0].join(':');}
function wcMoreDamageHit(key){
 const hit=wcMoreDamageCache.get(key);
 if(hit){
  const m=hit.model;
  // Never draw UV vertices with an expired atlas (the shared texture unit may
  // hold a different model's texture). Recover without a stale GPU buffer.
  if(m.wcSourceTexture&&!m.wcSourceTexture.texture){if(bound===m||bound===m.wcGlass)bound=null;gl.deleteBuffer(m.b);if(m.wcGlass)gl.deleteBuffer(m.wcGlass.b);wcMoreDamageBytes-=hit.bytes;wcMoreDamageCache.delete(key);return null;}
  hit.frame=wcMoreTick;wcMoreDamageCache.delete(key);wcMoreDamageCache.set(key,hit);return m;
 }return null;
}
function wcMoreDamageStore(base,state,key,vertices=null){
 const hit=wcMoreDamageHit(key);if(hit)return hit;
 const model=vertices?wcMoreUploadDamage(base,state,vertices):wcMoreBuildDamage(base,state),bytes=model.cc99Vertices.byteLength*2;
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
 wcMoreDamageWanted.delete(next.key);wcMoreDamageBusy=true;wcMoreDamageActive=next;
 const clear=()=>{wcMoreDamageBusy=false;wcMoreDamageActive=null;};
 const valid=()=>wcMoreTick-next.frame<=90&&(!next.base.wcSourceTexture||!!next.base.wcSourceTexture.texture);
 const build=()=>{try{if(valid())wcMoreDamageStore(next.base,next.state,next.key);}catch(e){console.warn('Source damage cache:',e.message);}finally{clear();}};
 const fallback=()=>{if(typeof requestIdleCallback==='function')requestIdleCallback(build,{timeout:350});else if(typeof setTimeout==='function')setTimeout(build,0);else clear();};
 const worker=wcMoreGetDamageWorker();
 if(!worker){fallback();return;}
 // Copy the original CPU array before transfer; never detach the source.
 let done=false,timer=null;
 const finish=(failed,data)=>{if(done)return;done=true;if(timer!==null)clearTimeout(timer);worker.onmessage=null;worker.onerror=null;
  if(failed){wcMoreDamageWorkerDisabled=true;worker.terminate();wcMoreDamageWorker=null;fallback();return;}
  try{if(valid())wcMoreDamageStore(next.base,next.state,next.key,new Float32Array(data));}
  catch(e){console.warn('Source damage upload:',e.message);}finally{clear();}
 };
 worker.onmessage=e=>finish(!e.data.raw,e.data.raw);
 worker.onerror=()=>finish(true,null);
 if(typeof setTimeout==='function')timer=setTimeout(()=>finish(true,null),3500);
 try{const raw=next.base.cc99Vertices.slice().buffer;worker.postMessage({raw,ext:next.base.wcMoreExteriorVertices*10,key:next.base.wcMoreKey,state:next.state,textured:!!next.base.wcSourceTexture},[raw]);}
 catch(e){finish(true,null);}
}
// Remember only the state of a mesh actually selected for this vehicle, never
// a GPU handle. A damaged car keeps the last compatible dents while a new
// asynchronously generated damage mesh or today's tiny-build slot is pending.
// Eviction, model changes and any repair invalidate reuse through the cache.
function wcMoreDamageRemember(c,base,state,key,model){
 if(model?.wcMoreDamaged&&wcMoreLastDamage.get(c)?.key!==key)wcMoreLastDamage.set(c,{source:base.wcMoreKey,state,key});
 return model;
}
function wcMoreDamagePrevious(c,base,state){
 const old=wcMoreLastDamage.get(c);
 if(!old)return null;
 if(old.source!==base.wcMoreKey||old.state.levels.some((v,i)=>v>state.levels[i])||(old.state.flat&state.flat)!==old.state.flat||(old.state.burn&&!state.burn)){
  wcMoreLastDamage.delete(c);return null;
 }
 // Resolve by the CURRENT base's source/LOD/UV representation. Never return
 // a stale GPU object after eviction or a more expensive distant-model LOD.
 return wcMoreDamageHit(wcMoreDamageKey(base,old.state));
}
function wcMoreDamageModel(c,base){
 if(!base)return null;
 const state=wcMoreDamageState(c);
 if(!state.levels.some(Boolean)&&!state.flat&&!state.burn){wcMoreLastDamage.delete(c);return base;}
 const key=wcMoreDamageKey(base,state),hit=wcMoreDamageHit(key);if(hit)return wcMoreDamageRemember(c,base,state,key,hit);
 if(base.wcMoreLevel==='tiny'){
  // Small source body can respond immediately, once per frame.
  if(wcMoreDamageBuilds<=0)return wcMoreDamagePrevious(c,base,state)||base;
  wcMoreDamageBuilds--;return wcMoreDamageRemember(c,base,state,key,wcMoreDamageStore(base,state,key));
 }
 if(quality>=2&&fps>=28&&(wcMoreDamageWanted.size<6||wcMoreDamageWanted.has(key))){
  wcMoreDamageWanted.set(key,{base,state,frame:wcMoreTick,priority:c===car?3:base.wcMoreLevel==='near'?2:1});
  wcMoreDamagePump();
 }
 const compact=wcMoreCache.get(base.wcMoreKey+'-tiny')?.model;
 if(compact){const model=wcMoreDamageModel(c,compact);if(model?.wcMoreDamaged)return model;}
 return wcMoreDamagePrevious(c,base,state)||compact||base; // never swap to a legacy body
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
 // Performance keeps one genuine UV-decimated source car in the closest
 // street view. All other traffic keeps the inexpensive shared source LOD.
 if(!own&&(quality<2||fps<25)){
  if(d<=12&&(wcMoreMidSet.has(c)||wcMoreMidSet.size<1)){
   const mid=wcMoreGet(key,'mid',7);
   wcMoreMidSet.add(c);
   if(mid)return wcMoreDamageModel(c,mid);
  }
  return wcMoreDamageModel(c,compact);
 }
 if(d>(high?65:40)&&!own)return wcMoreDamageModel(c,compact);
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
