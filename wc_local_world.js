// The large hand-drawn V14 world uses local, metric 512m tiles. Source-derived
// building models and Airport V4 geometry are loaded only in the vicinity.
let wcLocalMetadata=null,wcLocalAssetCache=new Map(),wcLocalAssetQueue=[],wcLocalAssetBusy=0;
function wcLocalTriangulate(v,holes,dim){const out=[];for(let i=1;i<v.length/dim-1;i++)out.push(0,i,i+1);return out;}
function wcLocalTileDecode(raw){
 const t={...raw,dem:null,water:[],parks:[],labels:[],meshes:[],buildings:[],roads:[]};
 const decode=r=>{const [a,b,w,kind]=r;return {points:[a.slice(0,2),b.slice(0,2)],heights:[a[2],b[2]],w,bridge:kind===1,airport:kind===2,water:false};};
 t.roads=raw.roads.map(decode);t.roadMask=(raw.roadMask||raw.roads).map(decode);
 for(const h of raw.houses){const [id,x,z,a,w,H,d,owned,added=false]=h,cs=Math.cos(a),sn=Math.sin(a),ring=[[-w/2,-d/2],[w/2,-d/2],[w/2,d/2],[-w/2,d/2]].map(([X,Z])=>[x+cs*X+sn*Z,z-sn*X+cs*Z]);
  t.buildings.push({id,x,z,a,w,d,h:H,base:0,b:bbox(ring),rings:[ring],owned,added});
 }return t;
}
function wcLocalHarborZone(x,z){const h=wcLocalMetadata?.landmarks?.harbor?.center;if(!h)return null;const X=x-h[0],Z=z-h[1];if((X/310)**2+(Z/200)**2>1)return null;return (X/215)**2+(Z/119)**2<1||(X>190&&Math.abs(Z)<49)?'water':'land';}
function wcLocalOnLand(t,x,z){const h=wcLocalHarborZone(x,z);return !!t&&(h==='water'?false:h==='land'?true:t.land.some(r=>inRing(x,z,r)));}
function wcLocalAtAirport(x,z,r=0){const a=wcLocalMetadata?.airport;return !!a&&Math.abs(x-a[0])<780+r&&Math.abs(z-a[1])<1900+r;}
// V14 pavement is two metres wide and 15 cm above the carriageway.
const WC_LOCAL_SIDEWALK=2,WC_LOCAL_CURB=.15;
function wcLocalReserved(x,z,r=0){
 if(wcLocalAtAirport(x,z,r))return true;
 return Object.values(wcLocalMetadata?.landmarks||{}).some(m=>x>=m.bounds[0]-r&&x<=m.bounds[2]+r&&z>=m.bounds[1]-r&&z<=m.bounds[3]+r);
}
function wcLocalRoadMaskIndex(roads){
 const cell=12,grid=new Map();for(const r of roads){const x=r.a[0],z=r.a[1],X=x+r.dx,Z=z+r.dz,pad=r.w/2+WC_LOCAL_SIDEWALK+.5;
  for(let i=Math.floor((Math.min(x,X)-pad)/cell);i<=Math.floor((Math.max(x,X)+pad)/cell);i++)for(let j=Math.floor((Math.min(z,Z)-pad)/cell);j<=Math.floor((Math.max(z,Z)+pad)/cell);j++){const k=i+','+j;if(!grid.has(k))grid.set(k,[]);grid.get(k).push(r);}}
 return (x,z)=>grid.get(Math.floor(x/cell)+','+Math.floor(z/cell))||[];
}
function wcLocalRoadClearance(t,x,z){let d=Infinity;for(const r of (t.wcRoadMaskAt||t.wcRoadAt||(()=>[]))(x,z))d=Math.min(d,wcRoadDistance(x,z,r)-r.w/2);return d;}
function wcLocalHeight(t,x,z){
 if(!t?.wcRoadMaskAt&&!t?.wcRoadAt)return 0;let asphalt=null,pavement=null;
 for(const r of (t.wcRoadMaskAt||t.wcRoadAt)(x,z)){const L=r.l;if(L<.01)continue;const q=Math.max(0,Math.min(1,((x-r.a[0])*r.dx+(z-r.a[1])*r.dz)/L)),D0=Math.hypot(x-r.a[0]-q*r.dx,z-r.a[1]-q*r.dz),edge=D0-r.w/2,y=r.src.heights[0]*(1-q)+r.src.heights[1]*q;
  if(edge<=.01&&(!asphalt||edge<asphalt.edge))asphalt={edge,y};else if(edge<=WC_LOCAL_SIDEWALK&&!r.src.bridge&&!r.src.airport&&(!pavement||edge<pavement.edge))pavement={edge,y:y+WC_LOCAL_CURB};
 }
 return asphalt?.y??pavement?.y??0;
}
function wcLocalGrassGround(t,x,z){
 if(!wcLocalOnLand(t,x,z)||wcLocalReserved(x,z)||wcLocalRoadClearance(t,x,z)<=WC_LOCAL_SIDEWALK+.10)return null;
 const list=t.grid?.get(Math.floor(x/32)+','+Math.floor(z/32))||[];
 for(const f of list)if(x>=f.b[0]-.06&&x<=f.b[2]+.06&&z>=f.b[1]-.06&&z<=f.b[3]+.06&&wcPointRing(x,z,f.rings[0]))return null;
 return 0;
}
function wcLocalRoadSegments(roads){
 return roads.map(src=>{const [a,b]=src.points,dx=b[0]-a[0],dz=b[1]-a[1];return {a,dx,dz,l:dx*dx+dz*dz,w:src.w,src};}).filter(r=>r.l>.001);
}
function wcLocalBox(b,o,col){
 const c=Math.cos(o.a),s=Math.sin(o.a),p=(x,y,z)=>[o.x+c*x+s*z,y,o.z-s*x+c*z],w=o.w/2,d=o.d/2,h=o.h;
 const A=p(-w,0,-d),B=p(w,0,-d),C=p(w,0,d),D=p(-w,0,d),E=p(-w,h,-d),F=p(w,h,-d),G=p(w,h,d),H=p(-w,h,d);
 b.quad(D,C,G,H,col,33.5);b.quad(B,A,E,F,col,33.5);b.quad(A,D,H,E,col,33.5);b.quad(C,B,F,G,col,33.5);b.quad(E,H,G,F,col.map(v=>v*.8),33.85);
}
function wcLocalRoadMesh(b,r,t){
 if(r.airport)return;const [A,B]=r.points,dx=B[0]-A[0],dz=B[1]-A[1],L=Math.hypot(dx,dz);if(L<.01)return;
 const nx=-dz/L,nz=dx/L,[ay,by]=r.heights,p=(q,y,o)=>[q[0]+nx*o,y,q[1]+nz*o],at=k=>[A[0]+dx*k,A[1]+dz*k],height=k=>ay+(by-ay)*k;
 const strip=(lo,hi,add,col,mat,from=0,to=1)=>b.quad(p(at(from),height(from)+add,lo),p(at(from),height(from)+add,hi),p(at(to),height(to)+add,hi),p(at(to),height(to)+add,lo),col,mat);
 strip(-r.w/2,r.w/2,0,[.215,.23,.245],32);
 if(!r.bridge){
  // Paving slabs and real curbs run on both sides, but stop before intersecting asphalt.
  const count=Math.max(1,Math.ceil(L/2.2));for(const side of [-1,1])for(let i=0;i<count;i++){
   const from=i/count,to=(i+1)/count,mid=at((from+to)/2),k=side*r.w/2,o=k+side*WC_LOCAL_SIDEWALK;
   if(t&&[.48,1.48].some(v=>wcLocalRoadClearance(t,mid[0]+nx*(k+side*v),mid[1]+nz*(k+side*v))<.17))continue;
   const q=wcAssetHash(mid[0],mid[1],72),col=[.53+q*.055,.52+q*.05,.48+q*.045];
   strip(Math.min(k,o),Math.max(k,o),WC_LOCAL_CURB,col,9.6,from,to);
   b.quad(p(at(from),height(from),k),p(at(to),height(to),k),p(at(to),height(to)+WC_LOCAL_CURB,k),p(at(from),height(from)+WC_LOCAL_CURB,k),[.48,.47,.44],33.5);
   // Thin slab joints are a true material strip, not a crack or hole in the sidewalk.
   const u=Math.min(to,from+.022/L);if(i>0)strip(Math.min(k,o),Math.max(k,o),WC_LOCAL_CURB+.001,[.42,.42,.39],9.6,from,u);
  }
 }else for(const side of [-1,1]){const k=side*r.w/2;strip(Math.min(k,k+side*.13),Math.max(k,k+side*.13),.13,[.40,.41,.42],33.7);}
 if(r.w>=7.5){for(let j=0;j<L;j+=8){const from=j/L,to=Math.min(1,(j+3.1)/L);strip(-.055,.055,.012,[.88,.85,.77],0,from,to);}}
}
function wcLocalRoadJoints(b,t){
 const nodes=new Map();for(const r of t.roads){if(r.bridge||r.airport)continue;for(let i=0;i<2;i++){const p=r.points[i],k=p.map(v=>v.toFixed(2)).join(',');if(!nodes.has(k))nodes.set(k,[]);nodes.get(k).push({p,y:r.heights[i],w:r.w});}}
 for(const v of nodes.values()){if(v.length<2)continue;const {p,y}=v[0];b.disk(p[0],p[1],y-.004,Math.max(...v.map(q=>q.w))/2,[.215,.23,.245],32);}
}
function wcLocalMeshFromBytes(buf,ax=0,az=0,verticalScale=10){
 if(buf.byteLength%21!==0)throw Error('World geometry invalid');const d=new DataView(buf),n=buf.byteLength/21,out=new Float32Array(n*30);
 for(let i=0;i<n;i++){const j=i*21,o=i*30,A=[d.getInt16(j,true)/10+ax,d.getInt16(j+2,true)/verticalScale,d.getInt16(j+4,true)/10+az],B=[d.getInt16(j+6,true)/10+ax,d.getInt16(j+8,true)/verticalScale,d.getInt16(j+10,true)/10+az],C=[d.getInt16(j+12,true)/10+ax,d.getInt16(j+14,true)/verticalScale,d.getInt16(j+16,true)/10+az],N=norm(cross(sub(B,A),sub(C,A))),col=[d.getUint8(j+18)/255,d.getUint8(j+19)/255,d.getUint8(j+20)/255];let q=o;for(const p of [A,B,C]){for(const v of p)out[q++]=v;for(const v of N)out[q++]=v;for(const v of col)out[q++]=v;out[q++]=0;}}
 const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,out,gl.STATIC_DRAW);bound=null;return {b,n:n*3};
}
function wcLocalAsset(id){
 let v=wcLocalAssetCache.get(id);if(v){v.at=performance.now();return v.mesh;}
 v={id,mesh:null,at:performance.now()};wcLocalAssetCache.set(id,v);wcLocalAssetQueue.push(v);wcLocalAssetPump();return null;
}
function wcLocalAssetPump(){
 while(wcLocalAssetBusy<3&&wcLocalAssetQueue.length){const v=wcLocalAssetQueue.shift();wcLocalAssetBusy++;fetchTimeout('/api/wc-world/model/'+v.id).then(r=>r.arrayBuffer()).then(b=>{v.mesh=wcLocalMeshFromBytes(b);}).catch(()=>{wcLocalAssetCache.delete(v.id);}).finally(()=>{wcLocalAssetBusy--;wcLocalAssetPump();if(wcLocalAssetCache.size>130){const candidates=[...wcLocalAssetCache.values()].filter(q=>q.mesh).sort((a,b)=>a.at-b.at);for(const q of candidates.slice(0,Math.max(0,wcLocalAssetCache.size-100))){if(bound===q.mesh)bound=null;gl.deleteBuffer(q.mesh.b);wcLocalAssetCache.delete(q.id);}}});}
}
function wcLocalLoadAirport(t){
 // The landmarks use the same validated relative triangle pack as the airport.
 for(const [kind,m] of Object.entries(wcLocalMetadata?.landmarks||{})){
  if(!m.tiles.some(([x,z])=>x===t.tx&&z===t.ty))continue;
  fetch('/api/wc-world/landmark/'+kind+'/'+t.tx+'/'+t.ty).then(r=>r.ok?r.arrayBuffer():null).then(buf=>{
   if(!buf||tiles.get(key(t.tx,t.ty,14))!==t)return;
   t.meshes.push(wcLocalMeshFromBytes(buf,m.center[0],m.center[1],100));
  }).catch(e=>console.warn('Landmark tile',kind,e.message));
 }
 const b=t.bounds,a=wcLocalMetadata.airport;if(b[2]<a[0]-900||b[0]>a[0]+900||b[3]<a[1]-2050||b[1]>a[1]+2050)return;
 fetch('/api/wc-world/airport/'+t.tx+'/'+t.ty).then(r=>r.ok?r.arrayBuffer():null).then(buf=>{if(!buf||tiles.get(key(t.tx,t.ty,14))!==t)return;t.meshes.push(wcLocalMeshFromBytes(buf,a[0],a[1],100));}).catch(e=>console.warn('Airport tile',e.message));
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
   wcRegisterTree(props,x,y,z,q*5000,h);const tree={x,z,y,h,side};trees.push(tree);let key=X+','+Z;if(!seen.has(key))seen.set(key,[]);seen.get(key).push(tree);
   // Trunk only; leaves/crown must never create invisible walls or block the whole sidewalk.
   const rad=.20,ring=Array.from({length:12},(_,i)=>[x+Math.cos(i*Math.PI/6)*rad,z+Math.sin(i*Math.PI/6)*rad]);wcLocalGridInsert(t,{base:0,b:[x-rad,z-rad,x+rad,z+rad],rings:[ring],wcTree:true});
  }
 }
 return trees;
}
function wcLocalBuild(t){
 const ground=new Mesh(),sea=new Mesh(),roads=new Mesh(),props=new Mesh(),far=new Mesh(),b=t.bounds;
 sea.floor(b[0],b[1],b[2],b[3],-1,[.08,.32,.43],7);
 for(const p of (t.renderLand||t.land))poly(ground,[p],0,[.34,.46,.25],6);
 for(const r of t.roads)wcLocalRoadMesh(roads,r);
 t.wcRoadAt=wcRoadLocal(wcLocalRoadSegments(t.roads));
 const near=wcSpatialBuildings(t.buildings,f=>f.b),tangent=wcRoadLocal(wcRoadSegments(t.roads));
 t.wcAccessAudit={houses:0,entrances:0,blocked:0};
 for(const f of t.buildings){if(!f.owned)continue;t.wcAccessAudit.houses++;
  const col=[[.73,.70,.65],[.67,.67,.64],[.79,.74,.66],[.63,.69,.70],[.72,.66,.58]][Math.floor(wcAssetHash(f.x,f.z,6)*5)];
  wcLocalBox(far,f,col);const edges=wcRectEdges(f),clear=(x,z)=>wcLocalOnLand(t,x,z)&&!near(x,z,.35).some(o=>o!==f&&wcPointRing(x,z,o.rings[0]));
  const e=wcChooseEntry(edges.slice(0,1),tangent(f.x,f.z),clear,f.a)||wcChooseEntry(edges,tangent(f.x,f.z),clear,f.a);f.wcEntry=e;
  if(e)t.wcAccessAudit.entrances++;else t.wcAccessAudit.blocked++;
 }
 wcGeoEntryGrid(t);t.grid=new Map();for(const f of t.buildings)wcLocalGridInsert(t,f);
 const micro=wcLocalStreetDetails(t.roads.filter(r=>!r.airport),{surface:(x,z,on)=>wcLocalHeight(t,x,z),available:(x,z,on)=>x>b[0]+1&&x<b[2]-1&&z>b[1]+1&&z<b[3]-1&&wcLocalOnLand(t,x,z)&&!wcLocalReserved(x,z)&&!near(x,z,.1).some(f=>wcPointRing(x,z,f.rings[0]))&&(on?t.wcRoadAt(x,z).some(r=>wcRoadDistance(x,z,r)<r.w/2):t.wcRoadAt(x,z).some(r=>{const d=wcRoadDistance(x,z,r)-r.w/2;return d>.18&&d<1.8;}))});
 t.wcTrees=wcLocalStreetTrees(t,props,near);
 // Keep actual original tree meshes close; batch distant silhouettes rather than one draw call per tree.
 t.wcTreeOriginal=props.wcOriginal||[];props.wcOriginal=[];const treeFar=new Mesh();
 for(const q of t.wcTrees){const {x,z,y,h}=q;treeFar.box(x,y,z,.32,h*.67,.32,[.31,.24,.15],35.3);treeFar.ell(x,y+h*.70,z,h*.29,h*.31,h*.29,[.24,.39,.17],8,5);}
 if(treeFar.v.length){const m=treeFar.upload();m.wcLocalTreeFar=true;t.meshes.push(m);}
 for(const m of [ground,sea,roads,props])if(m.v.length||m.wcOriginal?.length)t.meshes.push(m.upload());t.meshes.push(...micro.chunks.map(q=>q.m));
 if(far.v.length){const m=far.upload();m.wcLocalFar=true;t.meshes.push(m);}
 // Grass always uses the same road, sidewalk, building and water mask as this tile.
 t.wcGround=(x,z)=>wcLocalGrassGround(t,x,z);
}
function wcLocalDrawTile(t,eye,shadow=false){
 for(const m of t.meshes){if(m.wcLocalTreeFar&&!shadow){cc45Range(-72,110);draw(m);cc45Range();}else if(m.wcLocalFar&&!shadow){cc45Range(-94,132);draw(m);cc45Range();}else draw(m);}
 if(shadow)return;
 if(t.wcTreeOriginal?.length){cc45Range(72,110);wcDrawOriginal(t.wcTreeOriginal.filter(q=>Math.hypot(q.x-eye[0],q.z-eye[2])<115),0,0,0);cc45Range();}
 cc45Range(94,132);
 for(const f of t.buildings){if(!f.owned||Math.hypot(f.x-eye[0],f.z-eye[2])>145)continue;const m=wcLocalAsset(f.id),a=wcLocalMetadata.assets[f.id],s=m?[f.w/a[2],f.h/a[3],f.d/a[4]]:[f.w,f.h,f.d];draw(m||wcOriginalFallbackMesh('house'),f.x,0,f.z,f.a,white,s);
  if(f.wcEntry){const e=f.wcEntry;if(!wcDoorModel)wcDoorModel=wcEntranceDecoration().upload();draw(wcDoorModel,e.x,0,e.z,e.a,white,unit);}
 }
 cc45Range();
}

