"""Six authored, source-only automobile families. Licensed source and fit registry."""
from pathlib import Path
import json,re,hashlib
HERE=Path(__file__).parent
REG=json.loads((HERE/'wc_author_car_registry.json').read_text())
KEYS=tuple(REG);FITS={k:v['fit'] for k,v in REG.items()}
COUNTS={k:[v['lods'][l]['fallback_triangles'] for l in ('near','mid','tiny')] for k,v in REG.items()}
UV={k:REG[k]['lods']['near']['triangles'] for k in KEYS};MID={k:REG[k]['lods']['mid']['triangles'] for k in KEYS}
REV={k:hashlib.sha256(b''.join((HERE/f'wc_newcar_{k}{suffix}').read_bytes() for suffix in ('.webp','_uv_near.bin.gz','_uv_mid.bin.gz'))).hexdigest()[:20] for k in KEYS}
GROUPS={'ordinary':[k for k in KEYS if REG[k].get('trafficClass','large' if k in ('crew-pickup','offroad-pickup','family-suv') else 'ordinary')=='ordinary'],'large':[k for k in KEYS if REG[k].get('trafficClass','large' if k in ('crew-pickup','offroad-pickup','family-suv') else 'ordinary')=='large']}
def dump(o):return json.dumps(o,separators=(',',':'),ensure_ascii=False)
def apply(source):
 peaceful=b"function ccPeaceLevel" in source
 def one(a,b,n=1):
  nonlocal source
  a,b=a.encode(),b.encode()
  if source.count(a)!=n:raise RuntimeError('author vehicle anchor '+repr(a[:100])+': '+str(source.count(a)))
  source=source.replace(a,b)
 def span(a,b,replacement):
  nonlocal source
  a,b=a.encode(),b.encode()
  if source.count(a)!=1:raise RuntimeError('author vehicle span '+repr(a[:100]))
  x=source.index(a);y=source.index(b,x+len(a));source=source[:x]+replacement.encode()+source[y:]
 def var(name,obj):
  nonlocal source
  a=('const '+name+'=').encode();assert source.count(a)==1,name;x=source.index(a)+len(a);y=source.index(b';',x);source=source[:x]+dump(obj).encode()+source[y:]
 one("if(mask>.003){vec3 albedo=wcTexCarSample.rgb*tint*wear;vec3 painted=mix(albedo,wcP4Paint(albedo,n,normalize(eye-P),localP,wet),.70);col=mix(col,painted,mask);}","bool sourceFixedPaint=M>2.5&&M<3.5&&wcTexCarSample.a>.45&&wcTexCarSample.a<.75;if(mask>.003||sourceFixedPaint){vec3 albedo=wcTexCarSample.rgb*mix(vec3(1.),tint,sourceFixedPaint?0.:1.)*wear;vec3 painted=mix(albedo,wcP4Paint(albedo,n,normalize(eye-P),localP,wet),.70);col=mix(col,painted,sourceFixedPaint?1.:mask);}")
 one("else if(wcTexCar)ivRw=.45*clamp((.50-wcTexCarSample.a)/.375,0.,1.);","else if(wcTexCar)ivRw=.45*max(clamp((.50-wcTexCarSample.a)/.375,0.,1.),float(M>2.5&&M<3.5&&wcTexCarSample.a>.45&&wcTexCarSample.a<.75));")
 span('function carMesh(suv,levels=null,entryOpen=false,flat=0,burn=false){','function subdivideCarBody','function carMesh(){return null;}\n')
 one('const carModels=[carMesh(false),carMesh(true)],carDamageCache=new Map();','const carModels=[null,null],carDamageCache=new Map();')
 span('function wcLuxuryModel(){','function cc12SportModel(id){','function wcLuxuryModel(){return null;}\n')
 span('function cc12SportModel(id){',"if(!releaseCatalog.some(c=>c.id==='coast-luxury'))",'function cc12SportModel(){return null;}\n')
 span('function modelForCar(o){let levels=damageLevels(o);','function contactZone(c,other=null){','function modelForCar(o){return wcMoreVehicleModel(o);}\n')
 one('function draw(m,x=0,y=0,z=0,a=0,t=white,s=unit,tilt=0,character=[0,0,0,0],joints=[0,0,0,0],roll=0,face=[0,0,0,0]){','function draw(m,x=0,y=0,z=0,a=0,t=white,s=unit,tilt=0,character=[0,0,0,0],joints=[0,0,0,0],roll=0,face=[0,0,0,0]){if(!m)return;')
 span('function wcRefCarLoad(kind){','function wcRefCarFrame(){','function wcRefCarLoad(){return;}\n')
 one('function wcRefCarModel(c){','function wcRefCarModel(c){if(true)return null;')
 for k,v in [('wcMoreData',COUNTS),('wcMoreSourceFits',FITS),('wcTexCarCounts',UV),('wcTexCarMidCounts',MID),('wcTexCarAssetRev',REV),('wcGeoCarHullMM',{k:f['hullMM'] for k,f in FITS.items()}),('wcTrafficCabins',{k:f['sourceSeat'] for k,f in FITS.items()})]:var(k,v)
 span('function wcMoreSourceKey(c){','function wcMoreEvict(){',f'''const wcAuthorKeys=Object.keys(wcMoreData),wcAuthorGroups={dump(GROUPS)};
const wcAuthorSpecialKeys=new Set({dump([k for k in KEYS if REG[k].get("trafficClass")=="police"])}),wcAuthorSpecialAllowed={dump(not peaceful)};
let wcAuthorWarmAt=0,wcAuthorWarmCursor=0;
const wcAuthorCap=8,wcAuthorPortfolio=6,wcAuthorTilePlans=new Map(),wcAuthorSpecialRequested=new Map();let wcAuthorPinned=new Set(),wcAuthorLoadPlan=[],wcAuthorVisible=new Map();
function wcAuthorTileKeys(tx,ty){{
 if(wcAuthorKeys.length-wcAuthorSpecialKeys.size<=wcAuthorPortfolio)return wcAuthorKeys.filter(k=>!wcAuthorSpecialKeys.has(k));
 const ordinary=wcAuthorGroups.ordinary.filter(k=>wcMoreSourceFits[k]),large=wcAuthorGroups.large.filter(k=>wcMoreSourceFits[k]);
 const key=String(tx)+'|'+String(ty),old=wcAuthorTilePlans.get(key);if(old)return old.slice();
 const rank=(arr)=>arr.map(k=>[k,wcAuthorHash(key+'|'+k)]).sort((a,b)=>a[1]-b[1]||a[0].localeCompare(b[0])).map(v=>v[0]);
 const out=[...rank(ordinary).slice(0,4),...rank(large).slice(0,2)];if(wcAuthorTilePlans.size>=32)wcAuthorTilePlans.delete(wcAuthorTilePlans.keys().next().value);wcAuthorTilePlans.set(key,out);return out.slice();
}}
function wcAuthorRequestSpecial(k){{if(!wcAuthorSpecialAllowed||!wcAuthorSpecialKeys.has(k)||!wcMoreSourceFits[k])return false;wcAuthorSpecialRequested.set(k,performance.now()+15000);return wcAuthorFamilyReady(k);}}
window.wcAuthorRequestSpecial=wcAuthorRequestSpecial;
function wcAuthorPin(c){{const k=c?.wcSourceModel||c?.wcGeoVehicleKey;if(wcMoreSourceFits[k])wcAuthorPinned.add(k);}}
function wcAuthorPlanPool(){{
 wcAuthorPinned=new Set();wcAuthorPin(car);for(const c of cars)wcAuthorPin(c);
 for(const [k,d] of [...wcAuthorVisible].sort((a,b)=>a[1]-b[1]))if(wcAuthorPinned.size<wcAuthorCap)wcAuthorPinned.add(k);wcAuthorVisible.clear();
 // Reuse loaded models for live traffic and owner; never swap a live model.
 const px=player?.x||0,pz=player?.z||0,tx=Math.floor(px/180),ty=Math.floor(pz/180),target=wcAuthorTileKeys(tx,ty);
 if(!wcAuthorNearReady('fastback'))target.unshift('fastback');
 const special=[];for(const [k,at] of wcAuthorSpecialRequested){{if(at<performance.now())wcAuthorSpecialRequested.delete(k);else special.push(k);}}
 const plan=[...wcAuthorPinned,...special,...target];wcAuthorLoadPlan=[...new Set(plan)].slice(0,wcAuthorCap);
}}
function wcAuthorDrop(k){{
 if(wcAuthorPinned.has(k)||wcAuthorLoadPlan.includes(k))return false;
 const ref=wcTexCarTextures.get(k);if(ref?.loading||ref&&wcTexCarDamagePending(ref)||wcMoreActive?.startsWith(k+'-'))return false;
 for(const [id,v] of wcMoreDamageCache)if(v.model?.wcMoreKey===k){{wcTexCarDeleteModel(v.model);wcMoreDamageBytes-=v.bytes;wcMoreDamageCache.delete(id);}}
 for(const [id,v] of wcMoreCache)if(v.model?.wcMoreKey===k){{wcTexCarDeleteModel(v.model);wcMoreCache.delete(id);}}
 for(const [id,v] of wcMoreWanted)if(v.key===k)wcMoreWanted.delete(id);
 if(ref?.texture){{gl.deleteTexture(ref.texture);ref.texture=null;}}wcTexCarTextures.delete(k);return true;
}}
function wcAuthorRoom(k){{
 if(wcTexCarTextures.has(k)||wcTexCarTextures.size<wcAuthorCap)return true;
 const candidates=[...wcTexCarTextures].filter(([key])=>!wcAuthorPinned.has(key)&&!wcAuthorLoadPlan.includes(key)).sort((a,b)=>a[1].frame-b[1].frame);
 return candidates.some(([key])=>wcAuthorDrop(key));
}}
const wcAuthorDesired=new WeakMap();
function wcAuthorHash(s){{let v=2166136261;for(const c of String(s))v=Math.imul(v^c.charCodeAt(0),16777619)>>>0;return v;}}
function wcAuthorChoose(c,readyOnly=false){{
 const fit=wcMoreSourceFits[c?.wcSourceModel]?c.wcSourceModel:null,net=wcMoreSourceFits[c?.wcGeoVehicleKey]?c.wcGeoVehicleKey:null;
 if(fit||net)return wcAuthorSpecialAllowed||!wcAuthorSpecialKeys.has(fit||net)?fit||net:null;
 const own=c?.ownedId,preferred=own==='coast-luxury'?'fastback':own==='coast-lambo'?'grandtourer':own==='coast-bolide'?'supercar':null;
 const group=c?.kind?wcAuthorGroups.large:wcAuthorGroups.ordinary;
 let candidates=(readyOnly?group.filter(wcAuthorFamilyReady):group).filter(k=>wcMoreSourceFits[k]);if(readyOnly&&!candidates.length)candidates=[...wcAuthorGroups.ordinary,...wcAuthorGroups.large].filter(wcAuthorFamilyReady);
 if(preferred&&wcMoreSourceFits[preferred]&&(!readyOnly||wcAuthorFamilyReady(preferred)))return preferred;
 if(!candidates.length)return null;
 const seed=c?.mpId||c?.vehicleId||c?.id||[c?.x,c?.z,c?.t].join('|');
 return candidates[wcAuthorHash(seed)%candidates.length];
}}
function wcMoreSourceKey(c){{if(!c||c.geoOwned==='flyer'||c.geoOwned==='tank')return null;const k=wcAuthorChoose(c,true);if(k&&!c.wcSourceModel)c.wcSourceModel=k;return k;}}
function wcAuthorNearReady(k){{return !!wcMoreCache.get(k+'-near')?.model?.wcSourceTexture;}}
function wcAuthorFamilyReady(k){{return wcAuthorNearReady(k)&&!!wcMoreCache.get(k+'-mid')?.model?.wcSourceTexture&&wcMoreCache.has(k+'-tiny');}}
function wcAuthorReady(c){{const k=wcMoreSourceKey(c);if(!k||!wcAuthorNearReady(k))return false;const f=wcMoreSourceFits[k];if(c.kind!==undefined){{c.w=f.dimensions[0];c.d=f.dimensions[2];}}return true;}}
function wcAuthorReadyCount(){{return wcAuthorKeys.filter(wcAuthorFamilyReady).length;}}
''')
 # Exactly six source families are bounded at 18 resident meshes (~18 MiB vertex data)
 # and six 1024² atlases (~32 MiB RGBA+MIP). No FPS or quality-based source eviction.
 span('function wcMoreEvict(){','const wcTexCarAssetRev=','function wcMoreEvict(){for(const k of wcAuthorKeys)if(!wcAuthorPinned.has(k)&&!wcAuthorLoadPlan.includes(k)&&wcTexCarTextures.has(k)&&wcMoreTick-wcTexCarTextures.get(k).frame>120)wcAuthorDrop(k);}\n')
 span('function wcTexCarPrune(force=false){','function wcTexCarDriverKey(){','function wcTexCarPrune(){}\n')
 span('function wcTexCarMakeRoom(key){','function wcTexCarAtlas(key){','function wcTexCarMakeRoom(key){return wcAuthorKeys.includes(key)&&wcAuthorRoom(key);}\n')
 span('function wcTexCarQueueMid(key){','function wcMorePump(){','function wcTexCarQueueMid(){}\n')
 span('function wcMorePlanTraffic(){','let wcMoreTick=0', '''function wcMorePlanTraffic(){
 if(wcMorePlanTick===wcMoreTick)return;wcMorePlanTick=wcMoreTick;wcMoreDetailPlan.clear();wcMorePriorityKeys.clear();
 if(!Array.isArray(wcOriginalEye)||typeof cars==='undefined'||roomAt)return;
 const [x,,z]=wcOriginalEye,rows=[...cars].map(c=>({c,d:Math.hypot(c.x-x,c.z-z)})).sort((a,b)=>a.d-b.d);
 for(const {c,d} of rows){const key=wcMoreSourceKey(c);if(!key||d>68)continue;
 const old=wcAuthorDesired.get(c),level=c===car||d<(old==='near'?30:24)?'near':d<(old==='mid'?72:60)?'mid':'tiny';
 wcAuthorDesired.set(c,level);wcMoreDetailPlan.set(c,level);if(level==='near')wcMorePriorityKeys.add(key);}
}
''')
 span('function wcMoreVehicleFrame(){','function wcMoreVehicleModel(c){','''function wcMoreVehicleFrame(){
 wcMoreBoundWheelFit=undefined;wcMoreTick++;wcMoreDamageBuilds=1;wcMoreMidSet.clear();wcMoreDetailPlan.clear();wcMorePlanTick=-1;wcAuthorPlanPool();wcMoreEvict();wcMoreEvictDamage();wcMoreDamagePump();
 if(!wcMoreBusy&&wcAuthorLoadPlan.length){for(const k of wcAuthorLoadPlan){if(!wcAuthorRoom(k))continue;
 if(wcAuthorFamilyReady(k))continue;const level=['near','mid','tiny'].find(l=>!wcMoreCache.has(k+'-'+l)&&(wcMoreFailures.get(k+'-'+l)||0)<=wcMoreTick);if(!level)continue;wcMoreGet(k,level,8);break;
 }}wcMorePump();
}
''')
 span('function wcMoreVehicleModel(c){','function modelForCar(o){return wcMoreVehicleModel(o);}', '''function wcMoreVehicleModel(c){
 if(!c||!Array.isArray(wcOriginalEye)||roomAt||c.geoOwned==='flyer'||c.geoOwned==='tank')return null;
 const k=wcMoreSourceKey(c);if(!k)return null;
 const d=Math.hypot(c.x-wcOriginalEye[0],c.z-wcOriginalEye[2]),old=wcAuthorDesired.get(c),level=c===car||d<(old==='near'?30:24)?'near':d<(old==='mid'?72:60)?'mid':'tiny';
 wcAuthorDesired.set(c,level);wcMorePlanTraffic();if(level==='near')wcMorePriorityKeys.add(k);
 wcAuthorVisible.set(k,Math.min(d,wcAuthorVisible.get(k)??Infinity));
 if(!wcAuthorNearReady(k)){if(wcAuthorLoadPlan.includes(k)&&wcAuthorRoom(k))wcMoreGet(k,'near',10);return null;}
 const source=wcMoreGet(k,level,c===car?12:level==='near'?10:level==='mid'?8:6)||(level==='tiny'&&wcMoreCache.get(k+'-mid')?.model)||wcMoreCache.get(k+'-near').model;
 return source?wcMoreDamageModel(c,source):null;
}
''')
 one("im.src='/assets/wc-texcar-'+key+'-v1.webp?v='+wcTexCarAssetRev[key];","im.src='/assets/wc-newcar-'+key+'-atlas.webp?v='+wcTexCarAssetRev[key];")
 span('async function wcTexCarFetch(key,level){',"function wcTexCarDecode(pack,key,level=",'''async function wcTexCarFetch(key,level){
 const get=path=>fetch(path).then(r=>{if(!r.ok)throw Error('authored vehicle HTTP '+r.status);return r.arrayBuffer();}),stem='/assets/wc-newcar-'+key;
 if(level!=='tiny'){const ref=await wcTexCarAtlas(key),data=await get(stem+'-uv-'+level+'.bin?v='+wcTexCarAssetRev[key]);if(ref?.texture)return {data,ref};throw Error('Authored source texture unavailable');}
 return get(stem+'-body-'+level+'.bin?v='+wcTexCarAssetRev[key]);
}
''')
 one("if(Math.abs(x)>.83||y<.12||y>1.76||Math.abs(z)>1.08)throw Error('source cabin bounds');","const fit=wcMoreVehicleFit(key);if(!fit||Math.abs(x)>fit.dimensions[0]*.5-.005||y<-.002||y>fit.dimensions[1]||Math.abs(z)>fit.dimensions[2]*.5-.005)throw Error('authored source cabin outside body');")
 one("if(Math.abs(x)>1.15||y<-.01||y>1.86||Math.abs(z)>2.18)throw Error('source UV vehicle bounds');","if(Math.abs(x)>1.15||y<-.01||y>Math.max(1.86,(wcMoreVehicleFit(key)?.dimensions[1]||0)+.002)||Math.abs(z)>2.18)throw Error('source UV vehicle bounds');")
 one("if(Math.abs(x)>1.15||y<-.01||y>1.86||Math.abs(z)>2.18)throw Error('source vehicle bounds');","if(Math.abs(x)>1.15||y<-.01||y>Math.max(1.86,(wcMoreVehicleFit(key)?.dimensions[1]||0)+.002)||Math.abs(z)>2.18)throw Error('source vehicle bounds');")
 span('function wcTrafficCabinKey(c){','function wcTrafficRoster(c,key){','function wcTrafficCabinKey(c){return wcMoreSourceKey(c);}\n')
 one("return key==='sport'||key==='hyper'?roster.filter(p=>p.i<2):roster;","return roster.filter(p=>p.i<(wcMoreVehicleFit(key)?.seatCount||2));")
 one('const base=wcTrafficCabins[key]||wcTrafficCabins.sedan,fit=','const base=wcTrafficCabins[key]||Object.values(wcTrafficCabins)[0],fit=')
 one("const radius=(sport?.15:.17)*Math.min(fit?.body[0]||1,fit?.body[1]||1);","const radius=fit?.steeringRadius||(sport?.15:.17)*Math.min(fit?.body[0]||1,fit?.body[1]||1);")
 one("const footZ={suv:.67,van:.64,sport:.67,hyper:.69,black:fit?.sourceFloor?.40:undefined}[key];","const footZ=fit?.sourceFootForwardByRig?.[m.name]??fit?.sourceFootForward??{suv:.67,van:.64,sport:.67,hyper:.69,black:fit?.sourceFloor?.40:undefined}[key];")
 one("state.cabinFootLateral=(key==='sport'||key==='hyper'?.073:.090)/(f.size[0]*m.scale);","state.cabinFootLateral=(fit?.sourceFootLateral??(key==='sport'||key==='hyper'?.073:.090))/(f.size[0]*m.scale);")
 one("state.cabinFootExact=key==='black';","state.cabinFootExact=fit?.sourceFootExact===true||key==='black';")

 one("function makeCar(x,z,a=0){return {x,z,a,w:2.1,d:4.3,v:0,kind:Math.random()<.3?1:0,t:colors[Math.floor(rnd(0,colors.length))],mode:'park',wait:0,e:null,s:0,next:null,lock:null}}","function makeCar(x,z,a=0,model=null){const c={x,z,a,w:2.1,d:4.3,v:0,kind:Math.random()<.3?1:0,t:colors[Math.floor(rnd(0,colors.length))],mode:'park',wait:0,e:null,s:0,next:null,lock:null};c.wcSourceModel=model&&wcAuthorNearReady(model)?model:wcAuthorChoose(c,true);const f=wcMoreSourceFits[c.wcSourceModel];if(f){c.w=f.dimensions[0];c.d=f.dimensions[2];}return c;}")
 one('function clearCar(c,x,z,a,impact=false){','function clearCar(c,x,z,a,impact=false){if(c&&c.kind!==undefined&&c.geoOwned!=="flyer"&&!wcAuthorReady(c))return false;')
 one('function geoCarClear(c,x,z,a){','function geoCarClear(c,x,z,a){if(c&&c.kind!==undefined&&c.geoOwned!=="flyer"&&!wcAuthorReady(c))return false;')
 one('function wcCabinRenderRemote(c){','function wcCabinRenderRemote(c){if(!wcAuthorNearReady(wcMoreSourceKey(c)))return;')
 one('function wcCabinRenderBody(c,lift,pitch,roll){','function wcCabinRenderBody(c,lift,pitch,roll){if(!wcAuthorNearReady(wcMoreSourceKey(c)))return;')
 one('function wcGeoEntryBegin(c){','function wcGeoEntryBegin(c){if(!wcAuthorReady(c))return false;')
 one('function wcGeoEntryFinish(c){','function wcGeoEntryFinish(c){if(!wcAuthorReady(c))return;')

 # Source-cabin role and entry drawing must also cover the original town.
 # Do not let the pre-authored legacy transition draw a standing person
 # at a hardcoded car anchor; use exactly the same fit/rig as occupied cars.
 one("if(c.wcDriverOut||!c.geoTraffic||c.mode!=='traffic'||c===car||!window.wcV3DrawCabinOccupant)return false;",
     "if(c.wcDriverOut||(c.mode!=='traffic'&&!c.wcCabinApproachOccupied)||c===car||!window.wcV3DrawCabinOccupant)return false;")
 one("const slow=typeof fps!=='undefined'&&fps<23,high=typeof quality!=='undefined'&&quality>=3;",
     "const near=wcCabinDetailNear(c);")
 one("for(const seat of roster){if(seat.i>0&&view.d>(seat.i>1?(slow?34:70):(slow?50:105)))continue;",
     "for(const seat of roster){if(seat.i>0&&view.d>(seat.i>1?70:105))continue;")
 one("const near=seat.i===0&&view.d<8&&high&&!slow;",
     "/* All directly visible seats get the same source-detail request. */")
 one("function wcTrafficDrawCabin(c){",
     """function wcCabinDetailNear(c){
 const v=wcTrafficCabinView(c);return v.visible&&v.d<14||c===car||D(c,actor())<8;
}
function wcTrafficDrawCabin(c){""")
 one("function model(id,gl,prog,A,U){\n  const priority=['milo','niko','claude','lina'].includes(id)?100:10;","function model(id,gl,prog,A,U,requestedPriority=0){\n  const priority=Math.max(requestedPriority,['milo','niko','claude','lina'].includes(id)?100:10);")
 one("if(queue.length<MAX_MODELS*2){queue.push(id);pump();}else cache.delete(id);","if(queue.length<MAX_MODELS*2){if(priority>10)queue.unshift(id);else queue.push(id);pump();}else if(priority>10){const low=queue.findLastIndex(k=>(cache.get(k)?.priority||0)<priority);if(low>=0){cache.delete(queue[low]);queue.splice(low,1);queue.unshift(id);pump();}else cache.delete(id);}else cache.delete(id);")
 one("entry.priority=Math.max(entry.priority||0,priority);entry.wanted=coldSerial;","entry.priority=Math.max(entry.priority||0,priority);entry.wanted=coldSerial;if(priority>10){const i=queue.indexOf(id);if(i>0){queue.splice(i,1);queue.unshift(id);}}")
 one("function wcNPCModel(p,near=false){\n const id=WCHumanV3.npcId(p);\n return (near&&WCHumanV3.model(id,gl,prog,A,U))||WCHumanV3.lodModel(id,gl,prog,A,U);\n}",
     "function wcNPCModel(p,near=false){\n const id=WCHumanV3.npcId(p);\n return (near&&WCHumanV3.model(id,gl,prog,A,U))||WCHumanV3.lodModel(id,gl,prog,A,U);\n}\nfunction wcCabinDetailedModel(p,near=false){const id=WCHumanV3.npcId(p);return (near&&WCHumanV3.model(id,gl,prog,A,U,45))||WCHumanV3.lodModel(id,gl,prog,A,U);}")
 one("const m=own?modelAt(selection):wcNPCModel(c);","const m=own?modelAt(selection):wcCabinDetailedModel(c,wcCabinDetailNear(c));")
 one("const m=wcNPCModel(seat,near);if(!m)return false;","const m=wcCabinDetailedModel(seat,near);if(!m)return false;")
 one("gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);gl.activeTexture(gl.TEXTURE0);t.ready=true;",
     "const pot=n=>n>0&&(n&(n-1))===0,mip=pot(el.width)&&pot(el.height);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,mip?gl.LINEAR_MIPMAP_LINEAR:gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);if(mip)gl.generateMipmap(gl.TEXTURE_2D);gl.activeTexture(gl.TEXTURE0);t.ready=true;")

 one("if(!own&&!peer)model=wcNPCModel(p,wcHumanNearby(p));","if(!own&&!peer)model=vehicleEntry?.driver===p?wcCabinDetailedModel(p,true):wcNPCModel(p,wcHumanNearby(p));")
 one("if(!inCar&&!vehicleEntry&&now-st.exit<1050&&speed<.22)state.exit=clamp((now-st.exit)/1050,0,1);","if(vehicleEntry?.driver===p){const e=vehicleEntry;state.seated=false;state.driving=false;state.speed=e.dWalk?2.3:0;if(e.dSit>.04)state.exit=clamp(1-e.dSit,0,1);else if(e.dSit===undefined&&e.t-e.walkTime<.98)state.exit=clamp((e.t-e.walkTime-.28)/.70,0,1);}\n if(!inCar&&!vehicleEntry&&now-st.exit<1050&&speed<.22)state.exit=clamp((now-st.exit)/1050,0,1);")
 one("else if(mode>1.5&&!local&&!state.carPose){state.other='action';","else if(mode>1.5&&!local&&!state.carPose&&vehicleEntry?.driver!==p){state.other='action';")

 one("m=wcNPCModel(row,false);","m=wcCabinDetailedModel(row,wcCabinDetailNear(c));")
 one("if(i>=2&&(key==='sport'||key==='hyper')){if(!wcCabinBadSeats.has(row))",
     "if(i>=(wcMoreVehicleFit(key)?.seatCount||2)){if(!wcCabinBadSeats.has(row))")
 if not peaceful:
  one("if(vehicleEntry||car||roomAt||!['traffic','park'].includes(c.mode))return false;",
      "if(vehicleEntry||car||roomAt||!wcAuthorReady(c)||!['traffic','park'].includes(c.mode))return false;")
  one("const pts=[{x:player.x,z:player.z},...route],seat=carLightPoint(c,.43,.20);",
      "const sf=wcMoreVehicleFit(wcMoreSourceKey(c)),sq=sf.sourceSeat,sp=wcMoreBodyFitPoint(wcMoreSourceKey(c),sq[0],0,sq[1]);const pts=[{x:player.x,z:player.z},...route],seat=carLightPoint(c,sp[0],sp[2]);")
  one("driver={...seat,a:c.a,e:edge,s:clamp(c.s||edge.L/2,3,edge.L-3),dir:1,kind:Math.floor(rnd(0,6)),phase:0,stun:0,hp:NPC_HP,maxHP:NPC_HP,civilian:true};",
      "driver={...seat,a:c.a,e:edge,s:clamp(c.s||edge.L/2,3,edge.L-3),dir:1,kind:Math.floor(rnd(0,6)),phase:0,stun:0,hp:NPC_HP,maxHP:NPC_HP,civilian:true,wcV2Seed:wcTrafficRoster(c,wcMoreSourceKey(c))[0].wcV2Seed};")
 else:
  one("if(vehicleEntry||car||roomAt||c.mode!=='traffic')return false;","if(vehicleEntry||car||roomAt||!wcAuthorReady(c)||c.mode!=='traffic')return false;")
  one("let walkTime=Math.max(.12,distance/3.5),seat=carLightPoint(c,.43,.20);","const sf=wcMoreVehicleFit(wcMoreSourceKey(c)),sq=sf.sourceSeat,sp=wcMoreBodyFitPoint(wcMoreSourceKey(c),sq[0],0,sq[1]);let walkTime=Math.max(.12,distance/3.5),seat=carLightPoint(c,sp[0],sp[2]);")
  one("driver={...seat,a:c.a,e,s:clamp(c.s||e.L/2,3,e.L-3),dir:1,kind:Math.floor(rnd(0,6)),phase:0,stun:0,hp:NPC_HP,maxHP:NPC_HP,civilian:true};","driver={...seat,a:c.a,e,s:clamp(c.s||e.L/2,3,e.L-3),dir:1,kind:Math.floor(rnd(0,6)),phase:0,stun:0,hp:NPC_HP,maxHP:NPC_HP,civilian:true,wcV2Seed:wcTrafficRoster(c,wcMoreSourceKey(c))[0].wcV2Seed};")
 one("let models=carMesh(!!c.kind,damageLevels(c),true);","let models=null; /* The authored source shell never changes on entry. */")
 # The source rig remains seated until the Classic transition puts it outside
 # the actual shell. When the local actor crosses the actual source side panel,
 # the measured fitted cabin takes over, never a standing pose at a low anchor.
 one("human=function(p,phase=0,kind=0,tilt=0){\n  const own=p===player,",
     """human=function(p,phase=0,kind=0,tilt=0){
  if(vehicleEntry&&(p===player||p===vehicleEntry.driver)){
   const e=vehicleEntry,c=e.c,key=wcMoreSourceKey(c),fit=wcMoreVehicleFit(key);
   if(fit){
    const dx=p.x-c.x,dz=p.z-c.z,side=Math.abs(dx*Math.cos(c.a)-dz*Math.sin(c.a));
    const inside=side<=fit.dimensions[0]*.5+.09,board=p===player&&inside&&(e.pPose==='carClose'||e.pPose==='carStep'||!e.pPose&&e.t-e.walkTime>=1.10),leaving=p===e.driver&&inside;
    if(board||leaving){const m=p===player?modelAt(selection):wcCabinDetailedModel(p,true);if(m){const f=wcTrafficCabinFit(key,m,{i:0});wcCabinMotionSkin(m,p,c,f,{time:performance.now()/1000,seated:true,driving:true,cabinFootLift:f.footLift},key);}return;}
   }
  }
  const own=p===player,""")
 # In the geographic approach mode, the existing driver is visible until
 # the player actually takes over ownership; no phantom seated fallback.
 one("const mode=c.mode;c.mode='entry';c.v=0;wcGeoEntryCache=null;",
     "const mode=c.mode;c.wcCabinApproachOccupied=mode==='traffic';c.mode='entry';c.v=0;wcGeoEntryCache=null;")
 one("const e=wcGeoEntry;wcGeoEntry=null;wcGeoEntryCache=null;if(e.c.mode==='entry')",
     "const e=wcGeoEntry;wcGeoEntry=null;wcGeoEntryCache=null;e.c.wcCabinApproachOccupied=false;if(e.c.mode==='entry')")
 one("function wcGeoEntryFinish(c){if(!wcAuthorReady(c))return;wcGeoEntry=null;",
     "function wcGeoEntryFinish(c){if(!wcAuthorReady(c))return;c.wcCabinApproachOccupied=false;wcGeoEntry=null;")

 one('parked.push(o);blocks.push(o);','/* old automobile static parking cleared */')
 one('function wcAirportSourceTraffic(t,v){','function wcAirportSourceTraffic(t,v){if(!wcAuthorReadyCount())return;')
 one('function wcHarborSourceTraffic(t,v){','function wcHarborSourceTraffic(t,v){if(!wcAuthorReadyCount())return;')
 # Existing geographic spawn paths remain real roads. Populate each loaded
 # family separately and retain every live car/owner/route as later assets arrive.
 one('function lifeFor(t){',"""function wcAuthorProgressTraffic(t,v){
  if(!v.segments.length)return;
  const prepared=v.wcAuthorPrepared||(v.wcAuthorPrepared=new Set());
  const live=new Set(cars),tx=Math.floor(player.x/180),ty=Math.floor(player.z/180),zone=tx+'|'+ty;const region=wcAuthorTileKeys(tx,ty);
  if(v.wcAuthorZone!==zone){v.wcAuthorZone=zone;prepared.clear();v.traffic=v.traffic.filter(c=>live.has(c)||c===car||D(c,player)<=300);}
  for(const key of prepared)if(!wcAuthorFamilyReady(key)){v.traffic=v.traffic.filter(c=>c.wcSourceModel!==key||live.has(c)||c===car);prepared.delete(key);}
  const key=region.find(k=>!prepared.has(k)&&wcAuthorFamilyReady(k)&&wcAuthorLoadPlan.includes(k));if(!key)return;
  prepared.add(key);
  const local=wcLocalWorld&&wcLocalNewCityActive(),near=v.segments.filter(q=>Math.min(Math.hypot(q.a[0]-player.x,q.a[1]-player.z),Math.hypot(q.b[0]-player.x,q.b[1]-player.z))<=260),rows=near.length?near:v.segments,n=rows.length,target=Math.ceil(78/Math.min(wcAuthorKeys.length-wcAuthorSpecialKeys.size,wcAuthorPortfolio));
  const start=wcAuthorHash(key+'|'+t.tx+'|'+t.ty)%n;
  let added=0;
  for(let i=0;i<Math.min(n,100)&&added<target&&v.traffic.length<78;i++){
   const q=rows[(start+i)%n];if(q.airport||q.L<8)continue;
   const seed=wcAssetHash(q.a[0],q.a[1],wcAuthorHash(key)%10000),c=makeCar(q.a[0],q.a[1],q.dir,key);
   if(!wcAuthorReady(c))continue;c.geoTraffic=true;c.mode='traffic';c.v=4+seed*3;c.wcRoute=q;
   let success=false;
   for(const direction of (seed<.5?[1,-1]:[-1,1])){if(success)break;for(const f of [.33+.34*seed,.5,.75,.25]){
    c.wcS=q.L*f;c.wcDir=direction;wcGeoPose(c);
    if(local&&!q.bridge&&[-c.d*.48,0,c.d*.48].some(d=>[-c.w*.48,c.w*.48].some(w=>wcLocalRoadClearance(t,c.x+Math.sin(c.a)*d+Math.cos(c.a)*w,c.z+Math.cos(c.a)*d-Math.sin(c.a)*w)>-.12)))continue;
    if(local&&!q.bridge&&t.wcJunctionAt?.(c.x,c.z,q.w*.58+.5))continue;
    if(wetAt(c.x,c.z)||!geoCarClear(c,c.x,c.z,c.a)||v.traffic.some(o=>D(o,c)<5.5)||D(c,player)<3.5)continue;
    v.traffic.push(c);added++;success=true;break;
   }}
  }
}
function lifeFor(t){""")
 one('if(geoLife.has(t)){const v=geoLife.get(t);wcSourcePedestrians(t,v.people);','if(geoLife.has(t)){const v=geoLife.get(t);wcAuthorProgressTraffic(t,v);wcSourcePedestrians(t,v.people);')
 span('  const addCar=(q,seed)=>{','  const second=[];','')
 one('   if(traffic.length<78)addCar(q,seed);','   /* Family traffic is streamed below, once each real source is resident. */')
 one('if(people.length>=ordinaryLimit&&traffic.length>=78)break;','if(people.length>=ordinaryLimit)break;')
 one('const v={people,traffic,segments,routeSegments};wcAirportSourceTraffic(t,v);wcHarborSourceTraffic(t,v);geoLife.set(t,v);return v;','const v={people,traffic,segments,routeSegments};wcAuthorProgressTraffic(t,v);wcAirportSourceTraffic(t,v);wcHarborSourceTraffic(t,v);geoLife.set(t,v);return v;')
 span(' if(n%2===0&&!q.airport){const c=makeCar(q.a[0],q.a[1],q.dir);',' const v={people,traffic,segments,routeSegments};geoLife.set(t,v);return v;', '}\n')
 one('const v={people,traffic,segments,routeSegments};geoLife.set(t,v);return v;', 'const v={people,traffic,segments,routeSegments};wcAuthorProgressTraffic(t,v);geoLife.set(t,v);return v;')
 one('function geoStart(saved=null,atSpawn=false){',"""let wcAuthorStarterPending=false;
function wcAuthorParkStarter(tile,p){
 if(!tile||!wcAuthorNearReady('fastback'))return false;
 let best=null;
 for(const road of tile.roads){if(road.water||road.w<5)continue;for(let i=1;i<road.points.length;i++){
  const a=road.points[i-1],b=road.points[i],dx=b[0]-a[0],dz=b[1]-a[1],L=Math.hypot(dx,dz);if(L<8)continue;
  const u=clampG(((p.x-a[0])*dx+(p.z-a[1])*dz)/(L*L),.1,.9),heading=Math.atan2(dx,dz);
  for(const side of [-1,1]){const x=a[0]+u*dx-dz/L*side*1.6,z=a[1]+u*dz+dx/L*side*1.6,c=makeCar(x,z,heading,'fastback'),d=D(c,p);
   if(d<3.2||d>25||wetAt(x,z)||!geoCarClear(c,x,z,heading))continue;if(!best||d<D(best,p))best=c;
  }
 }}
 if(!best)return false;
 best.kind=0;best.mode='park';geoCar=best;cars.push(best);return true;
}
function geoStart(saved=null,atSpawn=false){""")
 span('geoCar=null;for(const road of tile.roads){','geoLastSafe={x:player.x,z:player.z,a:player.a};','geoCar=null;wcAuthorStarterPending=!wcAuthorParkStarter(tile,player);')
 one('for(const c of v.traffic){if(c!==car&&D(c,p)>trafficRange)continue;', 'for(const c of v.traffic){if(!wcAuthorFamilyReady(c.wcSourceModel)||c!==car&&D(c,p)>trafficRange)continue;')
 one('function wcGeoTick(dt,p){',"function wcGeoTick(dt,p){if(wcAuthorStarterPending&&!car&&wcAuthorNearReady('fastback')){const tile=need(p.x,p.z);if(tile){wcAuthorStarterPending=false;if(wcAuthorParkStarter(tile,p))notice('Erstes Fahrzeug bereit · EIN');}}")
 one("notice(wcNewCity?'NEUE STADT · Freie Erkundung (Vorschau)':wcLocalWorld?'CROWN CITY: SV · Freie Erkundung':'ECHTES MIAMI · Freie Erkundung');return true;","notice(wcAuthorStarterPending?'Automodelle werden geladen · Freie Erkundung möglich':wcNewCity?'NEUE STADT · Freie Erkundung (Vorschau)':wcLocalWorld?'CROWN CITY: SV · Freie Erkundung':'ECHTES MIAMI · Freie Erkundung');return true;")
 one('c.w=2.30;c.d=4.36;', 'const fit=wcMoreVehicleFit(wcMoreSourceKey(c));if(fit){c.w=fit.dimensions[0];c.d=fit.dimensions[2];}',2)
 one('Object.assign(o,{tx:x,tz:z,ta:a,car:q.drive', 'if(o.vehicleId!==q.vehicleId||o.wcGeoVehicleKey!==q.carModel)o.wcSourceModel=null;Object.assign(o,{tx:x,tz:z,ta:a,car:q.drive')
 one("openPanel('EINSTELLUNGEN','settings');","openPanel('EINSTELLUNGEN','settings');const sourceCredits=el('a','cc-panelbtn',sheet,'AUTOMODELLE · VINISH.DE · CC BY 4.0');sourceCredits.href='/assets/wc-newcar-credits.txt';sourceCredits.target='_blank';sourceCredits.rel='noopener noreferrer';")
 one('function launchRace(){','function launchRace(){if(true){raceOffer=null;notice("Rennen werden nach den neuen Autos angepasst.");return;}')
 one('function releaseBuy(id){','function releaseBuy(id){if(!wcAuthorReadyCount()){phNotify("Neue Automodelle werden geladen.");return false;}')
 one('function expStart(id){','function expStart(id){if(id==="taxi"||id==="repair"){phNotify("Auto-Auftraege voruebergehend deaktiviert.");return false;}')
 one('let e=nodes[6].links.find(e=>e.v.i===7),q=sample(e,12,4);carMission=makeCar(q.x,q.z,q.a);cars=cars.filter(c=>D(c,carMission)>7);cars.push(carMission);','carMission=null;',2)
 span('let ce=nodes[6].links.find(e=>e.v.i===7);if(ce){let cp=sample(ce,12,4);carMission=makeCar','for(let i=0;i<68;i++)','carMission=null;')
 one('function spawnGeoTank(){','function spawnGeoTank(){if(true){notice("Dieses Fahrzeug ist voruebergehend deaktiviert.");return;}')
 one('function spawnTank(at=player){','function spawnTank(at=player){if(true)throw Error("Dieses Fahrzeug ist voruebergehend deaktiviert.");')
 return source
def serve(handler,path):
 if path=='/assets/wc-newcar-credits.txt':
  data=(HERE/'wc_author_car_credits.txt').read_bytes()
  handler.send_response(200);handler.send_header('Content-Type','text/plain; charset=utf-8');handler.send_header('Content-Length',str(len(data)));handler.send_header('Cache-Control','public, max-age=3600');handler.end_headers()
  try:handler.wfile.write(data)
  except (BrokenPipeError,ConnectionResetError):pass
  return
 m=re.fullmatch(r'/assets/wc-newcar-([a-z0-9-]+)-(atlas\.webp|(?:uv|body)-(?:near|mid|tiny)\.bin)',path)
 if not m or m.group(1) not in REG:return handler.respond(404,{'error':'Unknown authored vehicle'})
 k,kind=m.groups();p=HERE/(f'wc_newcar_{k}.webp' if kind=='atlas.webp' else f'wc_newcar_{k}_'+kind.replace('-','_').replace('.bin','.bin.gz'))
 if not p.is_file():return handler.respond(503,{'error':'Authored source unavailable'})
 data=p.read_bytes();handler.send_response(200);handler.send_header('Content-Type','image/webp' if kind=='atlas.webp' else 'application/octet-stream')
 if kind!='atlas.webp':handler.send_header('Content-Encoding','gzip')
 handler.send_header('Content-Length',str(len(data)));handler.send_header('Cache-Control','private, max-age=31536000, immutable');handler.end_headers()
 try:handler.wfile.write(data)
 except (BrokenPipeError,ConnectionResetError):pass
