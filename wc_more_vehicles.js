// CC0 Mint source meshes: source diffuse samples, selected glass and paint, four independent wheel groups.
// Existing car geometry remains as unloaded, far, damage and entry-animation fallback.
const wcMoreData={"black":[11667,2455,1282],"classic":[11108,3141,1335],"luxury":[11785,2548,1329],"sport":[11515,3347,1364],"hyper":[12145,3267,1316],"van":[12290,2705,1498],"sedan":[13234,3370,1250],"suv":[13289,4023,1488]};
const wcMoreSpecial={'coast-luxury':'luxury','coast-lambo':'sport','coast-bolide':'hyper'};
const wcMoreCache=new Map(),wcMoreWanted=new Map(),wcMoreFailures=new Map(),wcMoreMidSet=new Set(),wcMoreVariantCache=new WeakMap();
let wcMoreTick=0,wcMoreBusy=false,wcMoreActive='';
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
 return wcVehicleUpload(b);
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
   if(id!=='') key=kind?(h%4===0?'van':'suv'):(h%5===0?'classic':h%5<=2?'black':'sedan');
   else if(Array.isArray(c.t)){
    const colHash=c.t.reduce((v,ch,i)=>Math.imul(v^Math.round(ch*255+i*41),16777619)>>>0,2166136261);
    key=kind?(colHash%4===0?'van':'suv'):(Math.max(...c.t)<.35?'black':c.t[2]>c.t[0]*1.3||colHash%5===0?'classic':colHash%5===1?'black':'sedan');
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
 wcMoreTick++;wcMoreMidSet.clear();wcMoreEvict();
 // A handful of compact source bodies should be available before high-detail uploads.
 if(typeof scene!=='undefined'&&scene==='play')for(const k of ['sedan','suv','black','classic','van'])wcMoreGet(k,'tiny',6);
 wcMorePump();
}
function wcMoreVehicleModel(c){
 if(!c||!Array.isArray(wcOriginalEye)||vehicleEntry?.c===c||roomAt||c.geoOwned==='flyer'||c.geoOwned==='tank'||c.cc93Wreck||c.cc97Tires||damageLevels(c).some(Boolean))return null;
 const key=wcMoreSourceKey(c);if(!key)return null;
 const d=Math.hypot(c.x-wcOriginalEye[0],c.z-wcOriginalEye[2]),high=quality>=3,own=c===car;
 const near=d<=(high?29:19),nearCap=high&&fps>=30?2:1,midCap=high&&fps>=35?4:2;
 const maxRange=high?190:quality===2?190:165;
 if(d>maxRange&&!own)return null;
 const compact=wcMoreGet(key,'tiny',own?8:6);
 // Low graphics and poor frame pacing select shared original silhouettes instead
 // of the old procedural bodies. Nearest and player retain their normal tiers.
 if(quality<2&&!own||fps<25&&!own||d>(high?65:40)&&!own)return compact;
 if(near&&(own||wcRefCarNear.has(c)||wcRefCarNear.size<nearCap)){
  const m=wcMoreGet(key,'near',own?5:3);
  if(m){wcRefCarNear.add(c);return m;}
 }
 if(fps<25&&!own)return compact;
 if(!own&&!wcMoreMidSet.has(c)&&wcMoreMidSet.size>=midCap)return compact;
 const m=wcMoreGet(key,'mid',own?4:near?2:1);
 if(m){wcMoreMidSet.add(c);return m;}
 return compact;
}
