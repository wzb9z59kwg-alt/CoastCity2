// The large hand-drawn V14 world uses local, metric 512m tiles. Source-derived
// building models and Airport V4 geometry are loaded only in the vicinity.
let wcLocalMetadata=null,wcLocalAssetCache=new Map(),wcLocalAssetQueue=[],wcLocalAssetBusy=0;
function wcLocalTriangulate(v,holes,dim){const out=[];for(let i=1;i<v.length/dim-1;i++)out.push(0,i,i+1);return out;}
function wcLocalTileDecode(raw){
 const t={...raw,dem:null,water:[],parks:[],labels:[],meshes:[],buildings:[],roads:[]};
 const decode=r=>{const [a,b,w,kind]=r;return {points:[a.slice(0,2),b.slice(0,2)],heights:[a[2],b[2]],w,bridge:kind===1,airport:kind===2,water:false};};
 t.roads=raw.roads.map(decode);t.roadMask=(raw.roadMask||raw.roads).map(decode);
 for(const h of raw.houses){const [id,x,z,a,w,H,d,owned,added=false,lotId,zone,assetProfile]=h,cs=Math.cos(a),sn=Math.sin(a),ring=[[-w/2,-d/2],[w/2,-d/2],[w/2,d/2],[-w/2,d/2]].map(([X,Z])=>[x+cs*X+sn*Z,z-sn*X+cs*Z]);
  t.buildings.push({id,x,z,a,w,d,h:H,base:0,b:bbox(ring),rings:[ring],owned,added,lotId,zone,assetProfile});
 }return t;
}
function wcLocalHarborZone(x,z){const h=wcLocalMetadata?.landmarks?.harbor?.center;if(!h)return null;const X=x-h[0],Z=z-h[1];if((X/310)**2+(Z/200)**2>1)return null;return (X/215)**2+(Z/119)**2<1||(X>190&&Math.abs(Z)<49)?'water':'land';}
function wcLocalOnLand(t,x,z){const h=wcLocalHarborZone(x,z);return !!t&&(h==='water'?false:h==='land'?true:t.land.some(r=>inRing(x,z,r)));}
function wcLocalAtAirport(x,z,r=0){const a=wcLocalMetadata?.airport;return !!a&&Math.abs(x-a[0])<780+r&&Math.abs(z-a[1])<1900+r;}
// V14 pavement is two metres wide and 15 cm above the carriageway.
const WC_LOCAL_SIDEWALK=2,WC_LOCAL_CURB=.15;
function wcLocalReserved(x,z,r=0){
 if(wcLocalAtAirport(x,z,r))return true;
 if(wcLocalNewCityActive()&&(wcLocalMetadata?.expansion?.accessPlazas||[]).some(p=>x>=p.bounds[0]-r&&x<=p.bounds[2]+r&&z>=p.bounds[1]-r&&z<=p.bounds[3]+r))return true;
 if(wcLocalNewCityActive()&&(wcParkInside(x,z,r)||(x>=WC_LUNA_BOUNDS[0]-r&&x<=WC_LUNA_BOUNDS[2]+r&&z>=WC_LUNA_BOUNDS[1]-r&&z<=WC_LUNA_BOUNDS[3]+r)))return true;
 return Object.values(wcLocalMetadata?.landmarks||{}).some(m=>x>=m.bounds[0]-r&&x<=m.bounds[2]+r&&z>=m.bounds[1]-r&&z<=m.bounds[3]+r);
}
function wcLocalRoadMaskIndex(roads,extra=.5){
 const cell=12,grid=new Map();for(const r of roads){const x=r.a[0],z=r.a[1],X=x+r.dx,Z=z+r.dz,pad=r.w/2+WC_LOCAL_SIDEWALK+extra;
  for(let i=Math.floor((Math.min(x,X)-pad)/cell);i<=Math.floor((Math.max(x,X)+pad)/cell);i++)for(let j=Math.floor((Math.min(z,Z)-pad)/cell);j<=Math.floor((Math.max(z,Z)+pad)/cell);j++){const k=i+','+j;if(!grid.has(k))grid.set(k,[]);grid.get(k).push(r);}}
 return (x,z)=>grid.get(Math.floor(x/cell)+','+Math.floor(z/cell))||[];
}
function wcLocalRoadClearance(t,x,z){let d=Infinity;for(const r of (t.wcRoadMaskAt||t.wcRoadAt||(()=>[]))(x,z))d=Math.min(d,wcRoadDistance(x,z,r)-r.w/2);return d;}
// Start on the actual pedestrian strip, facing along the street. The clear
// callback checks loaded building and tree collisions, never just a guessed coordinate.
function wcLocalChooseSpawn(t,preferred,clear){
 if(!t||!Array.isArray(t.roads))return null;
 let best=null,score=Infinity;
 for(const r of t.roads){
  if(r.bridge||r.airport||r.water||r.w<5)continue;
  const [a,b]=r.points,dx=b[0]-a[0],dz=b[1]-a[1],L=Math.hypot(dx,dz);if(L<3)continue;
  const u=dx/L,v=dz/L,projection=Math.max(.08,Math.min(.92,((preferred[0]-a[0])*dx+(preferred[1]-a[1])*dz)/(L*L)));
  for(const delta of [0,-2,2,-4,4,-7,7]){
   const k=Math.max(.08,Math.min(.92,projection+delta/L));
   for(const side of [-1,1]){
    const x=a[0]+dx*k-v*side*(r.w/2+1.15),z=a[1]+dz*k+u*side*(r.w/2+1.15),edge=wcLocalRoadClearance(t,x,z);
    if(edge<.6||edge>1.55||!wcLocalOnLand(t,x,z)||wcLocalReserved(x,z,1)||!clear(x,z))continue;
    const d=Math.hypot(x-preferred[0],z-preferred[1]);
    if(d<score){score=d;best={x,z,a:Math.atan2(dx,dz),edge};}
   }
  }
 }
 return best;
}
function wcLocalHeight(t,x,z){
 if(!t?.wcRoadMaskAt&&!t?.wcRoadAt)return 0;let asphalt=null,pavement=null;
 for(const r of (t.wcRoadMaskAt||t.wcRoadAt)(x,z)){const L=r.l;if(L<.01)continue;const q=Math.max(0,Math.min(1,((x-r.a[0])*r.dx+(z-r.a[1])*r.dz)/L)),D0=Math.hypot(x-r.a[0]-q*r.dx,z-r.a[1]-q*r.dz),edge=D0-r.w/2,y=r.src.heights[0]*(1-q)+r.src.heights[1]*q;
  if(edge<=.01&&(!asphalt||edge<asphalt.edge))asphalt={edge,y};else if(edge<=WC_LOCAL_SIDEWALK&&!r.src.bridge&&!r.src.airport&&(!pavement||edge<pavement.edge))pavement={edge,y:y+WC_LOCAL_CURB};
 }
 return asphalt?.y??pavement?.y??t.wcFrontageHeightAt?.(x,z)??0;
}
function wcLocalGrassGround(t,x,z){
 const central=wcLocalNewCityActive()&&wcParkInside(x,z),luna=wcLocalNewCityActive()&&x>=WC_LUNA_BOUNDS[0]&&x<=WC_LUNA_BOUNDS[2]&&z>=WC_LUNA_BOUNDS[1]&&z<=WC_LUNA_BOUNDS[3];
 if(!wcLocalOnLand(t,x,z)||t.wcPavedFrontAt?.(x,z)||(!central&&!luna&&wcLocalReserved(x,z))||wcLocalRoadClearance(t,x,z)<=WC_LOCAL_SIDEWALK+.10||central&&wcNewCityCentralParkGrassMask(x,z)||luna&&!wcNewLunaGrassAt(x,z))return null;
 const list=t.grid?.get(Math.floor(x/32)+','+Math.floor(z/32))||[];
 for(const f of list)if(x>=f.b[0]-.06&&x<=f.b[2]+.06&&z>=f.b[1]-.06&&z<=f.b[3]+.06&&wcPointRing(x,z,f.rings[0]))return null;
 return luna?.019:0;
}
function wcLocalRoadSegments(roads){
 return roads.map(src=>{const [a,b]=src.points,dx=b[0]-a[0],dz=b[1]-a[1];return {a,dx,dz,l:dx*dx+dz*dz,w:src.w,src};}).filter(r=>r.l>.001);
}
const wcLocalNewCityMode=typeof location!=='undefined'&&new URLSearchParams(location.search).get('world')==='newcity';
function wcLocalNewCityActive(){return wcLocalNewCityMode;}
// A traditional streetwall podium makes taller downtown towers present the
// approved 3–5-storey architectural scale at the pavement. Existing footprint,
// registered door, full height and every lot identity remain unchanged.
// The layout already defines land use per parcel. Preserve its identity through
// streaming, and give these real parcels distinct architectural rhythms.
const WC_ARCH_FAMILIES=[
 // source, target bay width/height, roof/trim style
 ['urban',2.45,3.05,'row'],['factory',2.75,3.20,'brick'],
 ['urban',3.20,3.10,'stucco'],['factory',3.50,3.35,'shop'],
 ['urban',2.80,3.00,'apartment'],['factory',4.15,3.55,'office'],
 ['factory',3.90,3.80,'workshop'],['factory',4.65,4.35,'warehouse'],
 ['urban',3.25,3.00,'coastal'],['urban',3.55,3.45,'hotel']
];
function wcArchitecturalStyle(f){
 const p=f.assetProfile||'',z=f.zone||'';
 const hash=(Math.imul(Math.round(f.x*1000),73856093)^Math.imul(Math.round(f.z*1000),19349663)^Math.imul((f.lotId??f.id)+1,83492791))>>>0;
 let family;
 if(p==='brick-house')family=1;
 else if(p==='stucco-house')family=2;
 else if(p==='townhouse'||p==='home')family=z==='coastal'?8:hash%3;
 else if(p==='office')family=5;
 else if(p==='hotel')family=9;
 else if(p==='warehouse'||p==='harbor')family=7;
 else if(p==='workshop'||p==='garage'||p==='race'||p==='bowling')family=6;
 else if(z==='coastal')family=8;
 else if(p==='apartment')family=4;
 else if(z==='downtown'&&p==='shop')family=hash%5===0?5:3;
 else if(p==='mixed-use')family=hash%2?3:4;
 else if(z==='residential')family=hash%3;
 else if(z==='industrial'||z==='port'||z==='airport')family=6+hash%2;
 else family=hash%6;
 const [source,bay,floor,trim]=WC_ARCH_FAMILIES[family],variant=(hash>>>7)%3,pattern=((hash>>>5)+Math.imul(f.lotId??0,5))%16;
 // A shared set of real source meshes/textures, with different spans, floor
 // heights, rhythm, trim and paint for each parcel. Never move a building.
 return {family,source,bay:bay+[0,-.18,.24][(hash>>>13)%3],floor:floor+[0,-.12,.15][(hash>>>17)%3],variant,pattern,trim,code:family*3+variant+1};
}
function wcLocalMassing(f){
 const arch=wcArchitecturalStyle(f),part={...f,arch,y:0,podium:true};
 if(f.h<26||Math.min(f.w,f.d)<6.2)return [part];
 const base=Math.min(15,Math.max(9,Math.round(f.h*.29/3)*3));
 const setback=Math.min(1.25,Math.max(.45,Math.min(f.w,f.d)*.13));
 return [{...part,h:base},{...f,arch,y:base,h:f.h-base,w:f.w-2*setback,d:f.d-2*setback,podium:false}];
}
// Authentic source-baked LOD for new-city only. Every tile is projected
// from original CC0 Poly Haven wall + window geometry and source textures.
// Not a procedural window shader: actual source frame/glass silhouette.
const wcTowerLODGPU=new Map();let wcTowerLODBytes=0;
function wcTowerShape(o){
 if(o.shapeOverride)return o.shapeOverride;
 if(o.arch)return wcArchShape(o);
 return [Math.max(1,Math.min(64,Math.round(o.w/3))),Math.max(1,Math.min(64,Math.round(o.d/3))),Math.max(1,Math.min(64,o.floors||Math.round(o.h/3)))];
}
function wcTowerSource(o){return o.source||o.arch?.source||(o.id%3===2?'factory':'urban');}
function wcTowerSeed(o){return Number.isFinite(o.seed)?o.seed:typeof wcAssetHash==='function'?wcAssetHash(o.x||0,o.z||0,76):.37;}
function wcTowerVariant(source,row,face,bay,seed,arch){const k=wcArchAlt(arch,bay,row,face,seed)?1:0;return -48-(source==='factory'?2:0)-k;}
// Medium distance façade relief: real source-derived frame mesh + exact
// source-baked wall/glass projection. Only camera-facing fallback bays use it.
// Existing near source and horizon budgets are independent and unchanged.
const wcMidFacadeGPU=new Map(),wcMidFacadeStats=new Map();let wcMidFacadeBytes=0,wcMidFacadeBudget=0,wcMidFacadeBuilds=0,wcMidFacadeUsed=0,wcMidFacadeLastDoorInset=false;
function wcMidFacadeBegin(){
 const rate=typeof fps==='number'&&fps>0?fps:60,pressure=rate<23?.38:rate<35?.64:1;
 wcMidFacadeBudget=Math.round((quality>=3?16000:quality===2?7000:4400)*pressure);
 wcMidFacadeBuilds=rate<23?1:2;wcMidFacadeUsed=0;
}
function wcMidSource(source,alt){
 const key=source+(alt?'_alt':'_mid');
 if(wcMidFacadeStats.has(key))return wcMidFacadeStats.get(key);
 const profile=wcSourcePaneProfile(source,alt),out={...profile,frames:profile.tris.length};
 wcMidFacadeStats.set(key,out);return out;
}
// Replace, never overlay, the old flat baked bay. Source's true opening
// dimensions and glass depth are measured from the original full GLTF.
function wcMidReliefBay(ctx){
 const {push,o,source,faceIndex,C,S,half,lo,hi,y0,y1,j,r,startFloor,k,mat,relief}=ctx;
 const alt=mat===-49||mat===-51,src=wcMidSource(source,alt),[left,right,bottom,top]=src.aperture;
 const worldDep=faceIndex%2?relief.depthX:relief.depthZ,
 ds=.85/worldDep,wall=-.175/worldDep,glass=(-.175+.85*src.frameZ)/worldDep,
 sx=(hi-lo)/3,sy=(y1-y0)/3;
 function p(x,y,z){const t=lo+(x+1.5)*sx,Y=y0+y*sy;return [S*(half+z)+C*t,Y,C*(half+z)-S*t];}
 function n(x,y,z){return [C*x+S*z,y,-S*x+C*z];}
 // Every baked texel retains exactly the XY projection used to create atlas
 // cells 11–14; C.b matches stable source glass lighting seed in flat LOD.
 function bakedUV(x,y){return [j+Math.max(.0002,Math.min(.9998,(x+1.5)/3)),-(startFloor+r+1)+Math.max(.0002,Math.min(.9998,1-y/3)),k];}
 const quad=(points,N,tag,uv)=>{
  const a=points[0],b=points[1],c=points[2],u=b.map((x,i)=>x-a[i]),v=c.map((x,i)=>x-a[i]),cross=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
  const order=cross.reduce((t,x,i)=>t+x*N[i],0)>=0?[0,1,2,0,2,3]:[0,2,1,0,3,2];
  for(const i of order)push(p(...points[i]),n(...N),uv(points[i]),tag);
 };
 function rect(x0,v0,x1,v1,z){quad([[x0,v0,z],[x1,v0,z],[x1,v1,z],[x0,v1,z]],[0,0,1],mat,P=>bakedUV(P[0],P[1]));}
 const isEntry=r===0&&faceIndex===relief.entryFace&&j===relief.entryBay;
 if(isEntry){
  // Registered accessible doorway has no window geometry. The real source
  // door is drawn at its exact old access coordinate, inset into this wall.
  quad([[-1.5,0,wall],[1.5,0,wall],[1.5,3,wall],[-1.5,3,wall]],[0,0,1],src.wallTag,P=>[(P[0]+1.5)/3,1-P[1]/3,0]);
 }else{
 // Four actual wall strips around measured source aperture: no baked wall
 // lies in front of recessed panes. The missing fine mullions remain in the
 // authentic z-buffer-baked texture at the real glass depth.
 // A recessed facing wall must meet an adjacent flat side without a
 // thin projecting fin. Source-textured solid corner returns close it.
 const tangentDim=faceIndex%2?relief.depthZ:relief.depthX,pad=Math.min(.22,.54/Math.max(.5,(hi-lo)*tangentDim)),front=-.008/worldDep;
 const qL=j===0?pad:0,qR=j===ctx.faceBays-1?pad:0;
 const cornerUV=P=>[(P[0]+1.5+(P[2]-wall)*worldDep)/3,1-P[1]/3,0];
 if(qL){
  rect(-1.5,0,-1.5+qL,3,front);const X=-1.5+qL;
  quad([[X,0,front],[X,0,wall],[X,3,wall],[X,3,front]],[1,0,0],src.wallTag,cornerUV);
 }
 if(qR){
  rect(1.5-qR,0,1.5,3,front);const X=1.5-qR;
  quad([[X,0,front],[X,3,front],[X,3,wall],[X,0,wall]],[-1,0,0],src.wallTag,cornerUV);
 }
 rect(-1.5+qL,0,left,3,wall);rect(right,0,1.5-qR,3,wall);rect(left,0,right,bottom,wall);rect(left,top,right,3,wall);
 // The exact source pane/frame partition below closes the aperture.
 const sideUV=P=>[(P[0]+1.5+(P[2]-wall)*worldDep)/3,1-P[1]/3,0];
 const vertUV=P=>[(P[0]+1.5)/3,1-(P[1]+(P[2]-wall)*worldDep)/3,0];
 // Real wall aperture returns use the original plaster/brick UV material,
 // never a stretched baked glass texel on the reveal side.
 quad([[left,bottom,wall],[left,top,wall],[left,top,glass],[left,bottom,glass]],[1,0,0],src.wallTag,sideUV);
 quad([[right,bottom,wall],[right,bottom,glass],[right,top,glass],[right,top,wall]],[-1,0,0],src.wallTag,sideUV);
 quad([[left,bottom,wall],[left,bottom,glass],[right,bottom,glass],[right,bottom,wall]],[0,1,0],src.wallTag,vertUV);
 quad([[left,top,wall],[right,top,wall],[right,top,glass],[left,top,glass]],[0,-1,0],src.wallTag,vertUV);
 // Full source pane polygons and disjoint projected opaque frames.
 // No collapsed random triangle samples or overlapping rectangular glass.
 for(const tri of (relief.compact?src.compact:src.tris)){
  const N=tri[3],nn=[N[0]/sx,N[1]/sy,N[2]/ds],L=Math.hypot(...nn)||1;
  for(let i=0;i<3;i++){const [x,y,z]=tri[i];push(p(x,y,wall+z*ds),n(nn[0]/L,nn[1]/L,nn[2]/L),bakedUV(x,y),mat);}
 }

 }
 // Genuine sourced cornice profile at the real roof only (not each storey).
 if(r===relief.totalFloors-1&&!o.noRoof){
  const c=wcFacadeSource(source+'_whole_cornice'),tag=source==='factory'?-46:-45;
  for(let i=0;i<c.length;i+=10){
   const x=c[i],y=2.78+c[i+1]*.92,z=(-.065+c[i+2]*.75)/worldDep,
    nn=[c[i+3]/sx,c[i+4]/sy,c[i+5]/ds],L=Math.hypot(...nn)||1;
   push(p(x,y,z),n(nn[0]/L,nn[1]/L,nn[2]/L),[c[i+6],c[i+7],0],tag);
  }
 }
}
// Count only incremental geometry above the pre-existing flat baked mesh.
function wcMidReliefCost(o,shape,mask,lo,hi,entryFace=-1,entryBay=-1,compact=false){
 const [cols,rows,floors]=shape,source=wcTowerSource(o),seed=Math.floor(wcTowerSeed(o)*8)/8+.03125,off=o.floorOffset||0;
 let cost=0;
 for(let f=0;f<4;f++)if(mask&(1<<f)){
  const nb=f%2?rows:cols;
  for(let r=lo;r<hi;r++)for(let j=0;j<nb;j++){
   const tag=wcTowerVariant(source,r+off,f,j,seed,o.arch),alt=tag===-49||tag===-51;
   // 18 physical surround tris replacing 2 flat tris, plus real source frame.
   if(!(r===0&&f===entryFace&&j===entryBay))cost+=16+(compact?2:wcMidSource(source,alt).frames)+(j===0?4:0)+(j===nb-1?4:0);
   if(r===floors-1&&!o.noRoof)cost+=wcFacadeSource(source+'_whole_cornice').length/30;
  }
 }
 return cost;
}
function wcMidReliefPlan(o,eye){
 if(!eye||wcMidFacadeBudget<100||Math.min(o.w,o.d)<2.7)return null;
 const shape=wcTowerShape(o),[cols,rows,F]=shape,dx=eye[0]-o.x,dz=eye[2]-o.z,c=Math.cos(o.a||0),s=Math.sin(o.a||0),lx=c*dx-s*dz,lz=s*dx+c*dz,
 dist=Math.hypot(Math.max(0,Math.abs(lx)-o.w/2),Math.max(0,Math.abs(lz)-o.d/2)),
 vd=Math.max(0,(o.y||0)-eye[1],eye[1]-((o.y||0)+o.h));
 if(Math.hypot(dist,vd)>(quality>=3?88:quality===2?65:46))return null;
 const fz=lz>=0?0:2,fx=lx>=0?1:3,
 // Compare viewing angle to actual side planes, not arbitrary orientations.
 wx=Math.abs(lx)/Math.max(1,o.w/2),wz=Math.abs(lz)/Math.max(1,o.d/2),
 primary=wx>wz?fx:fz,secondary=wx>wz?fz:fx,
 dual=Math.min(wx,wz)>Math.max(wx,wz)*.34,fh=o.h/F,ey=Math.max(0,Math.min(o.h,eye[1]-(o.y||0)));
 // At medium range only the most visible vertical band gets real relief.
 // Distant upper storeys keep exact source-baked LOD.
 const maxRows=Math.min(F,quality>=3?5:quality===2?3:2),row=Math.floor(ey/fh),[entryFace,entryBay]=o.podium&&o.wcEntry&&typeof wcFacadeEntryBay==='function'?wcFacadeEntryBay({...o,entry:o.wcEntry},o.x,o.z,cols,rows,o.w/(cols*3),o.d/(rows*3)):[-1,-1];
 // A factory source grid is practically flat at the source's depth.
 // For distant/high-storey faces use the exact projected source bake in
 // a true physical aperture rather than costly invisible subdivisions.
 const compactFirst=(quality<2&&dist>7)||quality===2||Math.hypot(dist,vd)>38||o.y>eye[1]+8||(wcTowerSource(o)==='factory'&&dist>24);
 for(let count=maxRows;count>=1;count--){
  const lo=Math.max(0,Math.min(F-count,row-Math.floor(count/2))),hi=lo+count;
  for(const mask of (dual?[(1<<primary)|(1<<secondary),1<<primary]:[1<<primary]))for(const compact of (compactFirst?[true]:[false,true])){
   const cost=wcMidReliefCost(o,shape,mask,lo,hi,entryFace,entryBay,compact);
   if(cost<=wcMidFacadeBudget){
    return {shape,mask,lo,hi,cost,compact,totalFloors:F,entryFace,entryBay,depthX:Math.max(2.5,Math.round(o.w*4)/4),depthZ:Math.max(2.5,Math.round(o.d*4)/4)};
   }
  }
 }
 return null;
}
function wcMidReliefBuffer(o,plan){
 const [cols,rows,floors]=plan.shape,source=wcTowerSource(o),seed=Math.floor(wcTowerSeed(o)*8)/8+.03125,off=o.floorOffset||0,
 key=[source,cols,rows,floors,Math.floor(seed*8),off,plan.mask,plan.lo,plan.hi,plan.compact?1:0,plan.depthX,plan.depthZ,plan.entryFace,plan.entryBay,o.noRoof?1:0,o.arch?.code||0,o.arch?.pattern||0].join(':');
 let mesh=wcMidFacadeGPU.get(key);
 if(mesh){wcMidFacadeGPU.delete(key);wcMidFacadeGPU.set(key,mesh);return mesh;}
 if(wcMidFacadeBuilds<=0)return null;wcMidFacadeBuilds--;
 const v=[];wcTowerLODEmit(v,{x:0,y:0,z:0,a:0,w:1,d:1,h:1,source,seed,floors,cols,rows,floorOffset:off,shapeOverride:[cols,rows,floors],relief:plan,noRoof:o.noRoof,arch:o.arch},false);
 const a=new Float32Array(v),baseTris=4*(cols+rows)*floors+2,extra=a.length/30-baseTris;
 if(extra>plan.cost||extra>wcMidFacadeBudget)return null;
 const b=gl.createBuffer();if(!b)return null;gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,a,gl.STATIC_DRAW);bound=null;
 mesh={b,n:a.length/10,bytes:a.byteLength,extra};wcMidFacadeGPU.set(key,mesh);wcMidFacadeBytes+=mesh.bytes;
 while(wcMidFacadeGPU.size>12||(wcMidFacadeBytes>6000000&&wcMidFacadeGPU.size>1)){
  const [k,v]=wcMidFacadeGPU.entries().next().value;gl.deleteBuffer(v.b);if(bound===v)bound=null;wcMidFacadeBytes-=v.bytes;wcMidFacadeGPU.delete(k);
 }
 return mesh;
}
function wcMidReliefDraw(o,col,eye){
 const plan=wcMidReliefPlan(o,eye);if(!plan)return false;const model=wcMidReliefBuffer(o,plan);
 if(!model||model.extra>wcMidFacadeBudget)return false;
 wcMidFacadeBudget-=model.extra;wcMidFacadeUsed+=model.extra;wcMidFacadeLastDoorInset=plan.lo===0&&plan.entryFace>=0&&!!(plan.mask&(1<<plan.entryFace));
 draw(model,o.x,o.y||0,o.z,o.a||0,col,[o.w,o.h,o.d]);return true;
}

function wcTowerLODEmit(out,o,coarse=false){
 const [cols,rows,floors]=wcTowerShape(o),source=wcTowerSource(o),seed=Math.floor(wcTowerSeed(o)*8)/8+.03125,startFloor=o.floorOffset||0,c=Math.cos(o.a||0),s=Math.sin(o.a||0);
 const W=o.w,D=o.d,H=o.h,Y=o.y||0,X=o.x||0,Z=o.z||0;
 const push=(p,N,uv,tag)=>{const [x,y,z]=p,[nx,ny,nz]=N;out.push(X+c*x+s*z,Y+y,Z-s*x+c*z,c*nx+s*nz,ny,-s*nx+c*nz,...uv,wcArchTag(tag,o.arch));};
 // Per-bay triangles in visible individual towers avoid fract derivatives
 // across window seams; horizon batch is only 8 side tris per building part.
 for(let f=0;f<4;f++){
  const h=f*Math.PI/2,C=Math.cos(h),S=Math.sin(h),span=f%2?D:W,dep=f%2?W:D,nb=f%2?rows:cols,
   half=Math.max(.02,dep/2-(o.arch?(o.shapeOverride?.018:.10):(o.shapeOverride?0:.012))),n=[S,0,C];
  function point(t,y){return [S*half+C*t,y,C*half-S*t];}
  function face(lo,hi,y0,y1,U,V,mat,k,u0=0,v0=0){
   const a=point(lo,y0),b=point(hi,y0),d=point(hi,y1),e=point(lo,y1);
   // glTF atlas rows are top-left; V descends with increasing world height.
   const uv0=[u0+.0002,v0+V-.0002,k],uv1=[u0+U-.0002,v0+V-.0002,k],uv2=[u0+U-.0002,v0+.0002,k],uv3=[u0+.0002,v0+.0002,k];
   for(const [p,uv] of [[a,uv0],[b,uv1],[d,uv2],[a,uv0],[d,uv2],[e,uv3]])push(p,n,uv,mat);
  }
  const k=(seed+.073*f)%1;
  if(coarse){
   face(-span/2,span/2,0,H,nb,floors,wcTowerVariant(source,startFloor,f,0,seed,o.arch),k,0,-startFloor-floors);
  }else{
   for(let r=0;r<floors;r++)for(let j=0;j<nb;j++){
    const lo=span*(j/nb-.5),hi=span*((j+1)/nb-.5),y0=H*r/floors,y1=H*(r+1)/floors;
    const mat=wcTowerVariant(source,r+startFloor,f,j,seed,o.arch),relief=o.relief;
    if(relief&&(relief.mask&(1<<f))&&r>=relief.lo&&r<relief.hi)wcMidReliefBay({push,o,source,faceIndex:f,C,S,half,lo,hi,y0,y1,j,r,startFloor,k,mat,relief,faceBays:nb});
    else face(lo,hi,y0,y1,1,1,mat,k,j,-(startFloor+r+1));
   }
  }
 }
 // Solid roof remains actual building dimensions, no extra collision height.
 const a=[-W/2,H,-D/2],b=[W/2,H,-D/2],d=[W/2,H,D/2],e=[-W/2,H,D/2],roof=[.39,.38,.36],top=[0,1,0];
 for(const p of [a,e,d,a,d,b])push(p,top,roof,33.5);
}
function wcTowerLODAppend(b,o,col,coarse=true){
 wcTowerLODEmit(b.v,o,coarse);return b;
}
function wcTowerLODBuffer(o){
 const [cols,rows,floors]=wcTowerShape(o),source=wcTowerSource(o),
 seed=Math.floor(wcTowerSeed(o)*8)/8+.03125,off=(o.floorOffset||0)%18;
 const key=[source,cols,rows,floors,Math.floor(seed*8),off,o.arch?.code||0,o.arch?.pattern||0].join(':');
 let mesh=wcTowerLODGPU.get(key);
 if(mesh){wcTowerLODGPU.delete(key);wcTowerLODGPU.set(key,mesh);return mesh;}
 // Build in normalized building-local coordinates; actual instance scale
 // retains exact old footprint, total height and source bay aspect.
 const v=[];wcTowerLODEmit(v,{x:0,y:0,z:0,a:0,w:1,d:1,h:1,source,seed,floors,cols,rows,floorOffset:off,shapeOverride:[cols,rows,floors],arch:o.arch},false);
 const a=new Float32Array(v),b=gl.createBuffer();if(!b)return null;
 gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,a,gl.STATIC_DRAW);bound=null;
 mesh={b,n:a.length/10,bytes:a.byteLength};wcTowerLODGPU.set(key,mesh);wcTowerLODBytes+=mesh.bytes;
 while(wcTowerLODGPU.size>48||(wcTowerLODBytes>8000000&&wcTowerLODGPU.size>1)){
  const [k,v]=wcTowerLODGPU.entries().next().value;gl.deleteBuffer(v.b);if(bound===v)bound=null;wcTowerLODBytes-=v.bytes;wcTowerLODGPU.delete(k);
 }
 return mesh;
}
function wcTowerLODDraw(o,col=white,eye=null){
 wcMidFacadeLastDoorInset=false;
 if(eye&&wcMidReliefDraw(o,col,eye))return true;
 const mesh=wcTowerLODBuffer(o);if(!mesh)return false;
 draw(mesh,o.x,o.y||0,o.z,o.a||0,col,[o.w,o.h,o.d]);return true;
}

function wcLocalBox(b,o,col){
 if(wcLocalNewCityActive())return wcTowerLODAppend(b,o,col,true);
 const c=Math.cos(o.a),s=Math.sin(o.a),p=(x,y,z)=>[o.x+c*x+s*z,y+(o.y||0),o.z-s*x+c*z],w=o.w/2,d=o.d/2,h=o.h;
 const A=p(-w,0,-d),B=p(w,0,-d),C=p(w,0,d),D=p(-w,0,d),E=p(-w,h,-d),F=p(w,h,-d),G=p(w,h,d),H=p(-w,h,d);
 const [,baseMat,roof]=wcLocalPalette(o.id),mat=wcLocalNewCityActive()?2+(o.id%3)*.1:baseMat;b.quad(D,C,G,H,col,mat);b.quad(B,A,E,F,col,mat);b.quad(A,D,H,E,col,mat);b.quad(C,B,F,G,col,mat);b.quad(E,H,G,F,roof,33.5);
}
// New city only: actual road-distance band repairs absent sidewalk seams.
// Existing main sidewalk slabs and curb collisions remain authoritative.
function wcLocalPavingSample(t,x,z){
 let edge=Infinity,y=0;
 for(const r of t.wcRoadMaskAt(x,z)){if(r.src.bridge||r.src.airport||r.l<.01)continue;
  const q=Math.max(0,Math.min(1,((x-r.a[0])*r.dx+(z-r.a[1])*r.dz)/r.l)),d=Math.hypot(x-r.a[0]-q*r.dx,z-r.a[1]-q*r.dz)-r.w/2;
  if(d<edge){edge=d;y=r.src.heights[0]*(1-q)+r.src.heights[1]*q;}
 }
 return [edge,y];
}
function wcLocalPavingClip(poly,limit,above){
 const out=[];for(let i=0;i<poly.length;i++){const a=poly[i],b=poly[(i+1)%poly.length],A=above?a[2]>=limit:a[2]<=limit,B=above?b[2]>=limit:b[2]<=limit;
  if(A)out.push(a);if(A!==B){const d=b[2]-a[2],f=Math.abs(d)<1e-8?0:(limit-a[2])/d;out.push([a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f,limit,a[3]+(b[3]-a[3])*f]);}
 }return out;
}
function wcLocalPavingRecord(t,ring){
 if(!wcLocalNewCityActive())return;
 const g=t.wcWalkMain||(t.wcWalkMain=new Map()),P=ring.map(p=>[p[0],p[2]]),bb=[Math.min(...P.map(p=>p[0])),Math.min(...P.map(p=>p[1])),Math.max(...P.map(p=>p[0])),Math.max(...P.map(p=>p[1]))];
 for(let i=Math.floor(bb[0]/4);i<=Math.floor(bb[2]/4);i++)for(let j=Math.floor(bb[1]/4);j<=Math.floor(bb[3]/4);j++){const k=i+','+j;if(!g.has(k))g.set(k,[]);g.get(k).push(P);}
}
function wcLocalPavingFill(b,t,bounds){
 if(!wcLocalNewCityActive())return;
 const cell=.5,B=t.bounds,S=t.wcWalkFillSeen||(t.wcWalkFillSeen=new Set()),cache=t.wcWalkFillCache||(t.wcWalkFillCache=new Map());
 const sample=(i,j)=>{const k=i+','+j;if(cache.has(k))return cache.get(k);const x=i*cell,z=j*cell,[d,y]=wcLocalPavingSample(t,x,z);const r=[x,z,Number.isFinite(d)?d:20,y];cache.set(k,r);return r;};
 const h=(p)=>[p[0],p[3]+WC_LOCAL_CURB-.009,p[1]];
 const validCache=t.wcWalkValid||(t.wcWalkValid=new Map());
 const covered=(x,z)=>(t.wcWalkMain?.get(Math.floor(x/4)+','+Math.floor(z/4))||[]).some(P=>wcPointRing(x,z,P));
 const valid=(x,z)=>{const k=Math.round(x*1000)+','+Math.round(z*1000);if(validCache.has(k))return validCache.get(k);const [edge]=wcLocalPavingSample(t,x,z),ok=edge>=.035&&edge<=WC_LOCAL_SIDEWALK+.08&&wcLocalOnLand(t,x,z)&&!wcLocalReserved(x,z)&&!t.wcWalkBuildingAt?.(x,z);validCache.set(k,ok);return ok;};
 const col=[.55,.54,.51];
 for(let i=Math.ceil(Math.max(B[0],bounds[0])/cell-.0001);(i+1)*cell<=Math.min(B[2],bounds[2])+cell+.0001;i++)for(let j=Math.ceil(Math.max(B[1],bounds[1])/cell-.0001);(j+1)*cell<=Math.min(B[3],bounds[3])+cell+.0001;j++){
  const x=i*cell,z=j*cell;if(x<B[0]||x+cell>B[2]+.0001||z<B[1]||z+cell>B[3]+.0001)continue;
  const key=i+','+j;if(S.has(key))continue;S.add(key);
  if(covered(x+cell*.5,z+cell*.5)&&[[.03,.03],[.03,.97],[.97,.03],[.97,.97]].every(([u,v])=>covered(x+cell*u,z+cell*v)))continue;
  const a=sample(i,j),c=sample(i+1,j+1),q=sample(i+1,j),p=sample(i,j+1);
  if(Math.min(a[2],c[2],q[2],p[2])>WC_LOCAL_SIDEWALK+.35||Math.max(a[2],c[2],q[2],p[2])<-.07)continue;
  for(const tri of [[a,p,c],[a,c,q]]){
   // Conservative clearance prevents any triangle covering the carriageway.
   const ring=wcLocalPavingClip(wcLocalPavingClip(tri,.145,true),WC_LOCAL_SIDEWALK+.025,false);
   if(ring.length<3)continue;
   for(let k=1;k+1<ring.length;k++){
    const T=[ring[0],ring[k],ring[k+1]],cX=T.reduce((v,p)=>v+p[0],0)/3,cZ=T.reduce((v,p)=>v+p[1],0)/3;
    if(!valid(cX,cZ)||T.some((p,l)=>{const q=T[(l+1)%3];return !valid(p[0],p[1])||!valid((p[0]+q[0])/2,(p[1]+q[1])/2);} ))continue;
    b.tri(h(T[0]),h(T[1]),h(T[2]),col,9.65);
    t.wcPavingAudit.seamTriangles++;
   }
  }
 }
}
function wcLocalPavingNodeFills(b,t){
 if(!wcLocalNewCityActive())return;
 for(const B of t.wcWalkSkipped||[])wcLocalPavingFill(b,t,B);
 for(const rows of t.wcJunctionNodes.values()){
  if(rows.length<2)continue;
  if(rows.length===2&&Math.abs(rows[0].w-rows[1].w)<.015&&rows[0].ux*rows[1].ux+rows[0].uz*rows[1].uz<-.9997)continue;
  const v=rows.slice().sort((a,b)=>Math.atan2(a.uz,a.ux)-Math.atan2(b.uz,b.ux)),[x,z]=v[0].p;
  // Only short sector wedges between adjacent real curb offset endpoints,
  // not a large square around every tiny curve node.
  for(let i=0;i<v.length;i++){const A=v[i],B=v[(i+1)%v.length],P=[];
   for(const [q,side] of [[A,1],[B,-1]])for(const radius of [q.w*.5,q.w*.5+WC_LOCAL_SIDEWALK])P.push([x-q.uz*side*radius,z+q.ux*side*radius]);
   wcLocalPavingFill(b,t,[Math.min(...P.map(p=>p[0]))-.45,Math.min(...P.map(p=>p[1]))-.45,Math.max(...P.map(p=>p[0]))+.45,Math.max(...P.map(p=>p[1]))+.45]);
  }
 }
 // Free scratch state after geometry emission; it never becomes a collision grid.
 t.wcWalkFillSeen=null;t.wcWalkFillCache=null;t.wcWalkValid=null;t.wcWalkSkipped=null;t.wcWalkMain=null;
}
function wcLocalFrontageClip(poly,axis,limit,above){
 const out=[];for(let i=0;i<poly.length;i++){const a=poly[i],b=poly[(i+1)%poly.length],A=above?a[axis]>=limit:a[axis]<=limit,B=above?b[axis]>=limit:b[axis]<=limit;if(A)out.push(a);if(A!==B){const f=(limit-a[axis])/(b[axis]-a[axis]);out.push([a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f]);}}return out;
}
function wcLocalFrontageAdd(b,t,ring,heightAt){
 const B=t.bounds;let P=ring;for(const [axis,limit,above] of [[0,B[0],true],[0,B[2],false],[1,B[1],true],[1,B[3],false]]){P=wcLocalFrontageClip(P,axis,limit,above);if(P.length<3)return false;}
 // Continuous paved forecourt, graded between the real sidewalk and the door.
 // A tiny overlap under the original slab prevents a visible grass seam.
 const h=p=>[p[0],heightAt(p[0],p[1]),p[1]],col=[.55,.54,.51];
 // Source road mask is authoritative even when a wider face spans several
 // spatial index cells. Reject a polygon if a point could encroach on the curb band.
 for(let i=1;i+1<P.length;i++){const T=[P[0],P[i],P[i+1]],X=T.reduce((a,p)=>a+p[0],0)/3,Z=T.reduce((a,p)=>a+p[1],0)/3;if(wcLocalRoadClearance(t,X,Z)<1.9||T.some(p=>wcLocalRoadClearance(t,p[0],p[1])<1.86))return false;}
 for(let i=1;i+1<P.length;i++){
  const A=h(P[0]),B=h(P[i]),C=h(P[i+1]);
  // x-z counterclockwise rings point DOWN in the game's Y-up convention.
  // Choose an upward normal so the original scan, BRDF and sunlight match the sidewalk.
  const ny=(B[2]-A[2])*(C[0]-A[0])-(B[0]-A[0])*(C[2]-A[2]);
  if(ny>0)b.tri(A,B,C,col,9.65);else if(ny<0)b.tri(A,C,B,col,9.65);
 }
 const bb=[Math.min(...P.map(p=>p[0])),Math.min(...P.map(p=>p[1])),Math.max(...P.map(p=>p[0])),Math.max(...P.map(p=>p[1]))],o={ring:P,b:bb,heights:P.map(p=>heightAt(p[0],p[1]))};
 const g=t.wcFrontageGrid;for(let i=Math.floor(bb[0]/8);i<=Math.floor(bb[2]/8);i++)for(let j=Math.floor(bb[1]/8);j<=Math.floor(bb[3]/8);j++){const k=i+','+j;if(!g.has(k))g.set(k,[]);g.get(k).push(o);}
 t.wcPavingAudit.frontagePolygons++;return true;
}
function wcLocalFrontagePaving(b,t,near,roadLookup){
 if(!wcLocalNewCityActive())return;
 t.wcFrontageGrid=new Map();const grid=t.wcFrontageGrid;
 const rows=(x,z)=>grid.get(Math.floor(x/8)+','+Math.floor(z/8))||[];
 t.wcPavedFrontAt=(x,z)=>rows(x,z).some(o=>x>=o.b[0]-.01&&x<=o.b[2]+.01&&z>=o.b[1]-.01&&z<=o.b[3]+.01&&wcPointRing(x,z,o.ring));
 // Exact same triangulated height as the visible forecourt, not a second
 // guessed plane. This keeps pedestrians and players grounded on the ramp.
 t.wcFrontageHeightAt=(x,z)=>{let top=null;for(const o of rows(x,z)){
  if(x<o.b[0]-.001||x>o.b[2]+.001||z<o.b[1]-.001||z>o.b[3]+.001)continue;
  const A=o.ring[0];for(let i=1;i+1<o.ring.length;i++){
   const B=o.ring[i],C=o.ring[i+1],dx=B[0]-A[0],dz=B[1]-A[1],ex=C[0]-A[0],ez=C[1]-A[1],det=dx*ez-dz*ex;
   if(Math.abs(det)<1e-10)continue;const u=((x-A[0])*ez-(z-A[1])*ex)/det,v=(dx*(z-A[1])-dz*(x-A[0]))/det;
   if(u>=-.00001&&v>=-.00001&&u+v<=1.00001){const y=o.heights[0]*(1-u-v)+o.heights[i]*u+o.heights[i+1]*v;top=top===null?y:Math.max(top,y);}
  }
 }return top;};
 for(const f of t.buildings){
  if(f.b[2]+5<t.bounds[0]||f.b[0]-5>t.bounds[2]||f.b[3]+5<t.bounds[1]||f.b[1]-5>t.bounds[3])continue;
  const edges=wcRectEdges(f),roads=roadLookup(f.x,f.z).filter(r=>!r.src.bridge&&!r.src.airport);
  const close=near(f.x,f.z,Math.max(f.w,f.d)*.65+5).filter(o=>o!==f);
  const other=(x,z)=>close.some(o=>x>=o.b[0]&&x<=o.b[2]&&z>=o.b[1]&&z<=o.b[3]&&wcPointRing(x,z,o.rings[0]));
  const reservedNear=wcLocalReserved(f.x,f.z,Math.max(f.w,f.d)*.75+5);
  const clear=(x,z)=>wcLocalOnLand(t,x,z)&&(!reservedNear||!wcLocalReserved(x,z))&&!other(x,z);
  const e=f.wcEntry||(!f.owned?wcChooseEntry(edges,roads,(x,z)=>clear(x,z)&&wcLocalRoadClearance(t,x,z)>=.15,f.a):null);
  if(!e)continue;const edge=edges.find(o=>o.edge===e.edge);if(!edge||edge.w<1.6)continue;
  const nx=Math.sin(edge.a),nz=Math.cos(edge.a),ux=Math.cos(edge.a),uz=-Math.sin(edge.a),rayCache=new Map();
  // One outward ray from the actual registered street-facing face. Do not pave
  // a rear garden, park, distant setback, another lot, or any roadway.
  function dist(x,z){let d=Infinity;for(const r of roadLookup(x,z))d=Math.min(d,wcRoadDistance(x,z,r)-r.w/2);return d;}
  function ray(off,limit){
   const key=off.toFixed(3)+','+limit;if(rayCache.has(key))return rayCache.get(key);
   const report=v=>{rayCache.set(key,v);return v;};
   const x=edge.x+ux*off,z=edge.z+uz*off,first=dist(x,z);
   if(first<WC_LOCAL_SIDEWALK-.035||first>WC_LOCAL_SIDEWALK+limit+.08)return report(null);
   if(!clear(x+nx*.035,z+nz*.035))return report(null);
   if(first<=WC_LOCAL_SIDEWALK+.035)return report({base:[x-nx*.045,z-nz*.045],end:[x+nx*.035,z+nz*.035],d:.035});
   let prior=first,last=0;
   // Signed distance to the source road decreases continuously along the
   // chosen frontage. Coarse safe brackets then five bisection steps.
   for(let D=.48;last<limit-.0001;D+=.48){D=Math.min(D,limit);const X=x+nx*D,Z=z+nz*D,d=dist(X,Z);
    if(!clear(X,Z)||!clear(x+nx*(last+D)*.5,z+nz*(last+D)*.5)||d<.10)return report(null);
    if(d<=WC_LOCAL_SIDEWALK+.015&&prior>d){let lo=last,hi=D;for(let j=0;j<5;j++){const v=(lo+hi)*.5;if(dist(x+nx*v,z+nz*v)>WC_LOCAL_SIDEWALK)lo=v;else hi=v;}const end=hi+.025;return report({base:[x-nx*.045,z-nz*.045],end:[x+nx*end,z+nz*end],d:end});}
    prior=d;last=D;
   }return report(null);
  }
  function strip(lo,hi,limit){
   const A=ray(lo,limit),B=ray(hi,limit),C=ray((lo+hi)/2,limit);
   if(!A||!B||!C||Math.abs(A.d-B.d)>1.05||Math.max(A.d,B.d,C.d)<.07)return false;
   const P=[A.base,B.base,B.end,A.end];
   // Intermediate samples catch a neighbour footprint or reserved boundary.
   for(const u of [.25,.5,.75])for(const k of [.15,.52,.86]){const x=(A.base[0]*(1-u)+B.base[0]*u)*(1-k)+(A.end[0]*(1-u)+B.end[0]*u)*k,z=(A.base[1]*(1-u)+B.base[1]*u)*(1-k)+(A.end[1]*(1-u)+B.end[1]*u)*k;if(!clear(x,z)||dist(x,z)<WC_LOCAL_SIDEWALK-.10)return false;}
   const ay=wcLocalPavingSample(t,A.end[0],A.end[1])[1]+WC_LOCAL_CURB-.005,
         by=wcLocalPavingSample(t,B.end[0],B.end[1])[1]+WC_LOCAL_CURB-.005;
   const heightAt=(x,z)=>{const u=Math.max(0,Math.min(1,((x-A.base[0])*ux+(z-A.base[1])*uz)/(hi-lo)));
     const ox=A.base[0]*(1-u)+B.base[0]*u,oz=A.base[1]*(1-u)+B.base[1]*u,
       d=(A.d+.045)*(1-u)+(B.d+.045)*u,k=Math.max(0,Math.min(1,((x-ox)*nx+(z-oz)*nz)/Math.max(.04,d)));
     return .011+(ay*(1-u)+by*u-.011)*k;};
   return wcLocalFrontageAdd(b,t,P,heightAt);
  }
  // Dense attached streetwalls get short contiguous forecourt paving. For a
  // larger setback, only a real entry path (~1.4m wide) may be paved.
  const half=edge.w*.5-.035,count=Math.max(1,Math.ceil(half*2/1.85));
  const dense=f.h>=8.5&&f.w>=7,limit=dense?3.2:2.4;
  const fill=(lo,hi,depth)=>{if(strip(lo,hi,limit))return 1;if(depth>=2||hi-lo<.44)return 0;const m=(lo+hi)*.5;if(!ray(lo,limit)&&!ray(m,limit)&&!ray(hi,limit))return 0;return fill(lo,m,depth+1)+fill(m,hi,depth+1);};
  let n=0;for(let i=0;i<count;i++)n+=fill(-half+2*half*i/count,-half+2*half*(i+1)/count,0);
  if(!n){const off=e.offset||0,lo=Math.max(-half,off-.72),hi=Math.min(half,off+.72);if(hi-lo>.6)strip(lo,hi,4.2);}
 }
}

function wcLocalRoadMesh(b,r,t){
 if(r.airport)return;const [A,B]=r.points,dx=B[0]-A[0],dz=B[1]-A[1],L=Math.hypot(dx,dz);if(L<.01)return;
 const nx=-dz/L,nz=dx/L,[ay,by]=r.heights,layer=.0005+wcAssetHash(A[0],A[1],141)*.0025,p=(q,y,o)=>[q[0]+nx*o,y+layer,q[1]+nz*o],at=k=>[A[0]+dx*k,A[1]+dz*k],height=k=>ay+(by-ay)*k;
 const strip=(lo,hi,add,col,mat,from=0,to=1)=>b.quad(p(at(from),height(from)+add,lo),p(at(from),height(from)+add,hi),p(at(to),height(to)+add,hi),p(at(to),height(to)+add,lo),col,mat);
 // Trim each approach at the matching source-network node. The join polygon
 // below owns the intersection surface; crossing strips never stack coplanarly.
 const getTrim=(p,ux,uz)=>{const a=t?.wcJunctionNodes?.get(p.map(v=>v.toFixed(2)).join(','));if(!a||a.length<2)return 0;const q=a.find(o=>o.ux*ux+o.uz*uz>.995&&Math.abs(o.w-r.w)<.01);return q?.trim||0;},first=getTrim(A,dx/L,dz/L),last=getTrim(B,-dx/L,-dz/L);
 if(first+last<L-.001)strip(-r.w/2,r.w/2,0,wcLocalNewCityActive()?[.34,.35,.36]:[.215,.23,.245],wcLocalNewCityActive()?32.05:32,first/L,1-last/L);
 if(!r.bridge){
  // Paving slabs and real curbs run on both sides, but stop before intersecting asphalt.
  const count=Math.max(1,Math.ceil(L/2.2));for(const side of [-1,1])for(let i=0;i<count;i++){
   const from=i/count,to=(i+1)/count,mid=at((from+to)/2),k=side*r.w/2,o=k+side*WC_LOCAL_SIDEWALK;
   if(t&&[.48,1.48].some(v=>wcLocalRoadClearance(t,mid[0]+nx*(k+side*v),mid[1]+nz*(k+side*v))<.17)){
    if(wcLocalNewCityActive()){const q=[p(at(from),0,k),p(at(from),0,o),p(at(to),0,k),p(at(to),0,o)];(t.wcWalkSkipped||(t.wcWalkSkipped=[])).push([Math.min(...q.map(a=>a[0]))-.3,Math.min(...q.map(a=>a[2]))-.3,Math.max(...q.map(a=>a[0]))+.3,Math.max(...q.map(a=>a[2]))+.3]);}
    continue;
   }
   const q=wcAssetHash(mid[0],mid[1],72),col=[.53+q*.055,.52+q*.05,.48+q*.045];
   strip(Math.min(k,o),Math.max(k,o),WC_LOCAL_CURB,col,wcLocalNewCityActive()?9.65:9.6,from,to);
   if(wcLocalNewCityActive()){
    wcLocalPavingRecord(t,[p(at(from),0,k),p(at(from),0,o),p(at(to),0,o),p(at(to),0,k)]);
    // Distinct scanned-concrete curb cap inside the existing sidewalk, without
    // changing the carriageway mesh, road width, sidewalk height or collision.
    const inner=k+side*.155,capClear=[from,(from+to)/2,to].every(v=>{const P=at(v);return !t||wcLocalRoadClearance(t,P[0]+nx*(k+side*.075),P[1]+nz*(k+side*.075))>=-.015;});if(capClear)strip(Math.min(k,inner),Math.max(k,inner),WC_LOCAL_CURB+.0028,[.59,.57,.53],33.55,from,to);
   }
   b.quad(p(at(from),height(from),k),p(at(to),height(to),k),p(at(to),height(to)+WC_LOCAL_CURB,k),p(at(from),height(from)+WC_LOCAL_CURB,k),[.48,.47,.44],33.5);
   b.quad(p(at(to),0,o),p(at(from),0,o),p(at(from),height(from)+WC_LOCAL_CURB,o),p(at(to),height(to)+WC_LOCAL_CURB,o),[.44,.43,.40],33.5);
   // Thin slab joints are a true material strip, not a crack or hole in the sidewalk.
   const u=Math.min(to,from+.022/L);if(i>0)strip(Math.min(k,o),Math.max(k,o),WC_LOCAL_CURB+.001,[.42,.42,.39],wcLocalNewCityActive()?9.67:9.6,from,u);if(wcLocalNewCityActive()){const m=(k+o)/2;strip(m-.008,m+.008,WC_LOCAL_CURB+.0015,[.36,.35,.33],9.67,from,to);}
  }
 }else for(const side of [-1,1]){const k=side*r.w/2;strip(Math.min(k,k+side*.13),Math.max(k,k+side*.13),.13,[.40,.41,.42],33.7);}
 if(wcLocalNewCityActive()&&r.w>=10&&!r.bridge&&first+last<L-.05){
  // Thin edge lines along actual two-/four-lane approaches, never on sidewalks
  // or inside junction polygons. Shader applies restrained physical paint wear.
  for(const side of [-1,1]){const k=side*(r.w/2-.30);strip(k-.045,k+.045,.014,[.83,.82,.77],-15,first/L,1-last/L);}
 }
 if(r.w>=7.5){for(let j=0;j<L;j+=8){const from=j/L,to=Math.min(1,(j+3.1)/L),mid=at((from+to)/2);if(t?.wcJunctionAt?.(mid[0],mid[1],r.w*.68+1.6))continue;strip(-.055,.055,.014,[.88,.85,.77],wcLocalNewCityActive()?-15:0,from,to);}}
}
function wcLocalJunctionIndex(t){
 const nodes=new Map();
 for(const r of t.roadMask){if(r.bridge||r.airport)continue;for(let i=0;i<2;i++){const p=r.points[i],other=r.points[1-i],dx=other[0]-p[0],dz=other[1]-p[1],L=Math.hypot(dx,dz),k=p.map(v=>v.toFixed(2)).join(',');if(L<.01)continue;if(!nodes.has(k))nodes.set(k,[]);const a=nodes.get(k);if(a.some(o=>Math.abs(o.ux-dx/L)<.001&&Math.abs(o.uz-dz/L)<.001&&Math.abs(o.L-L)<.02))continue;a.push({p,y:r.heights[i],otherY:r.heights[1-i],w:r.w,ux:dx/L,uz:dz/L,L,layer:.0005+wcAssetHash(r.points[0][0],r.points[0][1],141)*.0025});}}
 const junctions=[];
 for(const a of nodes.values()){if(a.length<2)continue;const width=Math.max(...a.map(o=>o.w));for(const q of a)q.trim=Math.min(q.L*.43,a.length>=3?width*.5+.35:.55);if(a.length>=3)junctions.push({p:a[0].p,w:width});}
 t.wcJunctionAt=(x,z,r)=>junctions.some(o=>Math.abs(o.p[0]-x)<r&&Math.abs(o.p[1]-z)<r&&Math.hypot(o.p[0]-x,o.p[1]-z)<r);
 return nodes;
}
function wcLocalRoadJoints(b,t){
 const nodes=t.wcJunctionNodes||wcLocalJunctionIndex(t),B=t.bounds;
 const orient=(a,c,d)=>(c[0]-a[0])*(d[2]-a[2])-(c[2]-a[2])*(d[0]-a[0]);
 for(const v of nodes.values()){
  if(v.length<2)continue;const {p,y}=v[0];if(p[0]<B[0]||p[0]>=B[2]||p[1]<B[1]||p[1]>=B[3])continue;
  // Convex junction boundary through the actual road cut edges. Adjacent
  // approaches and the junction have a shared edge instead of stacked asphalt.
  const corners=[];for(const q of v)for(const side of [-1,1])corners.push([p[0]+q.ux*q.trim-q.uz*q.w*.5*side,y+(q.otherY-y)*q.trim/q.L+q.layer,p[1]+q.uz*q.trim+q.ux*q.w*.5*side]);
  corners.sort((a,c)=>a[0]-c[0]||a[2]-c[2]);const low=[],high=[];
  for(const p of corners){while(low.length>=2&&orient(low[low.length-2],low[low.length-1],p)<=1e-7)low.pop();low.push(p);}
  for(const p of corners.slice().reverse()){while(high.length>=2&&orient(high[high.length-2],high[high.length-1],p)<=1e-7)high.pop();high.push(p);}
  const hull=low.slice(0,-1).concat(high.slice(0,-1));if(hull.length<3)continue;
  const center=[p[0],y+.0015,p[1]],col=wcLocalNewCityActive()?[.34,.35,.36]:[.215,.23,.245];for(let i=0;i<hull.length;i++)b.tri(center,hull[(i+1)%hull.length],hull[i],col,wcLocalNewCityActive()?32.05:32);
 }
}
// The compact V14 triangle pack flattened many original materials to one
// neutral RGB. Restore material categories without changing source footprints.
const WC_LOCAL_PALETTE=[
 [[.59,.26,.18],33.3,[.29,.19,.16]], [[.76,.64,.48],33.5,[.36,.21,.17]],
 [[.79,.76,.66],33.3,[.20,.24,.28]], [[.49,.62,.65],33.5,[.22,.28,.31]],
 [[.65,.43,.29],33.3,[.31,.19,.14]], [[.78,.76,.53],33.5,[.29,.29,.26]],
 [[.58,.65,.49],33.5,[.23,.29,.24]], [[.72,.47,.40],33.3,[.34,.23,.21]],
 [[.64,.63,.61],33.5,[.25,.27,.29]], [[.82,.70,.56],33.5,[.42,.25,.18]]
];
function wcLocalPalette(id){return WC_LOCAL_PALETTE[((Math.imul(id+1,2654435761)>>>0)%WC_LOCAL_PALETTE.length)];}
function wcLocalSurfaceMaterial(id,mono,col,N,A,B,C,maxY){
 const [wall,mat,roof]=wcLocalPalette(id),y=(A[1]+B[1]+C[1])/3,ny=Math.abs(N[1]),area=Math.hypot(...cross(sub(B,A),sub(C,A)))*.5;
 if(mono){
  if(y<.17)return [[.39,.38,.35],33.5];
  if(y>maxY*.73&&ny>.28)return [roof,33.5];
  if(ny>.75)return [[.53,.50,.45],33.5];
  if(area<.09)return [[.68,.67,.61],33.7];
  return [wall,mat];
 }
 const hi=Math.max(...col),lo=Math.min(...col);
 if(ny<.55&&col[2]>col[0]*1.12&&col[1]>col[0]*1.09)return [col,4.12];
 if(hi<.35&&ny<.65)return [col,33.7];
 if(ny>.45&&y>maxY*.7)return [col,33.5];
 if(hi-lo<.08&&hi<.65)return [col,33.5];
 return [col,ny<.6?(col[0]>col[2]*1.25?33.3:33.5):33.5];
}
// True window geometry on the monochrome models' exposed planar wall triangles.
// Samples must be within the original wall and not concealed by a nearer wall.
function wcLocalFacadePanels(tris,maxY,id){
 const g=new Map(),b=new Mesh(),axis=(n)=>Math.abs(n[0])>.94?0:Math.abs(n[2])>.94?2:-1;
 for(const t of tris){const k=axis(t.N);if(k<0||Math.abs(t.N[1])>.10)continue;const p=t.A[k],sign=Math.sign(t.N[k]);if(Math.abs(t.B[k]-p)>.025||Math.abs(t.C[k]-p)>.025)continue;const u=2-k,uv=[t.A,t.B,t.C].map(v=>[v[u],v[1]]),a=Math.abs((uv[1][0]-uv[0][0])*(uv[2][1]-uv[0][1])-(uv[1][1]-uv[0][1])*(uv[2][0]-uv[0][0]))*.5;if(a<1.6)continue;const key=k+','+sign+','+p.toFixed(2);if(!g.has(key))g.set(key,{k,sign,p,uv:[],min:Infinity,max:-Infinity,lo:Infinity,hi:-Infinity});const q=g.get(key);q.uv.push(uv);for(const v of uv){q.min=Math.min(q.min,v[0]);q.max=Math.max(q.max,v[0]);q.lo=Math.min(q.lo,v[1]);q.hi=Math.max(q.hi,v[1]);}}
 const contains=(q,x,y)=>q.uv.some(v=>{const side=(a,c)=>(c[0]-a[0])*(y-a[1])-(c[1]-a[1])*(x-a[0]),s=[side(v[0],v[1]),side(v[1],v[2]),side(v[2],v[0])];return Math.min(...s)>=-.001||Math.max(...s)<=.001;});
 let count=0;const wide=maxY>25,step=wide?2.7:2.2,frame=[.65,.64,.59],glass=[.19,.29,.35];
 for(const q of g.values()){
  if(q.hi-q.lo<1.8||q.max-q.min<1.65)continue;
  const n=Math.max(1,Math.floor((q.max-q.min-.35)/step)),pitch=(q.max-q.min)/n;
  for(let y=q.lo+1.40;y+ .72<q.hi-.08;y+=wide?3.2:2.9)for(let j=0;j<n;j++){
   const x=q.min+(j+.5)*pitch,w=Math.min(.59,pitch*.32),h=.65;if(count>=260)break;
   if(y<2.1&&Math.abs(x)<.95&&q.k===2&&q.sign===1)continue;
   if(![-w,w].every(u=>[-h,h].every(v=>contains(q,x+u,y+v))))continue;
   if([...g.values()].some(o=>o!==q&&o.k===q.k&&o.sign===q.sign&&(o.p-q.p)*q.sign>.06&&contains(o,x,y)))continue;
   const pt=(u,v,d)=>q.k===0?[q.p+q.sign*d,v,u]:[u,v,q.p+q.sign*d];
   const panel=(a,c,l,r,d,col,m)=>{const pts=[pt(a,l,d),pt(c,l,d),pt(c,r,d),pt(a,r,d)];if((q.k===0&&q.sign>0)||(q.k===2&&q.sign<0))pts.reverse();b.quad(...pts,col,m);};
   panel(x-w,x+w,y-h,y+h,.025,frame,33.5);
   panel(x-w+.075,x+w-.075,y-h+.075,y+h-.075,.045,glass,4.12);
   panel(x-.025,x+.025,y-h+.075,y+h-.075,.062,frame,33.7);
   panel(x-w-.05,x+w+.05,y-h-.055,y-h+.015,.067,[.55,.53,.49],33.5);
   count++;
  }
 }return b.v;
}
function wcLocalMeshFromBytes(buf,ax=0,az=0,verticalScale=10,id=null){
 if(buf.byteLength%21!==0)throw Error('World geometry invalid');const d=new DataView(buf),n=buf.byteLength/21,tris=[],colors=new Set();let maxY=0;
 for(let i=0;i<n;i++){const j=i*21,A=[d.getInt16(j,true)/10+ax,d.getInt16(j+2,true)/verticalScale,d.getInt16(j+4,true)/10+az],B=[d.getInt16(j+6,true)/10+ax,d.getInt16(j+8,true)/verticalScale,d.getInt16(j+10,true)/10+az],C=[d.getInt16(j+12,true)/10+ax,d.getInt16(j+14,true)/verticalScale,d.getInt16(j+16,true)/10+az],N=norm(cross(sub(B,A),sub(C,A))),col=[d.getUint8(j+18)/255,d.getUint8(j+19)/255,d.getUint8(j+20)/255];colors.add(col.join(','));maxY=Math.max(maxY,A[1],B[1],C[1]);tris.push({A,B,C,N,col});}
 const mono=id!==null&&colors.size===1&&Math.max(...tris[0].col)-Math.min(...tris[0].col)<.12,panels=mono?wcLocalFacadePanels(tris,maxY,id):[],out=new Float32Array(n*30+panels.length);let q=0;
 for(const {A,B,C,N,col} of tris){const [color,mat]=id===null?[col,0]:wcLocalSurfaceMaterial(id,mono,col,N,A,B,C,maxY);for(const p of [A,B,C]){for(const v of p)out[q++]=v;for(const v of N)out[q++]=v;for(const v of color)out[q++]=v;out[q++]=mat;}}
 out.set(panels,q);
 const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,out,gl.STATIC_DRAW);bound=null;return {b,n:out.length/10,wcPanels:panels.length/240};
}
// Exact source GLB detail, sampled at one-centimetre resolution, with original
// material colours and per-face material tag. No generated window overlay.
function wcLocalDetailMeshFromBytes(buf){
 if(buf.byteLength%22!==0||buf.byteLength===0)throw Error('World detail geometry invalid');
 const d=new DataView(buf),n=buf.byteLength/22,out=new Float32Array(n*30),tags=[33.5,33.3,33.5,4.12,33.7,33.5,35.35];
 for(let i=0,q=0;i<n;i++){const j=i*22,p=k=>[d.getInt16(j+k,true)/100,d.getInt16(j+k+2,true)/100,d.getInt16(j+k+4,true)/100],A=p(0),B=p(6),C=p(12),N=norm(cross(sub(B,A),sub(C,A))),col=[d.getUint8(j+18)/255,d.getUint8(j+19)/255,d.getUint8(j+20)/255],mat=tags[d.getUint8(j+21)]||33.5;
  for(const p of [A,B,C]){for(const v of p)out[q++]=v;for(const v of N)out[q++]=v;for(const v of col)out[q++]=v;out[q++]=mat;}
 }
 const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,out,gl.STATIC_DRAW);bound=null;return {b,n:n*3,bytes:out.byteLength};
}
function wcLocalAsset(id,detail=false){
 const key=(detail?'detail/':'model/')+id;let v=wcLocalAssetCache.get(key);if(v){v.at=performance.now();return v.mesh;}
 v={id,key,detail,mesh:null,at:performance.now()};wcLocalAssetCache.set(key,v);wcLocalAssetQueue.push(v);wcLocalAssetPump();return null;
}
function wcLocalAssetTrim(){
 const limit=(quality===1?52:92)*1024*1024;let total=0;for(const q of wcLocalAssetCache.values())if(q.mesh)total+=q.mesh.bytes||q.mesh.n*40;
 const candidates=[...wcLocalAssetCache.values()].filter(q=>q.mesh).sort((a,b)=>a.at-b.at);
 for(const q of candidates){if(total<=limit&&wcLocalAssetCache.size<=130)break;if(bound===q.mesh)bound=null;gl.deleteBuffer(q.mesh.b);total-=q.mesh.bytes||q.mesh.n*40;wcLocalAssetCache.delete(q.key);}
}
function wcLocalAssetPump(){
 while(wcLocalAssetBusy<3&&wcLocalAssetQueue.length){
  // Visible full-detail requests have priority over distant low-LOD loads.
  const at=wcLocalAssetQueue.findIndex(q=>q.detail),v=wcLocalAssetQueue.splice(at<0?0:at,1)[0];wcLocalAssetBusy++;
  fetchTimeout('/api/wc-world/'+v.key).then(r=>{if(!r.ok)throw Error('asset '+r.status);return r.arrayBuffer();}).then(b=>{v.mesh=v.detail?wcLocalDetailMeshFromBytes(b):wcLocalMeshFromBytes(b,0,0,10,v.id);}).catch(()=>{wcLocalAssetCache.delete(v.key);}).finally(()=>{wcLocalAssetBusy--;wcLocalAssetTrim();wcLocalAssetPump();});
 }
}
/* Memory-conscious original facility decoding. No intermediate triangle objects.
 * Exact same source positions, winding normals, colors and opaque material=0.
 * For existing airport/landmark 21-byte triangle packs only. */
/* Original facility material inference, deliberately conservative: packed source
 * has no semantic IDs. RGB bytes and XYZ/normals remain exactly unchanged.
 * Subtags stay inside existing engine asphalt/concrete/metal/grass/water ranges.
 * Opaque architecture glass never uses the vehicle-glass 4.01–4.04 IDs.
 */
const wcFacilityRGB=(r,g,b)=>(r<<16)|(g<<8)|b;
const wcFacilitySet=rows=>new Set(rows.map(a=>wcFacilityRGB(...a)));
const wcFacilityAirportGlass=wcFacilitySet([[89,136,144],[79,126,136],[66,116,124],[52,97,111],[111,148,157],[153,194,203],[123,157,161],[39,84,103],[129,165,175]]);
const wcFacilityAirportAsphalt=wcFacilitySet([[43,51,54],[43,45,47],[81,86,90],[94,100,103],[112,113,113]]);
const wcFacilityAirportPaving=wcFacilitySet([[129,133,131],[171,171,169],[174,174,171],[197,197,190],[178,178,174],[169,170,167],[181,181,177],[165,167,167],[114,123,124],[228,225,217],[209,206,197]]);
const wcFacilityAirportConcrete=wcFacilitySet([[193,195,195],[194,201,207],[126,134,139],[197,197,190],[228,225,217],[228,227,219],[182,186,182],[224,223,219],[215,209,197]]);
const wcFacilityAirportMetal=wcFacilitySet([[163,178,185],[74,91,100],[194,201,207],[175,187,192],[231,234,237]]);
const wcFacilityHarborConcrete=wcFacilitySet([[128,133,133],[77,84,84],[163,158,143],[227,224,201]]);
const wcFacilityHarborMetal=wcFacilitySet([[22,74,125],[120,48,26],[31,138,153],[41,107,69],[178,19,10],[250,166,14],[214,87,15],[66,79,87],[59,69,77]]);
const wcFacilityAirportCandidates=new Set([...wcFacilityAirportGlass,...wcFacilityAirportAsphalt,...wcFacilityAirportPaving,...wcFacilityAirportConcrete,...wcFacilityAirportMetal,wcFacilityRGB(102,125,77)]);
const wcFacilityHarborCandidates=new Set([...wcFacilityHarborConcrete,...wcFacilityHarborMetal,wcFacilityRGB(10,64,87),wcFacilityRGB(17,20,22),wcFacilityRGB(36,94,115)]);
function wcFacilityMaterial(kind,R,G,B,ny,area2,minY,maxY,Y,localX,localZ){
 const rgb=wcFacilityRGB(R,G,B),flat=Math.abs(ny)>.90,standing=Math.abs(ny)<.35;
 // Upper water surface only; never turn seabed or hulls into water.
 if(kind==='harbor'&&rgb===wcFacilityRGB(10,64,87)&&flat&&Math.abs(Y+.90)<.035&&area2>2)return 7.15;
 if(kind==='airport'){
  // Specific expansive ground palette, exclude tiny colored signage/vehicle parts.
  if(flat&&maxY<.70&&minY>-.42&&area2>2){
   if(rgb===wcFacilityRGB(102,125,77)&&maxY<.25&&area2>8)return 6.12;
   if(wcFacilityAirportAsphalt.has(rgb))return 32.20;
   if(wcFacilityAirportPaving.has(rgb))return 33.57;
  }
  // Existing window colors repeated on large exterior terminal panes. Radius/height
  // and vertical-span gating leave small cockpit panes, signs, ground and furnishings alone.
  if(wcFacilityAirportGlass.has(rgb)&&minY>1.25&&maxY>2.5&&area2>2.0&&
     ((standing&&maxY-minY>.75)||(Math.abs(ny)<.93&&minY>8&&maxY-minY>.3&&area2>9))
     &&Math.abs(localX)<350&&Math.abs(localZ)<1780)return 4.37;
  if(minY>.65&&area2>3.5&&wcFacilityAirportConcrete.has(rgb))return 33.57;
  if(minY>1.15&&area2>.12&&area2<6.0&&wcFacilityAirportMetal.has(rgb))return 33.75;
 }
 if(kind==='harbor'){
  if(flat&&maxY<.70&&minY>-.35&&area2>2){
   if(rgb===wcFacilityRGB(17,20,22))return 32.20;
   if(wcFacilityHarborConcrete.has(rgb)&&rgb!==wcFacilityRGB(227,224,201))return 33.57;
  }
  if(rgb===wcFacilityRGB(36,94,115)&&standing&&minY>1.5&&maxY-minY>.7&&area2>1.4)return 4.37;
  if(minY>.60&&area2>2&&wcFacilityHarborConcrete.has(rgb))return 33.57;
  if(maxY>1.4&&area2>.18&&wcFacilityHarborMetal.has(rgb))return 33.75;
 }
 // White/red/yellow painted road lines, bright equipment and unrecognised
 // surfaces keep their exact authored RGB and legacy material.
 return 0;
}

function wcFacilityVertices(buf,ax,az,kind=null){
 if(buf.byteLength%21!==0||!buf.byteLength)throw Error('Facility geometry invalid');
 const src=new DataView(buf),n=buf.byteLength/21,out=new Float32Array(n*30);
 wcFacilityDecodeRange(src,out,ax,az,kind,0,n);
 return out;
}
function wcFacilityDecodeRange(src,out,ax,az,kind,from,to){
 const candidates=kind==="airport"?wcFacilityAirportCandidates:kind==="harbor"?wcFacilityHarborCandidates:null;
 for(let i=from,j=from*21;i<to;i++,j+=21){
  const x0=src.getInt16(j,true)/10+ax,y0=src.getInt16(j+2,true)/100,z0=src.getInt16(j+4,true)/10+az;
  const x1=src.getInt16(j+6,true)/10+ax,y1=src.getInt16(j+8,true)/100,z1=src.getInt16(j+10,true)/10+az;
  const x2=src.getInt16(j+12,true)/10+ax,y2=src.getInt16(j+14,true)/100,z2=src.getInt16(j+16,true)/10+az;
  const ux=x1-x0,uy=y1-y0,uz=z1-z0,vx=x2-x0,vy=y2-y0,vz=z2-z0;
  let nx=uy*vz-uz*vy,ny=uz*vx-ux*vz,nz=ux*vy-uy*vx;
  const len=Math.hypot(nx,ny,nz)||1;nx/=len;ny/=len;nz/=len;
  const R=src.getUint8(j+18),G=src.getUint8(j+19),B=src.getUint8(j+20),r=R/255,g=G/255,b=B/255;
  const mat=candidates?.has(wcFacilityRGB(R,G,B))?wcFacilityMaterial(kind,R,G,B,ny,len,Math.min(y0,y1,y2),Math.max(y0,y1,y2),(y0+y1+y2)/3,(x0+x1+x2)/3-ax,(z0+z1+z2)/3-az):0;
  const q=i*30;
  out[q]=x0;out[q+1]=y0;out[q+2]=z0;
  out[q+10]=x1;out[q+11]=y1;out[q+12]=z1;
  out[q+20]=x2;out[q+21]=y2;out[q+22]=z2;
  for(let k=q;k<q+30;k+=10){out[k+3]=nx;out[k+4]=ny;out[k+5]=nz;out[k+6]=r;out[k+7]=g;out[k+8]=b;out[k+9]=mat;}
 }
}
function wcFacilityUpload(out){
 const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,out,gl.STATIC_DRAW);bound=null;
 return {b,n:out.length/10,bytes:out.byteLength};
}
function wcFacilityMeshFast(buf,ax=0,az=0,kind=null){
 return wcFacilityUpload(wcFacilityVertices(buf,ax,az,kind));
}
async function wcFacilityMeshFastAsync(buf,ax,az,kind,valid){
 if(!kind)return valid()?wcFacilityMeshFast(buf,ax,az,null):null;
 if(buf.byteLength%21!==0||!buf.byteLength)throw Error('Facility geometry invalid');
 const src=new DataView(buf),n=buf.byteLength/21,out=new Float32Array(n*30);
 let from=0,chunk=10000;
 while(from<n){
  if(!valid())return null;
  const to=Math.min(n,from+chunk),start=performance.now();
  wcFacilityDecodeRange(src,out,ax,az,kind,from,to);from=to;
  // Limit each main-thread CPU slice to roughly 9–12ms after warm-up.
  const ms=Math.max(.5,performance.now()-start);chunk=Math.max(3000,Math.min(45000,Math.floor(chunk*(10/ms))));
  if(from<n)await new Promise(resolve=>setTimeout(resolve,0));
 }
 if(!valid())return null;
 // GPU upload still uses the original exact single interleaved buffer.
 return wcFacilityUpload(out);
}

// Loading one original facility tile at a time avoids several 100 MB vertex
// buffers being constructed simultaneously. Discard stale requests after travel.
const wcFacilityPending=new Map();let wcFacilityLoading=false;
function wcFacilityQueue(t,url,x,z){
 wcFacilityPending.set(url,{t,url,x,z});wcFacilityPump();
}
function wcFacilityPump(){
 if(wcFacilityLoading||!wcFacilityPending.size)return;
 for(const [url,r] of wcFacilityPending)if(tiles.get(key(r.t.tx,r.t.ty,14))!==r.t)wcFacilityPending.delete(url);
 if(!wcFacilityPending.size)return;
 const pos=activated?(car||player):{x:spawn[0],z:spawn[1]},rank=r=>Math.hypot((r.t.bounds[0]+r.t.bounds[2])*.5-pos.x,(r.t.bounds[1]+r.t.bounds[3])*.5-pos.z);
 const r=[...wcFacilityPending.values()].sort((a,b)=>rank(a)-rank(b))[0];wcFacilityPending.delete(r.url);wcFacilityLoading=true;
 fetch(r.url).then(res=>res.ok?res.arrayBuffer():null).then(async buf=>{
  if(!buf||tiles.get(key(r.t.tx,r.t.ty,14))!==r.t)return;
  const kind=r.url.includes("/airport/")?"airport":r.url.includes("/landmark/harbor/")?"harbor":null;const valid=()=>tiles.get(key(r.t.tx,r.t.ty,14))===r.t;
  const mesh=await wcFacilityMeshFastAsync(buf,r.x,r.z,kind,valid);
  if(!mesh)return;if(!valid()){gl.deleteBuffer(mesh.b);return;}mesh.wcFacility=true;r.t.meshes.push(mesh);
 }).catch(e=>console.warn('Facility tile',e.message)).finally(()=>{wcFacilityLoading=false;wcFacilityPump();});
}
function wcLocalLoadAirport(t){
 for(const [kind,m] of Object.entries(wcLocalMetadata?.landmarks||{})){
  if(!m.tiles.some(([x,z])=>x===t.tx&&z===t.ty))continue;
  const url=wcLocalBase+'/landmark/'+kind+'/'+t.tx+'/'+t.ty;
  if(wcLocalNewCityActive()){wcFacilityQueue(t,url,m.center[0],m.center[1]);continue;}
  fetch(url).then(r=>r.ok?r.arrayBuffer():null).then(buf=>{
   if(!buf||tiles.get(key(t.tx,t.ty,14))!==t)return;
   t.meshes.push(wcLocalMeshFromBytes(buf,m.center[0],m.center[1],100));
  }).catch(e=>console.warn('Landmark tile',kind,e.message));
 }
 const b=t.bounds,a=wcLocalMetadata.airport;if(wcLocalNewCityActive()&&wcLocalMetadata.airportTiles&&!wcLocalMetadata.airportTiles.some(([x,z])=>x===t.tx&&z===t.ty))return;if(b[2]<a[0]-900||b[0]>a[0]+900||b[3]<a[1]-2050||b[1]>a[1]+2050)return;
 const url=wcLocalBase+'/airport/'+t.tx+'/'+t.ty;
 if(wcLocalNewCityActive()){wcFacilityQueue(t,url,a[0],a[1]);return;}
 fetch(url).then(r=>r.ok?r.arrayBuffer():null).then(buf=>{if(!buf||tiles.get(key(t.tx,t.ty,14))!==t)return;t.meshes.push(wcLocalMeshFromBytes(buf,a[0],a[1],100));}).catch(e=>console.warn('Airport tile',e.message));
}
function wcLocalSurfaceQuad(b,x,z,ux,uz,w,d,y,col,m=0){const nx=-uz,nz=ux,p=(u,v)=>[x+ux*u+nx*v,y,z+uz*u+nz*v];b.quad(p(-d/2,-w/2),p(-d/2,w/2),p(d/2,w/2),p(d/2,-w/2),col,m);}
function wcLocalStreetDrain(b,x,y,z,ux,uz){
 wcLocalSurfaceQuad(b,x,z,ux,uz,.30,.62,y,[.18,.19,.19],33.7);
 wcLocalSurfaceQuad(b,x,z,ux,uz,.22,.54,y+.001,[.085,.09,.09],33.7);
 for(let i=0;i<8;i++){const u=-.245+i*.07;wcLocalSurfaceQuad(b,x+ux*u,z+uz*u,ux,uz,.216,.025,y+.003,[.31,.32,.31],33.7);}
}
function wcLocalStreetDetails(roads,opts={}){
 const batch=new Map(),used=new Set(),surface=opts.surface||((x,z,road)=>road?.04:.02),available=opts.available||(()=>true),asphalt=[.19,.205,.215],metal=[.22,.24,.25],dark=[.09,.10,.10];
 let count=0;
 function mesh(x,z){const X=Math.floor(x/48)*48+24,Z=Math.floor(z/48)*48+24,k=X+','+Z;if(!batch.has(k))batch.set(k,{x:X,z:Z,b:new Mesh()});return batch.get(k).b;}
 for(const r of roads){if(r.bridge||r.water||r.w<5||r.w>26)continue;const pts=r.pts||r.points;if(!pts||pts.length<2)continue;let carry=6+wcAssetHash(...wcRoadPoint(pts[0]),23)*7;
  for(let i=1;i<pts.length;i++){const A=wcRoadPoint(pts[i-1]),B=wcRoadPoint(pts[i]),dx=B[0]-A[0],dz=B[1]-A[1],L=Math.hypot(dx,dz);if(L<.01)continue;const ux=dx/L,uz=dz/L;
   for(;carry<L;carry+=17.5){const x=A[0]+ux*carry,z=A[1]+uz*carry,k=Math.round(x/5)+','+Math.round(z/5);if(used.has(k)||!available(x,z,true))continue;used.add(k);const q=wcAssetHash(x,z,63),b=mesh(x,z);
    if(q>.28){const side=q>.66?1:-1,X=x-uz*side*(r.w/2-.34),Z=z+ux*side*(r.w/2-.34);if(available(X,Z,true)){const y=surface(X,Z,true);if(Number.isFinite(y))wcLocalStreetDrain(b,X,y+.009,Z,ux,uz);}}
    if(q<.67){const X=x+uz*.85,Z=z-ux*.85,y=surface(X,Z,true);if(Number.isFinite(y)&&available(X,Z,true)){b.disk(X,Z,y+.009,.34,metal,33.7);b.disk(X,Z,y+.012,.29,dark,33.7);for(let n=0;n<6;n++)wcLocalSurfaceQuad(b,X+ux*(n-2.5)*.068,Z+uz*(n-2.5)*.068,ux,uz,.41,.026,y+.014,metal,33.7);}}
    // Subtle irregular road patches and seam strips, not large rectangles of black pavement.
    if(q>.52){const X=x+ux*1.6,Z=z+uz*1.6,y=surface(X,Z,true);if(Number.isFinite(y))wcLocalSurfaceQuad(b,X,Z,ux,uz,.75,1.35,y+.005,asphalt,32);}
    for(const side of [-1,1]){const X=x-uz*side*(r.w/2+.92),Z=z+ux*side*(r.w/2+.92),y=surface(X,Z,false);if(!available(X,Z,false)||!Number.isFinite(y))continue;
     // Utility access cover with frame, recessed dark plate and real fixing screws.
     if(q>.40){wcLocalSurfaceQuad(b,X,Z,ux,uz,.36,.48,y+.007,metal,33.7);wcLocalSurfaceQuad(b,X,Z,ux,uz,.30,.42,y+.009,dark,33.7);for(const t of [-1,1])for(const v of [-1,1])b.disk(X+ux*t*.16-uz*v*.11,Z+uz*t*.16+ux*v*.11,y+.012,.014,[.51,.52,.52],0);}
     // Small irregular fallen leaf litter near curb, sparse enough for a maintained urban street.
     for(let j=0;j<4;j++){const h=wcAssetHash(X,Z,j+90),a=h*Math.PI*2,px=X+ux*(h-.5)*2.1-uz*(.08+j*.095),pz=Z+uz*(h-.5)*2.1+ux*(.08+j*.095),Y=surface(px,pz,false);if(!Number.isFinite(Y)||!available(px,pz,false))continue;const dx=Math.cos(a)*.045,dz=Math.sin(a)*.045,c=[.30+.14*h,.22+.08*h,.10+.035*h];b.tri([px-dx,Y+.008,pz-dz],[px+dx,Y+.016,pz+dz],[px-dz*.43,Y+.020,pz+dx*.43],c,0);}
     if(q>.83){const px=X+ux*.42,pz=Z+uz*.42;wcLocalSurfaceQuad(b,px,pz,ux,uz,.025,.085,y+.013,[.79,.76,.65],0);}
    }
    count++;
   }
   carry-=L;
  }
 }
 return {count,chunks:[...batch.values()].filter(o=>o.b.v.length).map(o=>({x:o.x,z:o.z,m:o.b.upload(),wcStreetMicro:true}))};
}

function wcLocalGridInsert(t,f){const b=f.b;for(let x=Math.floor(b[0]/32);x<=Math.floor(b[2]/32);x++)for(let z=Math.floor(b[1]/32);z<=Math.floor(b[3]/32);z++){const k=x+','+z;if(!t.grid.has(k))t.grid.set(k,[]);t.grid.get(k).push(f);}}
function wcLocalStreetTrees(t,props,near){
 const b=t.bounds,seen=new Map(),trees=[];const doorClear=(x,z)=>!near(x,z,3).some(f=>f.wcEntry&&Math.hypot(x-f.wcEntry.p.x,z-f.wcEntry.p.z)<1.25);
 for(const r of t.roads){if(r.bridge||r.airport||r.w<5||r.w>25)continue;const [A,B]=r.points,dx=B[0]-A[0],dz=B[1]-A[1],L=Math.hypot(dx,dz);if(L<9)continue;const ux=dx/L,uz=dz/L;
  const count=Math.max(1,Math.round(L/19));for(let i=0;i<count;i++)for(const side of [-1,1]){
   const k=(i+.5)/count,x=A[0]+dx*k-uz*side*(r.w/2+.55),z=A[1]+dz*k+ux*side*(r.w/2+.55);
   if(x<b[0]+1||x>b[2]-1||z<b[1]+1||z>b[3]-1||!wcLocalOnLand(t,x,z)||wcLocalReserved(x,z,2)||wcLocalRoadClearance(t,x,z)<.36||!doorClear(x,z)||near(x,z,.75).some(f=>wcPointRing(x,z,f.rings[0])||Math.hypot(x-f.x,z-f.z)<.65))continue;
   const X=Math.floor(x/9),Z=Math.floor(z/9);let crowded=false;for(let a=X-1;a<=X+1;a++)for(let c=Z-1;c<=Z+1;c++)if((seen.get(a+','+c)||[]).some(p=>Math.hypot(x-p.x,z-p.z)<8))crowded=true;if(crowded)continue;
   const y=r.heights[0]*(1-k)+r.heights[1]*k+WC_LOCAL_CURB,q=wcAssetHash(x,z,26),h=4.8+q*2.7;
   wcLocalSurfaceQuad(props,x,z,ux,uz,.78,.86,y+.004,[.26,.23,.17],33.1);
   if(wcLocalNewCityActive()){
    const ny=-uz,nz=ux;for(const sign of [-1,1])for(let q=.22;q<=.39;q+=.055){
      wcLocalSurfaceQuad(props,x+ny*q*sign,z+nz*q*sign,ux,uz,.023,.82,y+.014,[.19,.20,.20],33.7);
      wcLocalSurfaceQuad(props,x+ux*q*sign,z+uz*q*sign,ny,nz,.023,.75,y+.015,[.23,.24,.24],33.7);
    }
   }
   wcRegisterTree(props,x,y,z,q*5000,h);const tree={x,z,y,h,side};trees.push(tree);let key=X+','+Z;if(!seen.has(key))seen.set(key,[]);seen.get(key).push(tree);
   // Trunk only; leaves/crown must never create invisible walls or block the whole sidewalk.
   const rad=.20,ring=Array.from({length:12},(_,i)=>[x+Math.cos(i*Math.PI/6)*rad,z+Math.sin(i*Math.PI/6)*rad]);wcLocalGridInsert(t,{base:0,b:[x-rad,z-rad,x+rad,z+rad],rings:[ring],wcTree:true});
  }
 }
 return trees;
}
// Deterministic green-space trees across the complete V14 land mask. Keep
// original street trees, clear roads/entrances/facilities, and avoid dense
// planting on empty water or every square metre of open country.
function wcLocalLandscapeTrees(t,props,near){
 const b=t.bounds,step=25,out=[];
 for(let i=Math.ceil(b[0]/step);i*step<b[2];i++)for(let j=Math.ceil(b[1]/step);j*step<b[3];j++){
  const seed=wcGrassHash(i,j,55),density=.16+.25*wcGroundDecay(i*step,j*step);if(seed>density)continue;
  const x=i*step+wcGrassHash(i,j,56)*step,z=j*step+wcGrassHash(i,j,57)*step;
  if(x<b[0]+3||x>b[2]-3||z<b[1]+3||z>b[3]-3||wcLocalReserved(x,z,7)||![[0,0],[3,0],[-3,0],[0,3],[0,-3]].every(([a,c])=>wcLocalOnLand(t,x+a,z+c)))continue;
  if((t.wcRoadAt(x,z)||[]).some(r=>wcRoadDistance(x,z,r)<r.w/2+WC_LOCAL_SIDEWALK+5)||near(x,z,4).length||t.wcTrees.some(q=>Math.hypot(q.x-x,q.z-z)<9))continue;
  const h=5.1+wcGrassHash(i,j,58)*3.3,y=0;
  wcRegisterTree(props,x,y,z,seed*5000,h);const q={x,z,y,h,side:0};out.push(q);
  const rad=.20,ring=Array.from({length:12},(_,i)=>[x+Math.cos(i*Math.PI/6)*rad,z+Math.sin(i*Math.PI/6)*rad]);wcLocalGridInsert(t,{base:0,b:[x-rad,z-rad,x+rad,z+rad],rings:[ring],wcTree:true});
 }return out;
}
// Lamps belong on the road-facing edge of the sidewalk. Test the full
// pole footprint and the unobstructed connection to the supporting road.
function wcLocalLampClear(t,near,x,z,X,Z){
 const edge=wcLocalRoadClearance(t,x,z);
 if(edge<.36||edge>1.16||!wcLocalOnLand(t,x,z)||wcLocalReserved(x,z,.6))return false;
 const dist=(f,u,v)=>{const ring=f.rings[0];if(wcPointRing(u,v,ring))return 0;let d=Infinity;for(let i=0;i<ring.length;i++)d=Math.min(d,wcParkPointDist(u,v,ring[i],ring[(i+1)%ring.length]));return d;};
 const length=Math.hypot(X-x,Z-z),buildings=near(x,z,length+1.6);
 if(buildings.some(f=>dist(f,x,z)<.44||f.wcEntry&&(Math.hypot(x-f.wcEntry.x,z-f.wcEntry.z)<1.55||Math.hypot(x-f.wcEntry.p.x,z-f.wcEntry.p.z)<1.15)))return false;
 // No lamp behind a house relative to the road that owns it.
 for(let k=0;k<=1;k+=.10){const u=x+(X-x)*k,v=z+(Z-z)*k;if(buildings.some(f=>dist(f,u,v)<.17))return false;}
 return true;
}
function wcLocalStreetLamps(t,props,near){
 const lamps=[],grid=new Map(),b=t.bounds,cell=12,add=(x,z,lamp=false)=>{const k=Math.floor(x/cell)+','+Math.floor(z/cell);if(!grid.has(k))grid.set(k,[]);grid.get(k).push({x,z,lamp});};
 const crowded=(x,z)=>{let X=Math.floor(x/cell),Z=Math.floor(z/cell);for(let i=X-1;i<=X+1;i++)for(let j=Z-1;j<=Z+1;j++)if((grid.get(i+','+j)||[]).some(p=>Math.hypot(x-p.x,z-p.z)<(p.lamp?10.5:2.1)))return true;return false;};
 for(const q of t.wcTrees)add(q.x,q.z);
 const roadSeen=new Set();
 for(const r of t.roadMask){if(r.bridge||r.airport||r.w<5||r.w>28)continue;const [A,B]=r.points,dx=B[0]-A[0],dz=B[1]-A[1],L=Math.hypot(dx,dz);if(L<7)continue;const ux=dx/L,uz=dz/L,count=Math.max(1,Math.round(L/25));
  for(let i=0;i<count;i++)for(const side of [-1,1]){
   const ideal=(i+.28+(side===1?.37:0))/count;let selected=null;
   // If a tree, door or corner blocks the first anchor, shift along the
   // same street rather than leaving a dark stretch or moving behind houses.
   for(const shift of [0,2.1,-2.1,4.2,-4.2,6.3,-6.3]){const k=ideal+shift/L;if(k<.07||k>.93)continue;
    const X=A[0]+dx*k,Z=A[1]+dz*k;
    for(const curb of [.48,.67,.91]){const x=X-uz*side*(r.w/2+curb),z=Z+ux*side*(r.w/2+curb),key=Math.round(x/8)+','+Math.round(z/8);
     if(x<b[0]+.4||x>=b[2]-.4||z<b[1]+.4||z>=b[3]-.4||roadSeen.has(key)||crowded(x,z)||!wcLocalLampClear(t,near,x,z,X,Z))continue;
     selected={x,z,X,Z,k,key};break;}
    if(selected)break;
   }
   if(!selected)continue;const {x,z,X,Z,k,key}=selected;
   const y=wcLocalHeight(t,x,z),referenceLamp=wcLocalNewCityActive(),armX=uz*side,armZ=-ux*side,headX=referenceLamp?x:x+armX*1.14,headZ=referenceLamp?z:z+armZ*1.14,ground=r.heights[0]*(1-k)+r.heights[1]*k,steel=[.20,.23,.24];
   if(referenceLamp){wcRegisterStreetFurniture(props,'lamp',x,y,z,Math.atan2(ux,uz),1.25);}else{props.box(x,y,z,.30,.22,.30,[.35,.35,.32],33.5);props.box(x,y+.22,z,.14,5.55,.14,steel,33.7);
   const beam=(u,v,h)=>[x+armX*u- armZ*v,y+5.57+h,z+armZ*u+armX*v],A0=beam(0,-.055,0),B0=beam(1.22,-.055,0),C0=beam(1.22,.055,0),D0=beam(0,.055,0),A1=beam(0,-.055,.10),B1=beam(1.22,-.055,.10),C1=beam(1.22,.055,.10),D1=beam(0,.055,.10);
   props.quad(A0,B0,B1,A1,steel,33.7);props.quad(C0,D0,D1,C1,steel,33.7);props.quad(A1,B1,C1,D1,steel,33.7);props.quad(D0,C0,B0,A0,steel,33.7);
   props.box(headX,y+5.52,headZ,.39,.19,.39,steel,33.7);
   props.box(headX,y+5.50,headZ,.30,.035,.30,[.94,.83,.57],5.26);}
   const rad=.15,ring=Array.from({length:8},(_,i)=>[x+Math.cos(i*Math.PI/4)*rad,z+Math.sin(i*Math.PI/4)*rad]);wcLocalGridInsert(t,{base:y,b:[x-rad,z-rad,x+rad,z+rad],rings:[ring],wcLamp:true});
   const lamp={x,z,y,headX,headZ,headY:y+(referenceLamp?3.26445*1.25:5.52),ground,side,roadX:X,roadZ:Z};lamps.push(lamp);roadSeen.add(key);add(x,z,true);
   // Original source bins beside some lamps, never in the door access route.
   if(referenceLamp&&wcAssetHash(x,z,173)>.64){
    const shift=wcAssetHash(x,z,174)>.5?2.05:-2.05,bx=x+ux*shift,bz=z+uz*shift,clearance=wcLocalRoadClearance(t,bx,bz),A=Math.atan2(ux,uz)-Math.PI/2;
    const entryClear=!near(bx,bz,4).some(f=>f.wcEntry&&Math.hypot(f.wcEntry.x-bx,f.wcEntry.z-bz)<2.05);
    const grid=t.grid?.get(Math.floor(bx/32)+','+Math.floor(bz/32))||[];
    const unobstructed=!grid.some(f=>f.b&&bx>=f.b[0]-.55&&bx<=f.b[2]+.55&&bz>=f.b[1]-.55&&bz<=f.b[3]+.55);
    if(bx>b[0]+1&&bx<b[2]-1&&bz>b[1]+1&&bz<b[3]-1&&clearance>.72&&clearance<1.38&&wcLocalOnLand(t,bx,bz)&&entryClear&&unobstructed&&!wcLocalReserved(bx,bz,.35)){
     wcRegisterStreetFurniture(props,'bin',bx,wcLocalHeight(t,bx,bz),bz,A,1);
     wcParkCollider(t,bx,bz,.453,.278,A,'street-bin');
    }
   }
  }
 }return lamps;
}
// Source hydrants at clear sidewalk edges, independently of lamp positions.
function wcLocalHydrants(t,props,near){
 if(!wcLocalNewCityActive())return [];
 const b=t.bounds,seen=[],step=36;
 for(const r of t.roadMask){if(r.bridge||r.airport||r.w<5||r.w>25)continue;
  const [A,B]=r.points,dx=B[0]-A[0],dz=B[1]-A[1],L=Math.hypot(dx,dz);if(L<10)continue;
  const ux=dx/L,uz=dz/L;
  for(const side of [-1,1]){const k=.25+.5*wcAssetHash(A[0],A[1],side+218),X=A[0]+dx*k,Z=A[1]+dz*k;
   const x=X-uz*side*(r.w/2+.49),z=Z+ux*side*(r.w/2+.49);
   if(x<b[0]+.5||x>=b[2]-.5||z<b[1]+.5||z>=b[3]-.5||wcAssetHash(X,Z,219)>.57||seen.some(o=>Math.hypot(o.x-x,o.z-z)<step)||seen.length>=24)continue;
   const clear=wcLocalRoadClearance(t,x,z),region=t.grid.get(Math.floor(x/32)+','+Math.floor(z/32))||[];
   if(clear<.35||clear>.70||!wcLocalOnLand(t,x,z)||wcLocalReserved(x,z,.3)||t.wcJunctionAt?.(x,z,r.w*.65+1.5)||near(x,z,2).some(f=>wcPointRing(x,z,f.rings[0])||f.wcEntry&&Math.hypot(f.wcEntry.x-x,f.wcEntry.z-z)<1.9)||region.some(f=>x>=f.b[0]-.36&&x<=f.b[2]+.36&&z>=f.b[1]-.36&&z<=f.b[3]+.36))continue;
   const a=Math.atan2(ux,uz)-Math.PI/2,y=wcLocalHeight(t,x,z);
   wcRegisterStreetFurniture(props,'hydrant',x,y,z,a);
   wcParkCollider(t,x,z,.14,.16,a,'street-hydrant');
   seen.push({x,y,z,a});
  }
 }return seen;
}
function wcLocalStreetNight(day,hour){
 if(Number.isFinite(hour)){const h=((hour%24)+24)%24;return h<12?1.-smoothstepReal(5.5,7.3,h):smoothstepReal(17.5,19.5,h);}
 return 1.-smoothstepReal(.30,.62,day);
}
function wcLocalBindStreetLights(p,day,hour){
 const values=new Float32Array(32),dark=wcLocalStreetNight(day,hour);
 if(dark>.01&&p&&Number.isFinite(p.x)&&Number.isFinite(p.z)){
  const lamps=[];for(const t of tiles.values())for(const o of (t.wcLamps||[])){const x=o.headX??o.x,z=o.headZ??o.z,d=Math.hypot(x-p.x,z-p.z);if(d<58)lamps.push({o,x,z,d});}
  lamps.sort((a,b)=>a.d-b.d);const seen=new Set();let i=0;
  for(const {o,x,z,d} of lamps){const key=x.toFixed(2)+','+z.toFixed(2);if(seen.has(key))continue;seen.add(key);values.set([x,o.headY??((o.y||0)+5.45),z,dark*(1.-smoothstepReal(43.,58.,d))],i++*4);if(i===8)break;}
 }
 if(U['wcLamp[0]']!=null)gl.uniform4fv(U['wcLamp[0]'],values);
 if(U.wcStreetNight!=null)gl.uniform1f(U.wcStreetNight,dark);
 if(ivBindSceneLights.u!=null)gl.uniform4fv(ivBindSceneLights.u,new Float32Array(16));
}
function wcLocalNightPools(p,day,hour){
 if(wcLocalStreetNight(day,hour)<=.01)return;
 if(!nightPoolMesh){const b=new Mesh();b.floor(-1,-1,1,1,.021,white,30.2);nightPoolMesh=b.upload();}
 const near=[];for(const t of tiles.values())for(const o of t.wcLamps||[])if(Math.hypot(o.x-p.x,o.z-p.z)<48)near.push(o);
 near.sort((a,b)=>Math.hypot(a.x-p.x,a.z-p.z)-Math.hypot(b.x-p.x,b.z-p.z));gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE);gl.depthMask(false);
 for(const o of near.slice(8,22)){draw(nightPoolMesh,o.headX,o.y-.008,o.headZ,0,white,[3.45,1,3.45]);}
 gl.depthMask(true);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.disable(gl.BLEND);
}
// CC0 Poly Haven modular_street_seating, source components decimated with diffuse UV color samples. Existing wcRegisterTree uses original source tree model pack.
const WC_PARK_BENCH_SOURCE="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lgOnASABAKxgXzonavy1AS0BAKldVzQhavyoASABAKldYD0qaPyrASABpagKUSYVaPyrAcgApqYATyYUavypAcgApqYAVC0caPyrASABpagKUSYVavypAcgApqYAVC0cavypASABpacJUykZavzCASABplkJVS4fafzBAcgAplkAUCUUaPzAASABpVgKUy0gaPyrAbQApqYAXjosaPyrAWkApqYAWT0xavypAWkApqYAVTkuaPyrAbQApqYAXjosavypAWkApqYAVTkuavypAbQApqYAXDYpavzCAbQAploAZ0AxafzBAWkAploAVTEhaPzAAbQAploAVisbaPypASABpL04UCcVavyqASQBscFNSSITaPysASQBrsdOTiQUafzBAUz/ploAUSwaaPzAAZf/ploAWi8eavzCAZf/ploAXTYlafyqAav/pqYAVjEhavypAfb/pqYAWTMgaPyrAfb/pqYAWC0aaPzAAav/ploAWzYmafzBAfb/ploAVi8gavzCAav/ploAVjAjaPy+ASUBnkgmVS8iaPy5ASkBoSpKYT8zavy6ASsBoCtHXz0xaPy+ASUBnkgmVS8iavy6ASsBoCtHXz0xavzAASYBnUghTSYXaPy5ASkBj/46YT8zavy1ASgBmrQJbEw/avy2ASwBlcwtcVFEaPy5ASkBj/46YT8zavy2ASwBlcwtcVFEavy6ASsBoyFQXz0xafyrAccApgCmTyYUaPzAAcgApgCmUykZavzAAcYApgCmUisaavyqASQBnddFSSITa/yvASoBg/gSTiMSavy1ASgBgvYNbEw/avyqASQBnddFSSITavy1ASgBgvYNbEw/aPysASQBuc5dTiQUavzAAR8Bp1v9VS4faPy+ASUBnkgmVS8iavzAASYBnUghTSYXa/yvASoBg/gSTiMSavy2ASwBgQYEcVFEavy1ASgBgvYNbEw/lgOpASABAIIMYT0navypASABAIIMYD0qavypAcgAAIEAa0UwlgOpASABAIIMYT0navypAcgAAIEAa0UwlgOpAcgAAIEAa0UwlgOrAcYAAACBTCgcavyrAcYAAACBSTsuavzAAcYAAACBXD4zlgOrAcYAAACBTCgcavzAAcYAAACBXD4zlgPAAcYAAACBTSQSRgPCAeD+AH70SCIVuvzCAeD+AH70TCISuvzCATj/AH8ASyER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AAC2APb/AG7AVFNZogO2APb/AG7BXlxhogOvAO//AECSWFVcAAC2APb/AG7AVFNZogOvAO//AECSWFVcAACvAO//AD+SXFpfAACvAO//AD+SXFpfogOvAO//AECSWFVcogOlAOz/AACBYF9lAACvAO//AD+SXFpfogOlAOz/AACBYF9lAAClAOz/AACBZGJnXPyvAO//AD+SYV9kAACvAO//AECSamlvAAClAOz/AACBZWJpXPyvAO//AD+SYV9kAAClAOz/AACBZWJpXPylAOz/AACBYV5lXPy2APb/AG7AYWBmAAC2APb/AG7AZWRqAACvAO//AECSamlvXPy2APb/AG7AYWBmAACvAO//AECSamlvXPyvAO//AD+SYV9kXPy5AAAAAH8AY15kAAC5AAAAAH8AamlvAAC2APb/AG7AZWRqXPy5AAAAAH8AY15kAAC2APb/AG7AZWRqXPy2APb/AG7AYWBmXPy2AAoAAG4/W1leAAC2AAoAAG5AVE9VAAC5AAAAAH8AbWpxXPy2AAoAAG4/W1leAAC5AAAAAH8AbWpxXPy5AAAAAH8AWVdcXPyvABEAAEBuXlxhAACvABEAAD9uamluAAC2AAoAAG5AVE9VXPyvABEAAEBuXlxhAAC2AAoAAG5AVE9VXPy2AAoAAG4/W1leXPylABQAAAB/ZF1kAAClABQAAAB/XFthAACvABEAAD9uamluXPylABQAAAB/ZF1kAACvABEAAD9uamluXPyvABEAAEBuXlxhXPybABEAAMFuXllfAACbABEAAMBuXl1jAAClABQAAAB/XFthXPybABEAAMFuXllfAAClABQAAAB/XFthXPylABQAAAB/ZF1kXPyUAAoAAJJAXltiAACUAAoAAJI/Y2BnAACbABEAAMBuXl1jXPyUAAoAAJJAXltiAACbABEAAMBuXl1jXPybABEAAMFuXllfXPyRAAAAAIEAXFpfAACRAAAAAIEAZmVrAACUAAoAAJI/Y2BnXPyRAAAAAIEAXFpfAACUAAoAAJI/Y2BnXPyUAAoAAJJAXltiXPyUAPb/AJLBYmFnAACUAPb/AJLAbm11AACRAAAAAIEAZmVrXPyUAPb/AJLBYmFnAACRAAAAAIEAZmVrXPyRAAAAAIEAXFpfXPybAO//AMCSYF9kAACbAO//AMGSZWNoAACUAPb/AJLAbm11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PQMnAuL+vttmYWBlZgNVAvr+ANt6amlvPgNYAu/+3tl0Y2JoPgNYAu/+4t93Yl9mZgNVAvr+AOd8Z2ZsZgPqAjD/AMNvWFZZPgNYAu/+4t93Yl9mZgPqAjD/AMNvWFZZPgPzAij/1MBlY2JojgP/AuYALJ29aGdsjgPzAvEAMsabZWRqZgPpAukA/8qNW1VXjgP/AuYALJ29aGdsZgPpAukA/8qNW1VXZgP0AuAA/5uzX11iPgP/AjP/15xDW1hfZgP0Ajj//5tNXl1iZgP5AkT//4MYUVBVPgP/AjP/15xDW1hfZgP5AkT//4MYUVBVPgMCAzv/2oobX1xjPgPzAvEA1MqWYWBmZgPpAukA/8qNW1VXZgN4AgQBAO+CYmFnPgPzAvEA1MqWYWBmZgN4AgQBAO+CYmFnPgN7Ag8B0vyKXVxijwN7Ag8BK/OJWlhdjgMnAiABS8+mZ2ZsZgMnAgQBAM2LaWhujwN7Ag8BK/OJWlhdZgMnAgQBAM2LaWhuZgN4AgQBAOyDY2JojgMCAzv/LY4hVlNajgMCA94AJ4rmY2BnZgP5AtQAAIPqXVhcjgMCAzv/LY4hVlNaZgP5AtQAAIPqXVhcZgP5AkT//4MYUVBVPgMCAzv/2oobX1xjZgP5AkT//4MYUVBVZgP5AtQAAIPqXVhcPgMCAzv/2oobX1xjZgP5AtQAAIPqXVhcPgMCA94A1I3fYV5lPgPzAij/1MBlY2JoZgPqAjD/AMNvWFZZZgP0Ajj//5tNXl1iPgPzAij/1MBlY2JoZgP0Ajj//5tNXl1iPgP/AjP/15xDW1hfjgP/Aif/DVGfVlRZPQMAAyf/+1ypRkVLjwMGAy//A22/Z2ZsjQP2Ah//LTuZZWRqPQMAAyf/+1ypRkVLjgP/Aif/DVGfVlRZjQMMAz3/MnPsbWtwPwMMA9wAznMUZWRpjQMLA98AMXMZTEdOjQMDA/AANFtIXl1jPwMEA+8AzV1GX15kjQP1AvoAMzJpYWBmjQP1AvoAMzJpYWBmPwP1AvsAzjFqZ2ZsjwMnAisBDCh4ZWRqZgMnAgMBAIEAVFJXjgMnAh8BAYH/YWBmjgMnAisBAIMVZWRqjQMLA98AMXMZTEdOPwMEA+8AzV1GX15kjQMDA/AANFtIXl1jjwMGAy//A22/Z2ZsPwMLAzr/0HPmXFthjQMMAz3/MnPsbWtwPgPuAh3/ixPSX1xjPgPrAiT/h/ElXl1jPgPzAij/h+whYV5lPgPuAh3/ixPSX1xjPgPzAij/h+whYV5lPgP3AiH/jBrUW1lejgPuAh3/dRPSY2JojgP3AiH/dBrUY2FmjgPzAij/eewhZ2ZsjgPuAh3/dRPSY2JojgPzAij/eewhZ2ZsjgPrAiT/efElcG5zjgP3AiH/dBrUY2FmjgP/Aif/dCXbamlvjgP6Ai3/eeYaZGFojgP3AiH/dBrUY2FmjgP6Ai3/eeYaZGFojgPzAij/eewhZ2ZsjgMJAzn/dDLzYWBmjgMLA0P/dTL9ZWJpjgMDA0P/eNgDZWJpjgMJAzn/dDLzYWBmjgMDA0P/eNgDZWJpjgMCAzv/edsKYF1kjgMnAioBdeImZ2ZsjgMnAiABcs7oZGNpjgN7Ag8BefjbYVtfjgP/Aif/dCXbamlvjgMFAy//dC3mYl9mjgP/AjP/eeATcnF3jgP/Aif/dCXbamlvjgP/AjP/eeATcnF3jgP6Ai3/eeYaZGFojgMnAtb+c+HVYF9ljgNYAu/+efQkYWBmjgMnAuH+cs0YbGtxjgMnAtb+A4EBaWhujQMnAuT+L/52X15kPgMnAtX+AIPqa2pyjgP/AvIAdCUlZGFojgP3AvgAdBotXVxijgP0AvEAee3gY2JojgP/AvIAdCUlZGFojgP0AvEAee3gY2JojgP6AuwAeebmVlFYjgMFA+oAdC0aXVxijgP/AvIAdCUlZGFojgP6AuwAeebmVlFYjgMFA+oAdC0aXVxijgP6AuwAeebmVlFYjgP/AuYAeeDtb250jgMnAtb+c+HVYF9ljgPuAh3/dRPSY2JojgPrAiT/efElcG5zjgMnAtb+c+HVYF9ljgPrAiT/efElcG5zjgNYAu/+efQkYWBmjgPuAvwAdBAwY2JojgMnAioBdeImZ2ZsjgN7Ag8BefjbYVtfjgPuAvwAdBAwY2JojgN7Ag8BefjbYVtfjgPsAvUAefTba2ZtjgMJA+AAdDINY2BnjgMFA+oAdC0aXVxijgP/AuYAeeDtb250jgMJA+AAdDINY2BnjgP/AuYAeeDtb250jgMCA94Aedv2Y2BnjgMLA0P/dTL9ZWJpjgMLA9YAdTIDZWJpjgMDA9YAeNj9Y2BnjgMLA0P/dTL9ZWJpjgMDA9YAeNj9Y2BnjgMDA0P/eNgDZWJpjgP3AvgAdBotXVxijgPuAvwAdBAwY2JojgPsAvUAefTba2ZtjgP3AvgAdBotXVxijgPsAvUAefTba2ZtjgP0AvEAee3gY2JojgMLA9YAdTIDZWJpjgMJA+AAdDINY2BnjgMCA94Aedv2Y2BnjgMLA9YAdTIDZWJpjgMCA94Aedv2Y2BnjgMDA9YAeNj9Y2BnjgMFAy//dC3mYl9mjgMJAzn/dDLzYWBmjgMCAzv/edsKYF1kjgMFAy//dC3mYl9mjgMCAzv/edsKYF1kjgP/AjP/eeATcnF3PgMJAzn/ii7yWlhdPgMLA0P/p1sAW1ZcPwMLAzr/0HPmXFthPgMGAy//9HLKZGNpPgMJAzn/ii7yWlhdPwMLAzr/0HPmXFthPgP2AiD/ihTVWVhePQMAAyf/+1ypRkVLPwP2Ah//0TeYY2JoPgMLA0P/p1sAW1ZcPgMLA9YAkT7/amdwPwMMA9wAznMUZWRpPgMLA0P/p1sAW1ZcPwMMA9wAznMUZWRpPwMLAzr/0HPmXFthPgP3AvgAlSo3Y2JoPgPuAvwAlxBFXVphPwP1AvsAzjFqZ2ZsPgP/AvIAnjE/YmBlPgP3AvgAlSo3Y2JoPwP1AvsAzjFqZ2ZsPgP/AvIAnjE/YmBlPwP1AvsAzjFqZ2ZsPwMEA+8AzV1GX15kPgMFA+oAmUUcXVphPgP/AvIAnjE/YmBlPwMEA+8AzV1GX15kPgMJA+AAnUkeYmFnPgMFA+oAmUUcXVphPwMEA+8AzV1GX15kPgMJA+AAnUkeYmFnPwMEA+8AzV1GX15kPwMMA9wAznMUZWRpPgMLA9YAkT7/amdwPgMJA+AAnUkeYmFnPwMMA9wAznMUZWRpPgMnAtb+5zKOZmVrPgP2AiD/ihTVWVhePwP2Ah//0TeYY2JoPgPzAij/1MBlY2JoPgP/AjP/15xDW1hfPgP6Ai3/lC/RXl1jPgMCAzv/2oobX1xjPgMCA94A1I3fYV5lPgMDA9YAk0EEZmVrPgMCAzv/2oobX1xjPgMDA9YAk0EEZmVrPgMDA0P/jzr9ZWRqPgMCA94A1I3fYV5lPgP6AuwA1KexYmFnPgP/AuYAkzkhaWZtPgNYAu/+4t93Yl9mPgPzAij/1MBlY2JoPgPrAiT/mRu7W1ZcPgPuAvwAlxBFXVphPgMnAisB/x18XFthPwP1AvsAzjFqZ2ZsPgPzAvEA1MqWYWBmPgN7Ag8B0vyKXVxiPgPsAvUAjRA0Y2BnjQMoAtX+EbqYZ2ZsjgMnAtb+A4EBaWhuPgMnAtX+AIPqa2pyjQMMAz3/MnPsbWtwjgMLA0P/bz4BX15kjgMJAzn/cTjxYV5ljwMGAy//A22/Z2ZsjQMMAz3/MnPsbWtwjgMJAzn/cTjxYV5ljQP2Ah//LTuZZWRqjgP/Aif/DVGfVlRZjgP1AiD/dRXTYF1kjQMMAz3/MnPsbWtwjQMLA98AMXMZTEdOjgMLA9YAWVsAYmFnjQMMAz3/MnPsbWtwjgMLA9YAWVsAYmFnjgMLA0P/bz4BX15kjQP1AvoAMzJpYWBmjgPuAvwAYxJOYF1kjgP3AvgAcCUuYWBmjQMDA/AANFtIXl1jjQP1AvoAMzJpYWBmjgP3AvgAcCUuYWBmjQMDA/AANFtIXl1jjgP3AvgAcCUuYWBmjgP/AvIAayk2Xl1jjQMDA/AANFtIXl1jjgP/AvIAayk2Xl1jjgMFA+oAZUYha2pwjQMLA98AMXMZTEdOjQMDA/AANFtIXl1jjgMFA+oAZUYha2pwjQMLA98AMXMZTEdOjgMFA+oAZUYha2pwjgMJA+AAdS8RYF1kjQMLA98AMXMZTEdOjgMJA+AAdS8RYF1kjgMLA9YAWVsAYmFnPwMoAiwB76lbc3J4PgMnAisBAIINa2pwjgMnAisBAIMVZWRqjQMoAtX+LiiQZmVrjQP2Ah//LTuZZWRqjgP1AiD/dRXTYF1kjQMoAtX+LiiQZmVrjgP1AiD/dRXTYF1kjgMnAtb+bfW/Z2ZsjgP/AjP/cDTiYWBmjgMCAzv/LY4hVlNajgP6Ai3/K6dPXl1jjgMDA0P/bz78YmFnjgMDA9YAbj8EaGdtjgMCA94AJ4rmY2BnjgMDA0P/bz78YmFnjgMCA94AJ4rmY2BnjgMCAzv/LY4hVlNajgP6AuwAcSkpaGVsjgPzAvEAMsabZWRqjgP/AuYALJ29aGdsjgNYAu/+H+t5bm1yjgPrAiT/aBu9U1JYjgPzAij/KMVpYWBmjQMnAuT+L/52X15kjgMnAtb+A4EBaWhujgMnAuH+aboOYF9ljQP1AvoAMzJpYWBmjwMnAisBDCh4ZWRqjgPuAvwAYxJOYF1kjgPsAvUAcRE3bWxyjgN7Ag8BIuyHYF9ljgPzAvEAMsabZWRqPwMoAtX+8syNamlxjQMoAtX+EbqYZ2ZsPgMnAtX+AIPqa2pyjQMoAiwBDchxY2JoPwMoAiwB76lbc3J4jgMnAisBAIMVZWRqPgMnAtb+jeHVaWhuPgMnAuH+js0YYF9kPgNYAu/+h/Qkamlx";
// Central Park - designed for the opt-in newcity coordinates, never for Classic/V14.
// The park surfaces are clipped into each load tile; prop ownership is by centre.
const WC_PARK_BOUNDS=[-40,-88,15,-26],WC_PARK_GATE=[-40,-57],WC_PARK_C=[-12.5,-57];
const WC_PARK_LOOP=Array.from({length:65},(_,i)=>{const a=i/64*Math.PI*2;return [WC_PARK_C[0]+19*Math.cos(a),WC_PARK_C[1]+24*Math.sin(a)];});
const WC_PARK_PATHS=[{pts:WC_PARK_LOOP,w:2.55},{pts:[WC_PARK_GATE,[-37,-55.9],[-34,-55.8],[-31.5,-57],[-28,-58.1],[-25,-58.3],[-21,-57]],w:2.8},{pts:[[-5.0,-57],[.2,-55.9],[3.1,-54.4],[6,-54]],w:2.15}];
const WC_PARK_TREES=[[-35,-77],[-26,-82],[-15,-85],[-3,-82],[9,-79],[10,-70],[-1,-68],[-22,-73],[-6,-72],[-35,-62],[-34,-46],[-30,-33],[-18,-35],[-9,-33],[5,-31],[11,-42],[10,-52],[.5,-45],[-19,-42],[-24,-46],[-1,-52]];
const WC_PARK_BENCHES=[[-34,-69,.25],[-25,-77,.85],[-11,-79,0],[4,-72,-.8],[5,-40,.6],[-13,-34,0],[-28,-40,-.7],[-34,-50,.15]];
const WC_PARK_LAMPS=[[-37,-53],[-29,-62],[-19,-79],[-4,-78],[9,-61],[8,-45],[-4,-35],[-23,-34],[-32,-44],[-22,-55],[-4,-57]];
function wcParkInside(x,z,r=0){return x>=WC_PARK_BOUNDS[0]-r&&x<=WC_PARK_BOUNDS[2]+r&&z>=WC_PARK_BOUNDS[1]-r&&z<=WC_PARK_BOUNDS[3]+r;}
function wcParkOwn(t,x,z){return x>=t.bounds[0]&&x<t.bounds[2]&&z>=t.bounds[1]&&z<t.bounds[3];}
function wcParkPointDist(x,z,a,b){const dx=b[0]-a[0],dz=b[1]-a[1],q=Math.max(0,Math.min(1,((x-a[0])*dx+(z-a[1])*dz)/(dx*dx+dz*dz||1)));return Math.hypot(x-a[0]-q*dx,z-a[1]-q*dz);}
function wcParkPathAt(x,z,pad=0){for(const p of WC_PARK_PATHS)for(let i=1;i<p.pts.length;i++)if(wcParkPointDist(x,z,p.pts[i-1],p.pts[i])<p.w*.5+pad)return true;return false;}
function wcNewCityCentralParkGrassMask(x,z){
 if(!wcParkInside(x,z))return false;
 // Path surfaces, stone plaza and fountain basin must never sprout strands.
 return wcParkPathAt(x,z,.08)||Math.hypot(x-WC_PARK_C[0],z-WC_PARK_C[1])<8.15
 ||WC_PARK_BENCHES.some(p=>Math.hypot(x-p[0],z-p[1])<1.17)
 ||WC_PARK_TREES.some(p=>Math.hypot(x-p[0],z-p[1])<.56)
 ||WC_PARK_LAMPS.some(p=>Math.hypot(x-p[0],z-p[1])<.24);
}
function wcParkClip(p,b){
 for(const [axis,edge,dir] of [[0,b[0],1],[0,b[2],-1],[2,b[1],1],[2,b[3],-1]]){
  const next=[];for(let i=0;i<p.length;i++){
   const a=p[i],c=p[(i+1)%p.length],ai=(a[axis]-edge)*dir>=-1e-8,ci=(c[axis]-edge)*dir>=-1e-8;
   if(ai)next.push(a);if(ai!==ci){const q=(edge-a[axis])/(c[axis]-a[axis]);next.push(a.map((v,j)=>v+q*(c[j]-v)));}
  }p=next;if(p.length<3)return [];
 }return p;
}
function wcParkFace(m,t,p,col,mat){
 const q=wcParkClip(p,[Math.max(t.bounds[0],WC_PARK_BOUNDS[0]),Math.max(t.bounds[1],WC_PARK_BOUNDS[1]),Math.min(t.bounds[2],WC_PARK_BOUNDS[2]),Math.min(t.bounds[3],WC_PARK_BOUNDS[3])]);
 for(let i=1;i+1<q.length;i++){
  const a=q[0],b=q[i],c=q[i+1],u=b.map((v,j)=>v-a[j]),v=c.map((v,j)=>v-a[j]);
  const area=Math.hypot(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]);if(area>1e-7)m.tri(a,b,c,col,mat);
 }
}
function wcParkRibbon(m,t,path,y){
 const p=path.pts,closed=path===WC_PARK_PATHS[0],q=[];
 for(let i=0;i<p.length;i++){
  const a=p[i?i-1:closed?p.length-2:0],b=p[i===p.length-1?closed?1:i:i+1],u=b[0]-a[0],v=b[1]-a[1],l=Math.hypot(u,v)||1;
  q.push([p[i],[-v/l,u/l]]);
 }
 const bands=[[-path.w/2-.16,-path.w/2,[.48,.46,.39],33.5],[-path.w/2,path.w/2,[.52,.46,.36],33.5],[path.w/2,path.w/2+.16,[.48,.46,.39],33.5]];
 for(let i=1;i<q.length;i++)for(const [lo,hi,col,mat] of bands){
  const pt=(j,k)=>[q[j][0][0]+q[j][1][0]*k,y,q[j][0][1]+q[j][1][1]*k];
  wcParkFace(m,t,[pt(i-1,lo),pt(i-1,hi),pt(i,hi),pt(i,lo)],col,mat);
 }
}
function wcParkCircle(m,t,r0,r1,y0,y1,col,mat,n=48){
 const [x,z]=WC_PARK_C;
 const at=(r,y,i)=>[x+r*Math.cos(i/n*Math.PI*2),y,z+r*Math.sin(i/n*Math.PI*2)];
 for(let i=0;i<n;i++)wcParkFace(m,t,[at(r0,y0,i),at(r0,y0,i+1),at(r1,y1,i+1),at(r1,y1,i)],col,mat);
}
function wcParkCollider(t,x,z,rx,rz,a=0,tag='park'){
 const cs=Math.cos(a),sn=Math.sin(a),ring=[[-rx,-rz],[rx,-rz],[rx,rz],[-rx,rz]].map(([X,Z])=>[x+cs*X+sn*Z,z-sn*X+cs*Z]);
 const b=[Math.min(...ring.map(r=>r[0])),Math.min(...ring.map(r=>r[1])),Math.max(...ring.map(r=>r[0])),Math.max(...ring.map(r=>r[1]))];
 if(b[2]<t.bounds[0]||b[0]>=t.bounds[2]||b[3]<t.bounds[1]||b[1]>=t.bounds[3])return;
 wcLocalGridInsert(t,{base:0,b,rings:[ring],wcPark:tag});
}
// Actual straight street-seating module scaled to the original park-seat envelope.
function wcParkBench(m,x,z,a){wcRegisterStreetFurniture(m,'bench',x,0,z,a,.95,.76,.96);}
function wcNewCityCentralPark(t,props){
 if(!wcLocalNewCityActive()||!t||t.bounds[2]<=WC_PARK_BOUNDS[0]||t.bounds[0]>=WC_PARK_BOUNDS[2]||t.bounds[3]<=WC_PARK_BOUNDS[1]||t.bounds[1]>=WC_PARK_BOUNDS[3])return null;
 const audit={trees:0,benches:0,lamps:0,triangles:0},start=props.v.length,stone=[.60,.58,.52];
 WC_PARK_PATHS.forEach((p,i)=>wcParkRibbon(props,t,p,.055+i*.003));
 // Actual paved circular plaza and raised stone fountain, water and central tier.
 wcParkCircle(props,t,5.15,8.05,.072,.072,[.63,.60,.53],9.6);
 wcParkCircle(props,t,5.00,5.15,.072,.32,stone,33.5);
 wcParkCircle(props,t,4.65,5.15,.38,.38,[.71,.68,.59],33.5);
 wcParkCircle(props,t,4.65,4.65,.17,.38,[.49,.47,.42],33.5);
 wcParkCircle(props,t,0,4.65,.185,.185,[.10,.28,.31],7);
 wcParkCircle(props,t,0,.72,.19,.19,[.55,.52,.45],33.5,24);
 wcParkCircle(props,t,.60,.60,.19,1.05,stone,33.5,24);
 wcParkCircle(props,t,.60,1.05,1.05,1.08,stone,33.5,24);
 wcParkCircle(props,t,1.05,1.05,1.08,1.18,stone,33.5,24);
 wcParkCircle(props,t,0,1.05,1.18,1.18,[.12,.33,.36],7,24);
 // Basin collider is exact 48-sided ring, not an oversized blocking square.
 if(wcParkOwn(t,...WC_PARK_C)){const [x,z]=WC_PARK_C,r=5.15,ring=Array.from({length:48},(_,i)=>[x+r*Math.cos(i/48*Math.PI*2),z+r*Math.sin(i/48*Math.PI*2)]);wcLocalGridInsert(t,{base:0,b:[x-r,z-r,x+r,z+r],rings:[ring],wcPark:'basin'});}
 for(let i=0;i<WC_PARK_TREES.length;i++){
  const [x,z]=WC_PARK_TREES[i];if(!wcParkOwn(t,x,z)||wcParkPathAt(x,z,.65)||Math.hypot(x-WC_PARK_C[0],z-WC_PARK_C[1])<8.9)continue;
  const h=5.2+(i*7%11)*.27;
  wcRegisterTree(props,x,0,z,31+i,h);t.wcTrees.push({x,y:0,z,h,side:0});audit.trees++;
  wcParkCollider(t,x,z,.22,.22,0,'tree');
 }
 for(const [x,z,a] of WC_PARK_BENCHES){if(!wcParkOwn(t,x,z)||wcParkPathAt(x,z,.38)||Math.hypot(x-WC_PARK_C[0],z-WC_PARK_C[1])<9)continue;
  wcParkBench(props,x,z,a);wcParkCollider(t,x,z,.94,.33,a,'bench');audit.benches++;
 }
 for(const [x,z] of WC_PARK_LAMPS){if(!wcParkOwn(t,x,z)||wcParkPathAt(x,z,.15))continue;
  wcRegisterStreetFurniture(props,'lamp',x,0,z,0,3.34/3.26445);
  t.wcLamps.push({x,z,y:0,headX:x,headZ:z,headY:3.34,ground:0,side:0});wcParkCollider(t,x,z,.115,.115,0,'lamp');audit.lamps++;
 }
 audit.triangles=(props.v.length-start)/30;t.wcCentralPark=audit;return audit;
}

// Wurst City new-city Luna Pier Park. Original metric mesh, inside approved reserve.
const WC_LUNA_BOUNDS=[137,185,173,248];
const WC_LUNA_GREEN=[[139,185.8,142,209],[162,186,165,208],[143,202,147,208],[140,226,146,246],[165,224,166.3,247]];
function wcNewLunaGrassAt(x,z){return WC_LUNA_GREEN.some(b=>x>=b[0]&&x<=b[2]&&z>=b[1]&&z<=b[3]);}
function wcNewLunaGeometry(b){
 const C={concrete:[.47,.45,.40],pave:[.52,.49,.43],wood:[.37,.23,.13],metal:[.22,.25,.27],steel:[.57,.60,.63],navy:[.09,.20,.27],red:[.59,.18,.11],cream:[.81,.73,.60],grass:[.28,.41,.19],black:[.07,.08,.08],flower:[.58,.22,.28],warm:[.98,.65,.25],blue:[.28,.66,.96],teal:[.27,.79,.71]};
 const solid=[],trees=[],lamps=[],benches=[];
 const hit=(x,z,w,d)=>{solid.push({base:0,b:[x-w/2,z-d/2,x+w/2,z+d/2],rings:[[[x-w/2,z-d/2],[x+w/2,z-d/2],[x+w/2,z+d/2],[x-w/2,z+d/2]]],wcLuna:true});};
 const box=(x,y,z,w,h,d,c,m=0,s=false)=>{b.box(x,y,z,w,h,d,c,m);if(s)hit(x,z,w,d);};
 const floor=(x,z,X,Z,y,c,m=33.5)=>b.floor(x,z,X,Z,y,c,m);
 const N=v=>{const l=Math.hypot(...v)||1;return v.map(q=>q/l);}, cross=(a,c)=>[a[1]*c[2]-a[2]*c[1],a[2]*c[0]-a[0]*c[2],a[0]*c[1]-a[1]*c[0]];
 function beam(A,B,r,col,mat=0,n=6){
  const u=N(B.map((v,k)=>v-A[k])),a=N(cross(u,Math.abs(u[1])<.9?[0,1,0]:[1,0,0])),c=cross(u,a);
  const p=(o,t)=>o.map((v,k)=>v+r*(a[k]*Math.cos(t)+c[k]*Math.sin(t)));
  for(let i=0;i<n;i++){const t=2*Math.PI*i/n,T=2*Math.PI*(i+1)/n;b.quad(p(A,t),p(A,T),p(B,T),p(B,t),col,mat);}
 }
 const window=(x,y,z,w,h,d,c=C.warm)=>box(x,y,z,w,h,d,c,4.35);
 // Entry plaza and continuous boardwalk at ground height; no raised invisible platform.
 floor(137.1,185.2,172.8,247.8,.012,C.pave);
 for(const q of WC_LUNA_GREEN)floor(q[0],q[1],q[2],q[3],.019,C.grass,6);
 floor(137.1,211.0,170.8,222.0,.021,[.59,.56,.49]);
 for(let z=185.55;z<247.5;z+=.36)floor(166.4,z,172.45,z+.335,.027,C.wood.map((v,i)=>v*(.86+.12*Math.sin(z*12.7+i))),33.5);
 for(let z=186;z<=247;z+=3.8){box(172.45,.025,z,.18,1.08,.18,C.cream,33.5,true);box(166.45,.025,z,.15,.13,.15,C.metal);}
 for(let z=186;z<247;z+=3.8){const Z=Math.min(247,z+3.8);box(172.45,.84,(z+Z)/2,.12,.12,Z-z,C.wood,33.5);box(172.45,.40,(z+Z)/2,.06,.045,Z-z,C.metal,0);hit(172.45,(z+Z)/2,.16,Z-z);}
 // Entry sign supported by stone plinths, with readable modeled lettering.
 for(const z of [211.1,222.3]){box(144,.02,z,1.15,.42,1.15,C.concrete,33.5,true);box(144,.44,z,.38,4.02,.38,C.navy,33.7);}
 box(144,3.8,216.7,.34,.82,11.6,C.navy,33.7);
 box(143.77,3.77,216.7,.09,.055,11.7,C.steel);
 const glyph={L:['100','100','100','100','111'],U:['101','101','101','101','111'],N:['1001','1101','1011','1001','1001'],A:['010','101','111','101','101'],P:['110','101','110','100','100'],I:['111','010','010','010','111'],E:['111','100','110','100','111'],R:['110','101','110','101','101']};
 const str='LUNA PIER';let pos=212.65;
 for(const ch of str){if(ch===' '){pos+=.40;continue;}const rows=glyph[ch],n=rows[0].length;for(let i=0;i<5;i++)for(let j=0;j<n;j++)if(rows[i][j]==='1')box(143.79,4.36-i*.115,pos+j*.115,.045,.112,.112,C.warm,4.405);pos+=(n+1)*.115;}
 // Food stands and ticket kiosk, real walls, roof, trim, service hatch, window frames, door.
 function kiosk(x,z,w,d,facade,awning){
  box(x,.02,z,w,2.85,d,facade,2.1,true);box(x,2.85,z,w+.32,.19,d+.31,C.navy,33.5);
  for(const s of [-1,1]){box(x+s*(w/2-.12),.15,z+d/2+.03,.18,2.47,.09,C.cream,33.5);}
  box(x,.94,z+d/2+.035,w*.67,1.29,.10,C.steel);window(x,1.04,z+d/2+.10,w*.59,1.07,.045,C.warm);
  box(x,.94,z+d/2+.22,w*.74,.13,.46,C.wood,33.5);
  box(x-w*.32,.04,z-d/2-.02,.72,2.05,.08,C.navy,33.7);window(x-w*.32,1.25,z-d/2-.07,.42,.55,.025,C.blue);
  const aw=d/2+.11;for(let i=0;i<12;i++){const xx=x-w*.46+(i+.5)*w*.92/12; b.quad([xx-w*.46/12,2.55,z+aw],[xx+w*.46/12,2.55,z+aw],[xx+w*.46/12,2.10,z+aw+.82],[xx-w*.46/12,2.10,z+aw+.82],i%2?awning:C.cream,33.5);}
  for(const s of [-1,1])beam([x+s*w*.43,1.98,z+aw+.78],[x+s*w*.43,2.66,z+aw],.035,C.steel);
 }
 kiosk(145.5,199,5,4,C.red,C.red);kiosk(158.3,200.0,5.5,4,C.cream,C.navy);kiosk(148.8,207.3,3.1,2.8,C.navy,C.red);
 // Compact carousel canopy and raised circular platform with an access ramp.
 const cx=151.9,cz=192.1,r=4.8;
 for(let i=0;i<20;i++){const a=i*Math.PI/10,A=(i+1)*Math.PI/10,p=(t,y,r)=>[cx+r*Math.cos(t),y,cz+r*Math.sin(t)];
  b.tri([cx,.11,cz],p(A,.11,r),p(a,.11,r),C.wood,33.5);
  b.quad(p(a,.02,r),p(A,.02,r),p(A,.11,r),p(a,.11,r),C.cream,33.5);
  b.tri([cx,4.72,cz],p(a,3.62,r),p(A,3.62,r),i%2?C.red:C.cream,33.5);
  b.quad(p(a,3.48,r),p(A,3.48,r),p(A,3.62,r),p(a,3.62,r),C.navy,33.7);
 }
 box(cx,.08,cz,.42,4.51,.42,C.steel,0,true);
 for(let i=0;i<8;i++){const a=i*Math.PI/4,x=cx+3.3*Math.cos(a),z=cz+3.3*Math.sin(a);
  beam([x,.11,z],[x,3.72,z],.05,C.steel);hit(x,z,.13,.13);
  b.ell(x,.91,z,.42,.39,.61,i%2?C.red:C.navy,9,5);b.ell(x,.70,z+.47,.22,.32,.25,C.cream,8,5);box(x,1.15,z,.48,.12,.43,C.wood);box(x,3.53,z,.18,.09,.18,C.warm,4.405);
 }
 // Ferris wheel: explicit metal rim pair, axle, sixteen truss spokes, and eight cabins.
 const wx=157.7,wz=234.0,wy=12.4,wr=9.7;
 function wheelPoint(t,xx){return [xx,wy+wr*Math.sin(t),wz+wr*Math.cos(t)];}
 for(const side of [-1,1]){
  const X=wx+side*.76;
  for(let i=0;i<36;i++){const a=i*Math.PI/18,A=(i+1)*Math.PI/18;beam(wheelPoint(a,X),wheelPoint(A,X),.092,C.steel);
    if(i%3===0){const P=wheelPoint(a,X);box(P[0],P[1]-.08,P[2],.18,.16,.18,i%6===0?C.blue:C.warm,4.405);}
    if(i%6===0)beam(wheelPoint(a,X),wheelPoint(a,wx-side*.76),.08,C.steel);
  }
  for(let i=0;i<8;i++){const a=i*Math.PI/4;beam([X,wy,wz],wheelPoint(a,X),.048,C.steel);}
  for(const sideZ of [-1,1]){const x=wx+side*3.2,z=wz+sideZ*4.2;
   box(x,.025,z,1.10,.32,1.10,C.concrete,33.5,true);beam([x,.34,z],[X,wy,wz],.22,C.navy,0,8);}
 }
 beam([wx-1.6,wy,wz],[wx+1.6,wy,wz],.43,C.navy,33.7,12);
 for(let i=0;i<8;i++){const p=wheelPoint((i+.5)*Math.PI/4,wx),y=p[1]-1.20,z=p[2],col=i%2?C.navy:C.red;
  beam([wx,p[1],z],[wx,y+.84,z],.075,C.steel);box(wx,y,z,1.25,.36,1.37,col,33.7);box(wx,y+.83,z,1.38,.13,1.49,col,33.7);
  for(const side of [-1,1]){
   box(wx+side*.58,y+.36,z,.09,.47,1.37,C.steel);
   window(wx+side*.629,y+.40,z,.025,.40,1.18,C.teal);
   box(wx,y+.36,z+side*.64,1.20,.47,.09,C.steel);
   window(wx,y+.40,z+side*.69,1.07,.40,.025,C.warm);
  }
  // Lowest cabin still clears walking path (2.24m bottom at lowest angle).
 }
 // Queue rail and entry aperture on western side; collision only for actual rails/posts.
 for(const z of [225.8,242.0]){box(151.5,.025,z,.10,.95,6.6,C.metal);hit(151.5,z,.1,6.6);}
 for(const x of [151.7,153.4,155.1,156.8,158.5,160.2,161.9,163.6]){box(x,.025,224.9,.13,1.02,.13,C.metal);box(x,.025,243.2,.13,1.02,.13,C.metal);hit(x,224.9,.15,.15);hit(x,243.2,.15,.15);}
 box(157.8,.77,224.9,12.3,.09,.09,C.metal);hit(157.8,224.9,12.3,.1);box(157.8,.77,243.2,12.3,.09,.09,C.metal);hit(157.8,243.2,12.3,.1);
 // Promenade seating, lamp poles, planters and original trees where terrain is green.
 for(const z of [193.0,205.0,218.9,231.7,244.4]){
  const x=168.5,a=Math.PI/2;
  // Same actual 1.91 × .55m seat/collision envelope and two support colliders.
  // Source bench extends along local X, so rotate along the boardwalk.
  wcRegisterStreetFurniture(b,'bench',x,.02,z,a,.95,.76,.79);
  benches.push({x,z,a});for(const zz of [z-.75,z+.75])hit(x,zz,.42,.17);hit(x,z,.55,1.91);
 }
 for(const z of [189.3,203.5,213.1,226.9,240.2]){
  const x=171.0,y=.02;
  // Actual source diffuser at 3.324m, not a random-colour architectural
  // window. Ground base .297m × .77 fits original .23m collider.
  wcRegisterStreetFurniture(b,'lamp',x,y,z,0,1,.77,.77);
  lamps.push({x,z,y,headX:x,headZ:z,headY:y+3.324,ground:y,side:0});hit(x,z,.23,.23);
 }
 function planter(x,z,w,d){box(x,.02,z,w,.27,d,C.concrete,33.5,true);floor(x-w/2+.10,z-d/2+.10,x+w/2-.10,z+d/2-.10,.29,[.22,.16,.10],33.1);
  for(let i=0;i<5;i++){const sx=x+(i-2)*w*.15;beam([sx,.29,z],[sx,.52,z],.023,C.grass);b.ell(sx,.54,z,.15,.09,.12,i%2?C.flower:C.warm,7,4);}
 }
 for(const z of [190,207,229,245])planter(164.1,z,1.25,1.0);
 for(const [i,z] of [187.9,206,230.9,243.6].entries()){
  const x=140.8,y=.02,h=4.60+i*.12;
  wcRegisterTree(b,x,y,z,101+i,h);trees.push({x,y,z,h,side:0});hit(x,z,.36,.36);
 }
 return {solid,bounds:WC_LUNA_BOUNDS,trees,lamps,benches};
}
// Tile-owned geometry; do not generate in every streamed tile or normal Wurst world.
function wcNewLunaAddTile(t,props){
 if(!wcLocalNewCityActive()||t.z!==14||t.bounds[0]>137||t.bounds[1]>185||t.bounds[2]<173||t.bounds[3]<248)return false;
 const park=wcNewLunaGeometry(props);
 for(const f of park.solid)wcLocalGridInsert(t,f);
 t.wcTrees.push(...park.trees);t.wcLamps.push(...park.lamps);
 t.wcLuna={solids:park.solid.length,bounds:park.bounds,trees:park.trees.length,lamps:park.lamps.length,benches:park.benches.length};return true;
}

// Paved transfer plazas in the original small reserves now serve the full-scale islands.
function wcNewCityTransferPlazas(t,props){
 const areas=wcLocalMetadata?.expansion?.accessPlazas||[];
 if(!areas.length)return;
 const add=(x,z,w,d)=>{
  if(x<t.bounds[0]||x>=t.bounds[2]||z<t.bounds[1]||z>=t.bounds[3])return;
  const metal=[.24,.27,.28],warm=[.72,.80,.85];
  props.box(x,.02,z,w,.16,d,[.50,.49,.45],9.6);
  props.box(x,3.38,z,w+.14,.16,d+.12,metal,33.7);
  props.box(x,.16,z-d/2+.12,w,2.95,.09,warm,4.35);
  for(const X of [x-w/2+.18,x+w/2-.18])for(const Z of [z-d/2+.18,z+d/2-.18]){
   props.box(X,.16,Z,.16,3.25,.16,metal,33.7);wcParkCollider(t,X,Z,.12,.12,0,'transfer-post');
  }
  wcParkCollider(t,x,z-d/2+.12,w/2,.08,0,'transfer-back');
  for(const X of [x-w*.25,x+w*.25]){wcParkBench(props,X,z-.68,0);wcParkCollider(t,X,z-.68,.94,.33,0,'transfer-bench');}
  props.box(x,3.30,z+d*.22,w*.66,.065,.09,[.96,.89,.67],5);
 };
 add(63,299,9,4.8);add(115,330,9,4.8);add(164,94,6,3.6);add(164,138,6,3.6);
}
/* Conservative ground-level source wall slice collision. Insert after t.grid init. */
function wcFacilityColliderGrid(t){
 for(const [x,z,X,Z] of (t.facilityWalls||[])){
  const dx=X-x,dz=Z-z,L=Math.hypot(dx,dz);if(L<.01)continue;
  const r=.18,nx=-dz/L*r,nz=dx/L*r,ux=dx/L*r,uz=dz/L*r;
  const ring=[[x-ux+nx,z-uz+nz],[x-ux-nx,z-uz-nz],[X+ux-nx,Z+uz-nz],[X+ux+nx,Z+uz+nz]];
  const bounds=[Math.min(...ring.map(p=>p[0])),Math.min(...ring.map(p=>p[1])),Math.max(...ring.map(p=>p[0])),Math.max(...ring.map(p=>p[1]))];
  wcLocalGridInsert(t,{base:0,b:bounds,rings:[ring],wcFacilityWall:true});
 }
}

function wcLocalBuild(t){
 const ground=new Mesh(),sea=new Mesh(),roads=new Mesh(),props=new Mesh(),far=new Mesh(),b=t.bounds;
 sea.floor(b[0],b[1],b[2],b[3],-1,[.08,.32,.43],7);
 for(const p of (t.renderLand||t.land))poly(ground,[p],0,[.34,.46,.25],6);
 if(wcLocalNewCityActive())for(const p of (t.accessPlazas||[]))poly(ground,[p],.025,[.55,.53,.49],9.6);
 t.wcRoadAt=wcRoadLocal(wcLocalRoadSegments(t.roads));t.wcRoadMaskAt=wcLocalRoadMaskIndex(wcLocalRoadSegments(t.roadMask));t.wcJunctionNodes=wcLocalJunctionIndex(t);
 const near=wcSpatialBuildings(t.buildings,f=>f.b),tangent=wcRoadLocal(wcRoadSegments(t.roads));
 if(wcLocalNewCityActive()){t.wcPavingAudit={seamTriangles:0,frontagePolygons:0};t.wcWalkBuildingAt=(x,z)=>near(x,z,.08).some(f=>wcPointRing(x,z,f.rings[0]));}
 for(const r of t.roads)wcLocalRoadMesh(roads,r,t);wcLocalRoadJoints(roads,t);
 if(wcLocalNewCityActive()){wcLocalPavingNodeFills(roads,t);t.wcWalkBuildingAt=null;}
 t.wcAccessAudit={houses:0,entrances:0,blocked:0};
 for(const f of t.buildings){if(!f.owned)continue;t.wcAccessAudit.houses++;
  const col=wcLocalPalette(f.id)[0];
  if(wcLocalNewCityActive()){for(const part of wcLocalMassing(f))wcLocalBox(far,part,col);}else wcLocalBox(far,f,col);const edges=wcRectEdges(f),clear=(x,z)=>wcLocalOnLand(t,x,z)&&wcLocalRoadClearance(t,x,z)>=.15&&!near(x,z,.35).some(o=>o!==f&&wcPointRing(x,z,o.rings[0]));
  const e=wcChooseEntry(edges,tangent(f.x,f.z),clear,f.a);f.wcEntry=e;
  if(e)t.wcAccessAudit.entrances++;else t.wcAccessAudit.blocked++;
 }
 if(wcLocalNewCityActive())wcLocalFrontagePaving(roads,t,near,wcLocalRoadMaskIndex(wcLocalRoadSegments(t.roadMask),5));
 wcGeoEntryGrid(t);t.grid=new Map();for(const f of t.buildings)wcLocalGridInsert(t,f);if(wcLocalNewCityActive())wcFacilityColliderGrid(t);
 const micro=wcLocalStreetDetails(t.roads.filter(r=>!r.airport),{surface:(x,z,on)=>wcLocalHeight(t,x,z),available:(x,z,on)=>x>b[0]+1&&x<b[2]-1&&z>b[1]+1&&z<b[3]-1&&wcLocalOnLand(t,x,z)&&!wcLocalReserved(x,z)&&!near(x,z,.1).some(f=>wcPointRing(x,z,f.rings[0]))&&(on?t.wcRoadAt(x,z).some(r=>wcRoadDistance(x,z,r)<r.w/2):t.wcRoadAt(x,z).some(r=>{const d=wcRoadDistance(x,z,r)-r.w/2;return d>.18&&d<1.8;}))});
 t.wcTrees=wcLocalStreetTrees(t,props,near);t.wcTrees.push(...wcLocalLandscapeTrees(t,props,near));t.wcLamps=wcLocalStreetLamps(t,props,near);t.wcHydrants=wcLocalHydrants(t,props,near);
 if(wcLocalNewCityActive()){wcNewCityCentralPark(t,props);wcNewLunaAddTile(t,props);wcNewCityTransferPlazas(t,props);}
 // Source-only tree/furniture data; no duplicate ellipsoid far-tree mesh.
 t.wcTreeOriginal=props.wcOriginal||[];props.wcOriginal=[];
 for(const m of [ground,sea,roads,props])if(m.v.length||m.wcOriginal?.length)t.meshes.push(m.upload());t.meshes.push(...micro.chunks.map(q=>q.m));
 if(far.v.length){const m=far.upload();m.wcLocalFar=true;t.meshes.push(m);}
 // Grass always uses the same road, sidewalk, building and water mask as this tile.
 t.wcGround=(x,z)=>wcLocalGrassGround(t,x,z);
}
const wcLocalShells=new Map();
function wcLocalClosedShell(id){
 if(wcLocalShells.has(id))return wcLocalShells.get(id);
 const b=new Mesh(),roof=wcLocalPalette(id)[2];b.box(0,0,0,1,1,1,[1,1,1],33.5);
 b.box(0,.98,0,1.015,.025,1.015,roof,33.5);
 // Closed envelope with restrained façade details, never a partial triangle cloud.
 for(let y=.20;y<.93;y+=.23)for(let x of [-.30,0,.30]){
  for(const z of [-.503,.503])b.box(x,y,z,.16,.12,.012,[.24,.32,.38],4.12);
  for(const X of [-.503,.503])b.box(X,y,x,.012,.12,.16,[.24,.32,.38],4.12);
 }
 const mesh=b.upload();wcLocalShells.set(id,mesh);return mesh;
}
const wcLocalNewCityShells=new Map();let wcLocalNewCityDoor=null;
function wcLocalNewCityShell(id,plain=false){
 const family=id%3,key=family+(plain?10:0);if(wcLocalNewCityShells.has(key))return wcLocalNewCityShells.get(key);
 // Detailed building is drawn first. A plain structural backing is behind
 // the new wall plane; fake shader windows must never compete with real glass.
 const m0=plain?(family===2?33.3:33.5):2+family*.1,b=new Mesh();
 b.box(0,0,0,1,1,1,[1,1,1],m0);
 // Fixed-height roof cap is emitted separately in wcLocalMassingDraw.
 const m=b.upload();wcLocalNewCityShells.set(key,m);return m;
}
// Street-level architectural detail stays in the facade budget; upper floors
// get properly sized 3m fallback windows and cheap roof silhouettes.
const wcArchDecorCache=new Map();let wcArchDecorBudget=0,wcArchDecorBuilds=0;
function wcArchDecorBegin(){wcArchDecorBudget=quality>=3?7000:quality===2?4000:1800;wcArchDecorBuilds=quality>=3?4:quality===2?3:2;}
function wcArchEntryFace(part){
 return part.podium&&part.wcEntry&&Number.isFinite(part.wcEntry.a)?((Math.round((part.wcEntry.a-part.a)/(Math.PI/2))%4)+4)%4:-1;
}
function wcArchDecorGeometry(part){
 const a=part.arch,[nx,nz,F]=wcTowerShape(part),fh=1/F,h=part.h,b=new Mesh(),f=a.family,v=a.variant,q=Math.floor(a.pattern/4);
 // Architectural material colors: actual scanned brick or concrete (existing
 // textures), not a checkerboard. Bands stay in the rendered/collision parcel.
 const stone=f===5||f===7?[.34,.40,.43]:f===8?[.81,.80,.71]:f===1?[.62,.55,.44]:[.61,.59,.53],metal=[.22,.25,.26],roof=[.27,.28,.29];
 const band=(y,height,colour=stone,mat=33.5,skip=-1)=>{
  if(skip!==2)b.box(0,y,-.485,.966,height,.026,colour,mat);
  if(skip!==0)b.box(0,y,.485,.966,height,.026,colour,mat);
  if(skip!==3)b.box(-.485,y,0,.026,height,.944,colour,mat);
  if(skip!==1)b.box(.485,y,0,.026,height,.944,colour,mat);
 };
 // A parapet profile rather than the same solid slab on every roof.
 band(1-.024/h,(f===5||f===7?.13:f===2||f===8?.28:.19)/h,stone);
 if(f===0||f===1||f===4||f===9)band(1-.20/h,.10/h,stone);
 if(f===1||f===0||f===2){band(.18/h,.17/h,stone,33.5,wcArchEntryFace(part));}
 if(f===5||f===7||f===6){
  // Industrial/modern expressed beams and metal cladding rhythm. One/two
  // actual bands per building instead of overdraw on every window.
  band((F>1?fh:0.80),.13/h,metal,33.5);
  if(F>3)band(Math.floor(F*.55)*fh,.10/h,metal,33.5);
 }else if(f===3||f===9){
  // A continuous stone fascia over ground-floor storefronts. Same entrance
  // remains unobstructed; not a new walkable canopy or fake doorway.
  band(Math.min(.96,fh-.10/h),.24/h,f===3?metal:stone);
 }else if(f===4||f===8){
  // Source window reveals receive slim raised horizontal sill bands, a
  // different apartment/coastal facade rhythm from townhouse and workshop.
  for(let r=1;r<Math.min(F,5);r+=2)band(r*fh+.07/h,.11/h,stone);
  // Shallow French balconies protect the upper source window openings.
  // The railing remains inside the building footprint and does not create
  // a walkable ledge across the sidewalk. Keep sparsely repeated bays.
  if(F>1&&part.podium)for(let r=1;r<Math.min(F,4);r++)for(let j=0;j<nx;j++){
   if((j+r+a.pattern)%3!==0)continue;
   const x=(j+.5)/nx-.5,w=.53/nx,y=r*fh+.26/h,height=.65/h,bar=.035/h;
   for(const z of [-.487,.487]){
    const depth=Math.min(.012,.065/part.d);
    b.box(x,y,z,w,bar,depth,metal,33.7);
    b.box(x,y+height,z,w,bar,depth,metal,33.7);
    for(const k of [-.44,0,.44])b.box(x+k*w,y,z,.025/part.w,height,depth,metal,33.7);
   }
  }
 }
 // An inset vertical pilaster on each side creates row-house rhythm.
 if(f===0||f===2||f===4||f===9){
  const w=Math.min(.035,.22/part.w),d=Math.min(.035,.22/part.d);
  for(const x of [-.47,.47])for(const z of [-.485,.485])b.box(x,0,z,w,1-.28/h,.026,stone,33.5);
  for(const z of [-.47,.47])for(const x of [-.485,.485])b.box(x,0,z,.026,1-.28/h,d,stone,33.5);
 }
 // Four distinct low parapet/roofline profiles complement the window
 // rhythms. All caps remain below the existing 0.34m rooftop allowance.
 if(q===1){
  for(const x of [-.435,.435])for(const z of [-.435,.435])b.box(x,1-.10/h,z,.085,.38/h,.085,stone,33.5);
 }else if(q===2){
  b.box(0,1,0,.62,.22/h,.22,roof,33.5);
  b.box(0,1+.22/h,0,.65,.05/h,.25,metal,33.7);
 }else if(q===3){
  band(1-.12/h,.07/h,metal,33.7);
  for(const x of [-.30,.30])b.box(x,1,0,.13,.24/h,.55,roof,33.5);
 }
 if(v===0&&(f===1||f===4||f===5||f===6||f===7)&&h>8&&q<2){
  b.box(.18,1,.13,.22,.28/h,.22,roof,33.5);
  b.box(.18,1+.28/h,.13,.25,.045/h,.25,metal,33.5);
 }else if(v===1&&h>8&&q<2){
  // Small actual skylight cap on an existing roof, not a new building story.
  b.box(-.13,1,-.15,.22,.18/h,.28,roof,33.5);
  b.box(-.13,1+.18/h,-.15,.24,.035/h,.30,metal,33.5);
 }
 return b;
}
function wcArchDecorDraw(part,dist){
 if(!part.arch||dist>(quality>=3?68:quality===2?52:32)||wcArchDecorBudget<12)return;
 const [nx,nz,F]=wcTowerShape(part),key=[part.arch.code,part.arch.pattern,part.podium?1:0,wcArchEntryFace(part),nx,nz,F,Math.round(part.h*4),Math.round(part.w*4),Math.round(part.d*4)].join(':');
 let mesh=wcArchDecorCache.get(key);
 if(!mesh){if(wcArchDecorBuilds<=0)return;wcArchDecorBuilds--;const b=wcArchDecorGeometry(part);if(b.v.length/30>wcArchDecorBudget)return;mesh=b.upload();wcArchDecorCache.set(key,mesh);
  while(wcArchDecorCache.size>96){const [k,v]=wcArchDecorCache.entries().next().value;gl.deleteBuffer(v.b);if(bound===v)bound=null;wcArchDecorCache.delete(k);}
 }else{wcArchDecorCache.delete(key);wcArchDecorCache.set(key,mesh);}
 if(mesh.n/3>wcArchDecorBudget)return;wcArchDecorBudget-=mesh.n/3;
 draw(mesh,part.x,part.y,part.z,part.a,white,[part.w,part.h,part.d]);
}
// Distance to the actual rotated wall/footprint, not the building centroid.
// A wide building can be directly beside the player while its center is far away.
function wcLocalFacadeDistance(f,eye){
 const dx=eye[0]-f.x,dz=eye[2]-f.z,c=Math.cos(f.a||0),s=Math.sin(f.a||0);
 const x=c*dx-s*dz,z=s*dx+c*dz;
 return Math.hypot(Math.max(0,Math.abs(x)-f.w*.5),Math.max(0,Math.abs(z)-f.d*.5));
}
function wcLocalFacadeVisible(f,eye){
 const v=typeof wcFacadeView==='undefined'?null:wcFacadeView;
 if(!v)return true;
 const dx=f.x-eye[0],dz=f.z-eye[2],r=Math.hypot(f.w*.5,f.d*.5)+1.4;
 const depth=dx*v[0]+dz*v[1],side=Math.abs(dx*v[1]-dz*v[0]);
 return depth+r>=0&&side<=Math.max(0,depth)*2.1+r*2.35;
}
function wcLocalFacadeScore(f,eye){
 return (wcLocalFacadeVisible(f,eye)?0:10000)+wcLocalFacadeDistance(f,eye);
}
function wcLocalTileDetailScore(t,eye){
 const b=t.bounds,f={x:(b[0]+b[2])*.5,z:(b[1]+b[3])*.5,w:b[2]-b[0],d:b[3]-b[1],a:0};
 return wcLocalFacadeScore(f,eye);
}
function wcGeoRenderSize(cssW,cssH,rat,preset,resScale){
 const W=Math.max(1,Number(cssW)||1),H=Math.max(1,Number(cssH)||1),cap=preset>=3?2600:preset===2?1800:1250;
 const dpr=Math.max(1,Math.min(preset>=3?2:preset===2?1.45:1,Number(rat)||1));
 const scale=Math.max(.4,Math.min(1,Number.isFinite(resScale)?resScale:1)),fac=Math.min(dpr,cap/Math.max(W,H))*scale;
 return [Math.max(1,Math.floor(W*fac)),Math.max(1,Math.floor(H*fac))];
}
function wcLocalMassingDraw(f,eye,shadow=false){
 const parts=wcLocalMassing(f),col=wcLocalPalette(f.id)[0],distance=wcLocalFacadeDistance(f,eye),centerDistance=Math.hypot(f.x-eye[0],f.z-eye[2]),detailEligible=!shadow&&wcLocalFacadeVisible(f,eye);let podiumDetailed=false;
 for(const part of parts){
  const source=wcTowerSource(part),seed=wcTowerSeed(f),common={...part,source,seed},variant=part.arch.variant;
  const detail=detailEligible&&part.podium&&wcDrawFacade({w:part.w,d:part.d,h:part.h,source,a:f.a,col,deep:true,eye,entry:f.wcEntry,variant,arch:part.arch},f.x,part.y,f.z,distance);if(part.podium)podiumDetailed=detail;
  if(shadow||detail){
   const inset=detail?1.02:.22;
   draw(wcLocalNewCityShell(f.id,true),part.x,part.y,part.z,part.a,col,[part.w-inset,part.h,part.d-inset]);
  }else if(detailEligible&&!part.podium&&quality>=2&&eye[1]>=part.y+1.5&&eye[1]<=part.y+part.h+5&&distance<22){
   // Aerial/upper-storey approach: nearest real three-floor source slice,
   // remaining height stays exact source-baked LOD. Street-level never spends
   // nearby podium budgets on the top of a skyscraper.
   const F=wcTowerShape(part)[2],fh=part.h/F,N=Math.min(3,F),i=Math.max(0,Math.min(F-N,Math.floor((eye[1]-part.y)/fh)-1)),y=part.y+i*fh,h=N*fh;
   const d3=Math.hypot(wcLocalFacadeDistance(part,eye),eye[1]-(y+h*.5));
   const high=wcDrawFacade({w:part.w,d:part.d,h,source,a:f.a,col,deep:true,eye,variant,arch:part.arch,floors:N,noBase:i>0||part.y>0,noRoof:i+N<F},f.x,y,f.z,d3);
   if(high){
    if(i>0)wcTowerLODDraw({...common,h:i*fh,floors:i},col);
    draw(wcLocalNewCityShell(f.id,true),part.x,y,part.z,part.a,col,[part.w-1.02,h,part.d-1.02]);
    if(i+N<F)wcTowerLODDraw({...common,y:y+h,h:(F-i-N)*fh,floors:F-i-N,floorOffset:i+N},col);
   }else wcTowerLODDraw(common,col,eye);
  }else{
   // Every upper tower and every budget-limited/distant podium uses actual
   // source-baked wall/window meshes. No fake M2 checkerboard.
   if(!wcTowerLODDraw(common,col,detailEligible?eye:null))draw(wcLocalNewCityShell(f.id,true),part.x,part.y,part.z,part.a,col,[part.w-.22,part.h,part.d-.22]);if(part.podium&&wcMidFacadeLastDoorInset)podiumDetailed=true;
  }
  if(!shadow&&detailEligible)wcArchDecorDraw(part,distance);
 }
 return podiumDetailed;
}
function wcLocalDrawTile(t,eye,shadow=false){
 const newCity=wcLocalNewCityActive();
 for(const m of t.meshes){if(m.wcFacility&&shadow&&(eye[0]<t.bounds[0]-100||eye[0]>t.bounds[2]+100||eye[2]<t.bounds[1]-100||eye[2]>t.bounds[3]+100))continue;if(m.wcLocalTreeFar){continue;}else if(m.wcLocalFar){cc45Range(-94,132);draw(m);cc45Range();}else draw(m);}
 wcFurnitureDrawTile(t,eye,shadow);
 if(shadow){cc45Range(94,132);for(const f of t.buildings){if(!f.owned||Math.hypot(f.x-eye[0],f.z-eye[2])>145)continue;if(newCity){wcLocalMassingDraw(f,eye,true);continue;}const a=wcLocalMetadata.assets[f.id],near=Math.hypot(f.x-eye[0],f.z-eye[2])<(quality===1?42:80),m=near?wcLocalAssetCache.get('detail/'+f.id)?.mesh:wcLocalAssetCache.get('model/'+f.id)?.mesh;if(m)draw(m,f.x,0,f.z,f.a,white,[f.w/a[2],f.h/a[3],f.d/a[4]]);else draw(wcLocalClosedShell(f.id),f.x,0,f.z,f.a,white,[f.w,f.h,f.d]);}cc45Range();return;}
 cc45Range(94,132);
 for(const f of (newCity?t.buildings.slice().sort((a,b)=>wcLocalFacadeScore(a,eye)-wcLocalFacadeScore(b,eye)||Math.hypot(a.x-eye[0],a.z-eye[2])-Math.hypot(b.x-eye[0],b.z-eye[2])):t.buildings)){if(!f.owned||Math.hypot(f.x-eye[0],f.z-eye[2])>145)continue;const a=wcLocalMetadata.assets[f.id],dist=Math.hypot(f.x-eye[0],f.z-eye[2]),near=dist<(quality===1?42:80);
  if(newCity){const detailed=wcLocalMassingDraw(f,eye,false);if(f.wcEntry&&dist<40){if(!wcLocalNewCityDoor){const b=new Mesh();b.v.push(...wcFacadeDoor(1.38).v);wcLocalNewCityDoor=b.upload();}const e=f.wcEntry,offset=detailed?.18:0;draw(wcLocalNewCityDoor,e.x-Math.sin(e.a)*offset,0,e.z-Math.cos(e.a)*offset,e.a,white,unit);}continue;}
  const full=near&&wcLocalMetadata.detailModels?.includes(f.id)?wcLocalAsset(f.id,true):null;
  // Never show the open, decimated triangle LOD to a nearby player. Pending/missing
  // models use a coherent closed shell until the complete original geometry is ready.
  const m=full||(!near?wcLocalAsset(f.id):null),s=m?[f.w/a[2],f.h/a[3],f.d/a[4]]:[f.w,f.h,f.d];
  draw(m||wcLocalClosedShell(f.id),f.x,0,f.z,f.a,m?white:wcLocalPalette(f.id)[0],s);
  // Source façades provide their own doors; avoid an unattached decorative door
  // on the bounding box of an irregular or recessed original building.
 }
 cc45Range();
}

