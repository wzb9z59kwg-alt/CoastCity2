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
function wcLocalNewCityActive(){return typeof location!=='undefined'&&new URLSearchParams(location.search).get('world')==='newcity';}
function wcLocalBox(b,o,col){
 const c=Math.cos(o.a),s=Math.sin(o.a),p=(x,y,z)=>[o.x+c*x+s*z,y,o.z-s*x+c*z],w=o.w/2,d=o.d/2,h=o.h;
 const A=p(-w,0,-d),B=p(w,0,-d),C=p(w,0,d),D=p(-w,0,d),E=p(-w,h,-d),F=p(w,h,-d),G=p(w,h,d),H=p(-w,h,d);
 const [,baseMat,roof]=wcLocalPalette(o.id),mat=wcLocalNewCityActive()?2+(o.id%3)*.1:baseMat;b.quad(D,C,G,H,col,mat);b.quad(B,A,E,F,col,mat);b.quad(A,D,H,E,col,mat);b.quad(C,B,F,G,col,mat);b.quad(E,H,G,F,roof,33.5);
}
function wcLocalRoadMesh(b,r,t){
 if(r.airport)return;const [A,B]=r.points,dx=B[0]-A[0],dz=B[1]-A[1],L=Math.hypot(dx,dz);if(L<.01)return;
 const nx=-dz/L,nz=dx/L,[ay,by]=r.heights,layer=.0005+wcAssetHash(A[0],A[1],141)*.0025,p=(q,y,o)=>[q[0]+nx*o,y+layer,q[1]+nz*o],at=k=>[A[0]+dx*k,A[1]+dz*k],height=k=>ay+(by-ay)*k;
 const strip=(lo,hi,add,col,mat,from=0,to=1)=>b.quad(p(at(from),height(from)+add,lo),p(at(from),height(from)+add,hi),p(at(to),height(to)+add,hi),p(at(to),height(to)+add,lo),col,mat);
 // Trim each approach at the matching source-network node. The join polygon
 // below owns the intersection surface; crossing strips never stack coplanarly.
 const getTrim=(p,ux,uz)=>{const a=t?.wcJunctionNodes?.get(p.map(v=>v.toFixed(2)).join(','));if(!a||a.length<2)return 0;const q=a.find(o=>o.ux*ux+o.uz*uz>.995&&Math.abs(o.w-r.w)<.01);return q?.trim||0;},first=getTrim(A,dx/L,dz/L),last=getTrim(B,-dx/L,-dz/L);
 if(first+last<L-.001)strip(-r.w/2,r.w/2,0,[.215,.23,.245],32,first/L,1-last/L);
 if(!r.bridge){
  // Paving slabs and real curbs run on both sides, but stop before intersecting asphalt.
  const count=Math.max(1,Math.ceil(L/2.2));for(const side of [-1,1])for(let i=0;i<count;i++){
   const from=i/count,to=(i+1)/count,mid=at((from+to)/2),k=side*r.w/2,o=k+side*WC_LOCAL_SIDEWALK;
   if(t&&[.48,1.48].some(v=>wcLocalRoadClearance(t,mid[0]+nx*(k+side*v),mid[1]+nz*(k+side*v))<.17))continue;
   const q=wcAssetHash(mid[0],mid[1],72),col=[.53+q*.055,.52+q*.05,.48+q*.045];
   strip(Math.min(k,o),Math.max(k,o),WC_LOCAL_CURB,col,9.6,from,to);
   b.quad(p(at(from),height(from),k),p(at(to),height(to),k),p(at(to),height(to)+WC_LOCAL_CURB,k),p(at(from),height(from)+WC_LOCAL_CURB,k),[.48,.47,.44],33.5);
   b.quad(p(at(to),0,o),p(at(from),0,o),p(at(from),height(from)+WC_LOCAL_CURB,o),p(at(to),height(to)+WC_LOCAL_CURB,o),[.44,.43,.40],33.5);
   // Thin slab joints are a true material strip, not a crack or hole in the sidewalk.
   const u=Math.min(to,from+.022/L);if(i>0)strip(Math.min(k,o),Math.max(k,o),WC_LOCAL_CURB+.001,[.42,.42,.39],9.6,from,u);
  }
 }else for(const side of [-1,1]){const k=side*r.w/2;strip(Math.min(k,k+side*.13),Math.max(k,k+side*.13),.13,[.40,.41,.42],33.7);}
 if(r.w>=7.5){for(let j=0;j<L;j+=8){const from=j/L,to=Math.min(1,(j+3.1)/L),mid=at((from+to)/2);if(t?.wcJunctionAt?.(mid[0],mid[1],r.w*.68+1.6))continue;strip(-.055,.055,.014,[.88,.85,.77],0,from,to);}}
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
  const center=[p[0],y+.0015,p[1]],col=[.215,.23,.245];for(let i=0;i<hull.length;i++)b.tri(center,hull[(i+1)%hull.length],hull[i],col,32);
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
function wcLocalStreetLamps(t,props,near){
 const lamps=[],grid=new Map(),b=t.bounds,cell=12,add=(x,z)=>{const k=Math.floor(x/cell)+','+Math.floor(z/cell);if(!grid.has(k))grid.set(k,[]);grid.get(k).push({x,z});};
 const crowded=(x,z)=>{let X=Math.floor(x/cell),Z=Math.floor(z/cell);for(let i=X-1;i<=X+1;i++)for(let j=Z-1;j<=Z+1;j++)if((grid.get(i+','+j)||[]).some(p=>Math.hypot(x-p.x,z-p.z)<2.1))return true;return false;};
 for(const q of t.wcTrees)add(q.x,q.z);
 const roadSeen=new Set();
 for(const r of t.roadMask){if(r.bridge||r.airport||r.w<5||r.w>28)continue;const [A,B]=r.points,dx=B[0]-A[0],dz=B[1]-A[1],L=Math.hypot(dx,dz);if(L<7)continue;const ux=dx/L,uz=dz/L,count=Math.max(1,Math.round(L/29));
  for(let i=0;i<count;i++)for(const side of [-1,1]){
   const k=(i+.28+(side===1?.37:0))/count,X=A[0]+dx*k,Z=A[1]+dz*k;
   const x=X-uz*side*(r.w/2+.92),z=Z+ux*side*(r.w/2+.92),key=Math.round(x/8)+','+Math.round(z/8);
   if(x<b[0]+.4||x>=b[2]-.4||z<b[1]+.4||z>=b[3]-.4||roadSeen.has(key)||crowded(x,z)||!wcLocalOnLand(t,x,z)||wcLocalReserved(x,z,2)||wcLocalRoadClearance(t,x,z)<.60||near(x,z,1.4).some(f=>wcPointRing(x,z,f.rings[0])||f.wcEntry&&Math.hypot(x-f.wcEntry.x,z-f.wcEntry.z)<1.2))continue;
   const y=wcLocalHeight(t,x,z),armX=uz*side,armZ=-ux*side,headX=x+armX*1.14,headZ=z+armZ*1.14,ground=r.heights[0]*(1-k)+r.heights[1]*k,steel=[.20,.23,.24];
   props.box(x,y,z,.30,.22,.30,[.35,.35,.32],33.5);props.box(x,y+.22,z,.14,5.55,.14,steel,33.7);
   const beam=(u,v,h)=>[x+armX*u- armZ*v,y+5.57+h,z+armZ*u+armX*v],A0=beam(0,-.055,0),B0=beam(1.22,-.055,0),C0=beam(1.22,.055,0),D0=beam(0,.055,0),A1=beam(0,-.055,.10),B1=beam(1.22,-.055,.10),C1=beam(1.22,.055,.10),D1=beam(0,.055,.10);
   props.quad(A0,B0,B1,A1,steel,33.7);props.quad(C0,D0,D1,C1,steel,33.7);props.quad(A1,B1,C1,D1,steel,33.7);props.quad(D0,C0,B0,A0,steel,33.7);
   props.box(headX,y+5.52,headZ,.39,.19,.39,steel,33.7);
   props.box(headX,y+5.50,headZ,.30,.035,.30,[.94,.83,.57],5);
   const rad=.15,ring=Array.from({length:8},(_,i)=>[x+Math.cos(i*Math.PI/4)*rad,z+Math.sin(i*Math.PI/4)*rad]);wcLocalGridInsert(t,{base:y,b:[x-rad,z-rad,x+rad,z+rad],rings:[ring],wcLamp:true});
   const lamp={x,z,y,headX,headZ,ground,side};lamps.push(lamp);roadSeen.add(key);add(x,z);
  }
 }return lamps;
}
function wcLocalNightPools(p,day){
 if(day>.75)return;
 if(!nightPoolMesh){const b=new Mesh();b.floor(-1,-1,1,1,.021,white,30.2);nightPoolMesh=b.upload();}
 const near=[];for(const t of tiles.values())for(const o of t.wcLamps||[])if(Math.hypot(o.x-p.x,o.z-p.z)<48)near.push(o);
 near.sort((a,b)=>Math.hypot(a.x-p.x,a.z-p.z)-Math.hypot(b.x-p.x,b.z-p.z));gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE);gl.depthMask(false);
 for(const o of near.slice(0,22)){draw(nightPoolMesh,o.headX,o.ground,o.headZ,0,white,[4.9,1,4.9]);draw(nightPoolMesh,o.x,o.y-.009,o.z,0,white,[2.7,1,2.7]);}
 gl.depthMask(true);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.disable(gl.BLEND);
}
function wcLocalBuild(t){
 const ground=new Mesh(),sea=new Mesh(),roads=new Mesh(),props=new Mesh(),far=new Mesh(),b=t.bounds;
 sea.floor(b[0],b[1],b[2],b[3],-1,[.08,.32,.43],7);
 for(const p of (t.renderLand||t.land))poly(ground,[p],0,[.34,.46,.25],6);
 t.wcRoadAt=wcRoadLocal(wcLocalRoadSegments(t.roads));t.wcRoadMaskAt=wcLocalRoadMaskIndex(wcLocalRoadSegments(t.roadMask));t.wcJunctionNodes=wcLocalJunctionIndex(t);
 for(const r of t.roads)wcLocalRoadMesh(roads,r,t);wcLocalRoadJoints(roads,t);
 const near=wcSpatialBuildings(t.buildings,f=>f.b),tangent=wcRoadLocal(wcRoadSegments(t.roads));
 t.wcAccessAudit={houses:0,entrances:0,blocked:0};
 for(const f of t.buildings){if(!f.owned)continue;t.wcAccessAudit.houses++;
  const col=wcLocalPalette(f.id)[0];
  wcLocalBox(far,f,col);const edges=wcRectEdges(f),clear=(x,z)=>wcLocalOnLand(t,x,z)&&wcLocalRoadClearance(t,x,z)>=.15&&!near(x,z,.35).some(o=>o!==f&&wcPointRing(x,z,o.rings[0]));
  const e=wcChooseEntry(edges,tangent(f.x,f.z),clear,f.a);f.wcEntry=e;
  if(e)t.wcAccessAudit.entrances++;else t.wcAccessAudit.blocked++;
 }
 wcGeoEntryGrid(t);t.grid=new Map();for(const f of t.buildings)wcLocalGridInsert(t,f);
 const micro=wcLocalStreetDetails(t.roads.filter(r=>!r.airport),{surface:(x,z,on)=>wcLocalHeight(t,x,z),available:(x,z,on)=>x>b[0]+1&&x<b[2]-1&&z>b[1]+1&&z<b[3]-1&&wcLocalOnLand(t,x,z)&&!wcLocalReserved(x,z)&&!near(x,z,.1).some(f=>wcPointRing(x,z,f.rings[0]))&&(on?t.wcRoadAt(x,z).some(r=>wcRoadDistance(x,z,r)<r.w/2):t.wcRoadAt(x,z).some(r=>{const d=wcRoadDistance(x,z,r)-r.w/2;return d>.18&&d<1.8;}))});
 t.wcTrees=wcLocalStreetTrees(t,props,near);t.wcTrees.push(...wcLocalLandscapeTrees(t,props,near));t.wcLamps=wcLocalStreetLamps(t,props,near);
 // Keep actual original tree meshes close; batch distant silhouettes rather than one draw call per tree.
 t.wcTreeOriginal=props.wcOriginal||[];props.wcOriginal=[];const treeFar=new Mesh();
 for(const q of t.wcTrees){const {x,z,y,h}=q;treeFar.box(x,y,z,.32,h*.67,.32,[.31,.24,.15],35.3);treeFar.ell(x,y+h*.70,z,h*.29,h*.31,h*.29,[.24,.39,.17],8,5);}
 if(treeFar.v.length){const m=treeFar.upload();m.wcLocalTreeFar=true;t.meshes.push(m);}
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
function wcLocalNewCityShell(id){
 const family=id%3;if(wcLocalNewCityShells.has(family))return wcLocalNewCityShells.get(family);
 const b=new Mesh();b.box(0,0,0,1,1,1,[1,1,1],2+family*.1);
 b.box(0,.985,0,1.015,.025,1.015,[.34,.33,.31],33.5);
 const m=b.upload();wcLocalNewCityShells.set(family,m);return m;
}
function wcLocalDrawTile(t,eye,shadow=false){
 const newCity=wcLocalNewCityActive();
 for(const m of t.meshes){if(m.wcLocalTreeFar){cc45Range(-72,110);draw(m);cc45Range();}else if(m.wcLocalFar){cc45Range(-94,132);draw(m);cc45Range();}else draw(m);}
 if(shadow){if(t.wcTreeOriginal?.length){cc45Range(72,110);wcDrawOriginal(t.wcTreeOriginal.filter(q=>Math.hypot(q.x-eye[0],q.z-eye[2])<115),0,0,0);cc45Range();}cc45Range(94,132);for(const f of t.buildings){if(!f.owned||Math.hypot(f.x-eye[0],f.z-eye[2])>145)continue;if(newCity){draw(wcLocalNewCityShell(f.id),f.x,0,f.z,f.a,wcLocalPalette(f.id)[0],[f.w-.22,f.h,f.d-.22]);continue;}const a=wcLocalMetadata.assets[f.id],near=Math.hypot(f.x-eye[0],f.z-eye[2])<(quality===1?42:80),m=near?wcLocalAssetCache.get('detail/'+f.id)?.mesh:wcLocalAssetCache.get('model/'+f.id)?.mesh;if(m)draw(m,f.x,0,f.z,f.a,white,[f.w/a[2],f.h/a[3],f.d/a[4]]);else draw(wcLocalClosedShell(f.id),f.x,0,f.z,f.a,white,[f.w,f.h,f.d]);}cc45Range();return;}
 wcOriginalLoad();
 if(t.wcTreeOriginal?.length){cc45Range(72,110);wcDrawOriginal(t.wcTreeOriginal.filter(q=>Math.hypot(q.x-eye[0],q.z-eye[2])<115),0,0,0);cc45Range();}
 cc45Range(94,132);
 for(const f of (newCity?t.buildings.slice().sort((a,b)=>Math.hypot(a.x-eye[0],a.z-eye[2])-Math.hypot(b.x-eye[0],b.z-eye[2])):t.buildings)){if(!f.owned||Math.hypot(f.x-eye[0],f.z-eye[2])>145)continue;const a=wcLocalMetadata.assets[f.id],dist=Math.hypot(f.x-eye[0],f.z-eye[2]),near=dist<(quality===1?42:80);
  if(newCity){draw(wcLocalNewCityShell(f.id),f.x,0,f.z,f.a,wcLocalPalette(f.id)[0],[f.w-.22,f.h,f.d-.22]);wcDrawFacade({w:f.w,d:f.d,h:f.h,source:f.id%3===2?'factory':'urban',a:f.a},f.x,0,f.z,dist);if(f.wcEntry&&dist<40){if(!wcLocalNewCityDoor){const b=new Mesh();b.v.push(...wcFacadeDoor(1.38).v);wcLocalNewCityDoor=b.upload();}const e=f.wcEntry;draw(wcLocalNewCityDoor,e.x,0,e.z,e.a,white,unit);}continue;}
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

