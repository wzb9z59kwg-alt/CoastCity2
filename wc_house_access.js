// Measured exterior wall planes [plane, tangentMin, tangentMax, bottom, top]: +Z,+X,-Z,-X.
const wcMeasuredWalls={"House_001":[[3.92,-3.817,3.817,0.0,3.5],[3.94,-3.813,3.813,0.0,3.5],[-3.92,-3.817,3.817,0.0,3.5],[-3.94,-3.813,3.813,0.0,3.5]],"House_007":[[4.06,-3.215,3.215,0.0,3.5],[3.34,-3.938,3.938,0.0,3.5],[-4.06,-3.215,3.215,0.0,3.5],[-3.34,-3.938,3.938,0.0,3.5]],"House_012":[[4.06,-4.661,4.661,0.0,8.7],[4.78,-3.946,3.946,0.0,8.7],[-4.06,-4.661,4.661,0.0,8.7],[-4.78,-3.946,3.946,0.0,8.7]],"Haus_013":[[4.58,-4.317,4.317,0.19,6.1],[4.32,-4.584,4.584,0.19,6.1],[-4.58,-4.317,4.317,0.19,6.1],[-4.32,-4.584,4.584,0.19,6.1]],"Haus_019":[[4.8,-4.517,4.517,0.19,6.1],[4.52,-4.799,4.799,0.19,6.1],[-4.8,-4.517,4.517,0.19,6.1],[-4.52,-4.799,4.799,0.19,6.1]],"Haus_024":[[4.16,-4.104,4.104,0.19,11.9],[4.1,-5.309,4.159,0.19,11.9],[-5.3,-4.104,4.104,0.19,11.9],[-4.1,-5.309,4.159,0.19,11.9]],"Haus_025":[[3.38,-5.784,5.784,0.0,11.6],[5.9,-4.297,3.252,0.0,11.6],[-4.42,-5.784,5.784,0.0,11.6],[-5.9,-4.297,3.252,0.0,11.6]],"Haus_040":[[4.66,-5.824,5.824,0.0,11.6],[5.94,-5.577,4.532,0.0,11.6],[-5.7,-5.824,5.824,0.0,11.6],[-5.94,-5.577,4.532,0.0,11.6]],"Haus_054":[[3.42,-4.737,4.737,0.0,5.8],[4.86,-4.339,3.294,0.0,5.8],[-4.46,-4.737,4.737,0.0,5.8],[-4.86,-4.339,3.294,0.0,5.8]],"Haus_055":[[4.14,-5.219,5.219,0.4,6.1],[5.32,-4.031,4.031,0.3,6.1],[-4.14,-5.219,5.219,0.4,6.1],[-5.32,-4.031,4.031,0.3,6.1]],"Haus_065":[[3.86,-3.973,3.973,0.4,9.0],[4.08,-3.759,3.759,0.3,9.0],[-3.86,-3.973,3.973,0.4,9.0],[-4.08,-3.759,3.759,0.3,9.0]],"Haus_074":[[3.26,-3.795,3.795,0.4,6.1],[3.9,-3.556,3.556,0.3,6.938],[-3.26,-3.795,3.795,0.4,6.1],[-3.9,-3.147,3.147,0.3,6.1]],"Haus_075":[[3.42,-4.627,4.627,0.0,5.6],[4.74,-4.438,3.308,0.0,5.6],[-4.54,-4.627,4.627,0.0,5.6],[-4.74,-4.438,3.308,0.0,5.6]],"Haus_085":[[4.6,-5.58,5.58,0.0,8.4],[5.68,-4.497,4.497,0.0,8.4],[-4.6,-5.58,5.58,0.0,8.4],[-5.68,-4.497,4.497,0.0,8.4]],"Haus_094":[[4.1,-3.821,3.821,0.0,5.6],[3.94,-3.996,3.996,0.0,5.6],[-4.1,-3.821,3.821,0.0,5.6],[-3.94,-3.996,3.996,0.0,5.6]],"Haus_135":[[4.32,-5.412,5.412,0.3,5.6],[5.52,-5.008,4.203,0.3,5.6],[-5.12,-5.412,5.412,0.3,5.6],[-5.52,-5.008,4.203,0.3,5.6]],"Haus_155":[[3.64,-5.744,5.744,0.255,11.2],[5.86,-4.332,3.527,0.3,11.2],[-4.44,-5.744,5.744,0.3,11.2],[-5.86,-4.332,3.527,0.3,11.2]],"Haus_174":[[4.32,-5.148,5.148,0.255,11.2],[5.26,-4.219,4.219,0.3,11.2],[-4.32,-5.148,5.148,0.3,11.2],[-5.26,-4.219,4.219,0.3,11.2]],"Haus_175":[[3.26,-4.332,4.332,0.0,10.1],[4.44,-4.1,3.16,0.0,12.0],[-4.2,-4.332,4.332,0.0,10.1],[-4.44,-4.1,3.16,0.0,12.0]],"Haus_195":[[5.72,-3.943,3.943,0.0,8.225],[4.06,-5.618,5.618,0.0,9.0],[-5.72,-3.943,3.943,0.0,8.225],[-4.06,-5.618,5.618,0.0,9.0]],"Haus_214":[[4.92,-4.513,4.513,0.0,12.0],[4.62,-5.746,4.806,0.0,12.0],[-5.86,-4.513,4.513,0.0,12.0],[-4.62,-5.746,4.806,0.0,12.0]],"Haus_215":[[5.44,-3.61,3.61,0.0,5.6],[3.72,-5.338,5.338,0.0,5.6],[-5.44,-3.61,3.61,0.0,5.6],[-3.72,-5.338,5.338,0.0,5.6]],"Haus_235":[[4.16,-5.313,5.313,0.0,7.9],[5.42,-5.309,4.059,0.0,8.4],[-5.42,-5.313,5.313,0.0,7.9],[-5.42,-5.309,4.059,0.0,8.4]],"Haus_254":[[3.7,-5.487,5.487,0.0,5.6],[5.6,-3.593,3.593,0.0,5.6],[-3.7,-5.487,5.487,0.0,5.6],[-5.6,-3.593,3.593,0.0,5.6]],"Haus_255":[[3.7,-3.166,3.166,0.3,11.8],[3.16,-4.856,3.706,0.3,11.8],[-4.86,-3.166,3.166,0.3,11.8],[-3.16,-4.856,3.706,0.3,11.8]],"Haus_278":[[3.12,-3.037,3.037,0.3,11.8],[3.04,-3.125,3.125,0.3,11.8],[-3.12,-3.037,3.037,0.3,11.8],[-3.04,-3.125,3.125,0.3,11.8]],"Haus_300":[[4.42,-5.265,5.265,0.3,11.8],[5.26,-5.521,4.421,0.3,11.8],[-5.52,-5.265,5.265,0.3,11.8],[-5.26,-5.521,4.421,0.3,11.8]]};
// Fix source GLBs lacking NORMAL attributes. Use triangle winding, not ad-hoc lighting.
function wcRepairNormals(v){
 let repaired=0;
 // Original house packs have zero normals. Avoid a square root on a known
 // zero vector, and don't compute a face normal at all when all three authored
 // normals are valid. Keep the original .01 / 1e-8 tests for other triangles.
 const invalid=j=>{const x=v[j+3],y=v[j+4],z=v[j+5];return (x===0&&y===0&&z===0)||Math.hypot(x,y,z)<.01;};
 for(let i=0;i<v.length;i+=30){
  let mask=(invalid(i)?1:0)|(invalid(i+10)?2:0)|(invalid(i+20)?4:0);if(!mask)continue;
  const ax=v[i+10]-v[i],ay=v[i+11]-v[i+1],az=v[i+12]-v[i+2],bx=v[i+20]-v[i],by=v[i+21]-v[i+1],bz=v[i+22]-v[i+2],nx=ay*bz-az*by,ny=az*bx-ax*bz,nz=ax*by-ay*bx,L=Math.hypot(nx,ny,nz);
  const x=L>1e-8?nx/L:0,y=L>1e-8?ny/L:1,z=L>1e-8?nz/L:0;
  for(let j=i;mask;mask>>=1,j+=10)if(mask&1){v[j+3]=x;v[j+4]=y;v[j+5]=z;repaired++;}
 }
 return repaired;
}
// Blank side walls are genuine gaps in these models: add framed glazing on the measured exterior plane.
// Three variants already have windows on all four sides and are preserved exactly.
const wcAlreadyGlazed=new Set(['Haus_013','Haus_019','Haus_024']);
function wcHouseSideMesh(meta){
 const walls=wcMeasuredWalls[meta.name],b=new Mesh();if(!walls||wcAlreadyGlazed.has(meta.name))return b;
 const variant=Math.floor(wcAssetHash(meta.span[0],meta.span[1],3)*4),trim=[[.66,.65,.60],[.77,.73,.66],[.47,.49,.48],[.66,.62,.56]][variant],glass=[.28,.39,.45],dark=[.13,.18,.20];
 for(const index of [1,3]){
  const [plane,lo,hi,bottom,top]=walls[index],sign=index===1?1:-1,length=hi-lo,height=top-bottom,rows=Math.max(1,Math.min(7,Math.round(height/2.95))),cols=Math.max(1,Math.min(5,Math.round(length/2.7))),step=length/(cols+1),floor=height/rows;
  for(let r=0;r<rows;r++)for(let c=0;c<cols;c++){
   const z=lo+(c+1)*step,y=bottom+floor*r+Math.min(.76,floor*.25),w=Math.min(1.38,step*.68),h=Math.min(1.46,floor*.56),x=plane+sign*.055;
   // Flat reveal, slightly inset look, separate frame, vertical mullion and stone sill.
   b.box(x,y-.07,z,.045,h+.14,w+.16,trim,33.5);
   b.box(x+sign*.035,y,z,.025,h,w,dark,33.7);
   b.box(x+sign*.055,y+.045,z,.021,h-.09,w-.10,glass,4.12);
   b.box(x+sign*.070,y+.045,z,.018,h-.09,.045,trim,33.7);
   if(variant%2===0)b.box(x+sign*.070,y+h*.54,z,.018,.045,w-.10,trim,33.7);
   b.box(x+sign*.075,y-.075,z,.18,.075,w+.23,trim,33.5);
  }
 }
 return b;
}
function wcHouseServiceMesh(meta){
 const b=new Mesh(),planes=wcMeasuredWalls[meta.name];if(!planes)return b;
 const q=wcAssetHash(meta.span[0],meta.span[1],19),pipe=q>.5?[.46,.47,.45]:[.30,.32,.32],clampCol=[.53,.54,.52];
 for(const index of [0,2]){const [plane,lo,hi,bottom,top]=planes[index],sign=index===0?1:-1,z=plane+sign*.075,x=hi-.24;
  if(top-bottom<2.8)continue;
  // Slim metal rainwater downpipe at wall end, brackets at storey height, outlet elbow.
  b.box(x,bottom+.14,z,.082,top-bottom-.29,.085,pipe,33.7);
  for(let y=bottom+.55;y<top-.25;y+=2.6){b.box(x,y,z,.114,.05,.11,clampCol,33.7);b.box(x,y-.025,z-sign*.065,.15,.10,.065,pipe,33.7);}
  b.box(x,bottom+.08,z+sign*.065,.095,.15,.15,pipe,33.7);
  b.box((lo+hi)/2,top-.10,z,hi-lo,.084,.13,pipe,33.7);
  if(top-bottom>6){b.box(lo+.34,bottom+.38,z,.28,.48,.125,[.62,.62,.56],33.5);b.box(lo+.34,bottom+.52,z+sign*.074,.20,.18,.018,[.29,.31,.31],33.7);}
 }
 return b;
}
function wcHouseVertices(meta,original){
 if(meta.kind!=='house')return original;
 wcRepairNormals(original);const sides=wcHouseSideMesh(meta).v,details=wcHouseServiceMesh(meta).v;sides.push(...details);
 if(!sides.length)return original;const merged=new Float32Array(original.length+sides.length);merged.set(original);merged.set(sides,original.length);return merged;
}
function wcEntranceDecoration(width=1.38){
 const b=new Mesh(),w=Math.max(.85,Math.min(1.85,width)),frame=[.32,.30,.27],door=[.21,.26,.27],metal=[.68,.67,.61];
 b.box(0,0,.03,w+.21,2.38,.16,frame,33.5);b.box(0,.08,.13,w,2.18,.06,door,33.7);
 b.box(0,1.24,.17,w*.70,.78,.024,[.32,.45,.51],4.12);
 b.box(0,.03,.20,w+.34,.10,.41,[.58,.57,.53],33.5);
 b.box(w*.36,1.03,.185,.07,.07,.15,metal,33.7);b.box(w*.36-.07,1.04,.26,.16,.045,.045,metal,33.7);
 b.box(0,2.33,.16,w+.32,.105,.36,[.67,.65,.60],33.5);
 b.box(-w*.5-.16,2.05,.17,.13,.19,.16,[.86,.79,.60],5);
 // Recessed call button, speaker slots, mailbox, weathered entrance mat.
 b.box(w*.5+.15,1.15,.09,.15,.32,.075,[.46,.49,.48],33.7);
 for(let j=0;j<4;j++)b.box(w*.5+.15,1.36+j*.018,.132,.095,.009,.012,[.12,.14,.14],0);
 b.box(w*.5+.15,1.20,.135,.055,.05,.022,[.15,.17,.17],33.7);
 b.box(-w*.5-.17,1.12,.10,.20,.27,.15,[.42,.44,.42],33.7);
 b.box(-w*.5-.17,1.27,.181,.14,.028,.012,[.10,.11,.11],0);
 b.box(0,.012,.39,w*.72,.012,.28,[.26,.24,.21],0);
 return b;
}
let wcDoorModel=null;
function wcDrawOriginalEntrance(a,meta,x,y,z,w,d){
 if(!a.wcEntry)return;
 const side=meta&&wcMeasuredWalls[meta.name]?.[0],plane=side?side[0]*d*.98/meta.span[2]:d*.5;
 let off=a.wcEntry.offset||0;if(side)off=Math.max(side[1]*w*.98/meta.span[0]+.72,Math.min(side[2]*w*.98/meta.span[0]-.72,off));
 const px=x+Math.sin(a.a)*(plane+.035)+Math.cos(a.a)*off,pz=z+Math.cos(a.a)*(plane+.035)-Math.sin(a.a)*off;
 if(!wcDoorModel)wcDoorModel=wcEntranceDecoration().upload();
 draw(wcDoorModel,px,y,pz,a.a,white,unit);
}
function wcEmitEntrance(b,e,y=0,width=1.38){
 const model=wcEntranceDecoration(width),c=Math.cos(e.a),s=Math.sin(e.a);
 for(let i=0;i<model.v.length;i+=10){const v=model.v,q=v[i],r=v[i+2],nx=v[i+3],nz=v[i+5];b.v.push(e.x+c*q+s*r,y+v[i+1],e.z-s*q+c*r,c*nx+s*nz,v[i+4],-s*nx+c*nz,v[i+6],v[i+7],v[i+8],v[i+9]);}
}
function wcPointRing(x,z,ring){let hit=false;for(let i=0,j=ring.length-1;i<ring.length;j=i++){const a=ring[i],q=ring[j];if((a[1]>z)!==(q[1]>z)&&x<(q[0]-a[0])*(z-a[1])/(q[1]-a[1])+a[0])hit=!hit;}return hit;}
// Tile-build spatial indices contain immutable cell memberships. Reuse the
// exact first-encounter candidate sequence for recurring cell rectangles, but
// return a fresh array so callers may filter/sort/edit their query result.
// Bounds on entries and total retained references prevent unbounded memory.
function wcGridCandidateMemo(grid,cell,road=false){
 const cache=new Map(),limit=road?64:128,refLimit=road?8192:4096;let refs=0,last=null,X0,Z0,X1,Z1;
 return (x,z,r=0)=>{
  let a,b,c,d;
  if(road){const X=Math.floor(x/cell),Z=Math.floor(z/cell);a=X-1;b=Z-1;c=X+1;d=Z+1;}
  else{a=Math.floor((x-r)/cell);b=Math.floor((z-r)/cell);c=Math.floor((x+r)/cell);d=Math.floor((z+r)/cell);}
  if(last&&a===X0&&b===Z0&&c===X1&&d===Z1)return last.slice();
  if(!Number.isFinite(a)||!Number.isFinite(b)||!Number.isFinite(c)||!Number.isFinite(d)||a>c||b>d)return [];
  const key=a+','+b+','+c+','+d;let rows=cache.get(key);
  if(rows){cache.delete(key);cache.set(key,rows);}
  else{
   const unique=new Set();for(let X=a;X<=c;X++)for(let Z=b;Z<=d;Z++)for(const o of grid.get(X+','+Z)||[])unique.add(o);
   rows=Array.from(unique);if(rows.length>refLimit){last=null;return rows;}
   while(cache.size>=limit||refs+rows.length>refLimit){const [old,values]=cache.entries().next().value;cache.delete(old);refs-=values.length;}
   cache.set(key,rows);refs+=rows.length;
  }
  X0=a;Z0=b;X1=c;Z1=d;last=rows;return rows.slice();
 };
}
function wcSpatialBuildings(rows,bounds){
 const cell=32,grid=new Map();
 for(const o of rows){const b=bounds(o);if(!b||!b.every(Number.isFinite))continue;for(let x=Math.floor(b[0]/cell);x<=Math.floor(b[2]/cell);x++)for(let z=Math.floor(b[1]/cell);z<=Math.floor(b[3]/cell);z++){const k=x+','+z;if(!grid.has(k))grid.set(k,[]);grid.get(k).push(o);}}
 return wcGridCandidateMemo(grid,cell);
}
function wcRoadLocal(segments){
 const cells=new Map(),cell=96;
 for(const r of segments){const x=r.a[0],z=r.a[1],X=x+r.dx,Z=z+r.dz;for(let i=Math.floor((Math.min(x,X)-r.w)/cell);i<=Math.floor((Math.max(x,X)+r.w)/cell);i++)for(let j=Math.floor((Math.min(z,Z)-r.w)/cell);j<=Math.floor((Math.max(z,Z)+r.w)/cell);j++){const k=i+','+j;if(!cells.has(k))cells.set(k,[]);cells.get(k).push(r);}}
 return wcGridCandidateMemo(cells,cell,true);
}
function wcChooseEntry(edges,segments,clear,preferred=null){
 let best=null,scoreBest=Infinity;
 for(const e of edges){if(e.w<1.6)continue;const nx=Math.sin(e.a),nz=Math.cos(e.a),ux=Math.cos(e.a),uz=-Math.sin(e.a);
  for(const frac of [0,-.24,.24,-.36,.36]){
   const off=frac*e.w,x=e.x+ux*off,z=e.z+uz*off,half=Math.min(.53,e.w*.16);
   let dist=0;
   // Require enough clear space for walking, not just a point outside the wall.
   for(const d of [1.35,.90,.65]){if([-.24,0,.24].every(t=>clear(x+nx*d+ux*t,z+nz*d+uz*t))&&[-half,half].every(t=>clear(x+nx*.40+ux*t,z+nz*.40+uz*t))){dist=d;break;}}
   if(!dist)continue;
   const road=wcFacadeRoadScore(x,z,nx,nz,segments),score=(Number.isFinite(road)?road:550)+Math.abs(off)*.27+(1.35-dist)*4+(preferred===null?0:3*(1-Math.cos(e.a-preferred)));
   if(score<scoreBest){scoreBest=score;best={x,z,a:e.a,offset:off,edge:e.edge,score,width:Math.min(1.38,e.w*.70),p:{x:x+nx*dist,z:z+nz*dist,a:e.a}};}
  }
 }
 return best;
}
function wcRectEdges(o){const base=o.a||0;return [0,Math.PI/2,Math.PI,-Math.PI/2].map((ang,edge)=>{const a=base+ang,side=Math.abs(Math.sin(ang))>.5,r=side?o.w/2:o.d/2;return {x:o.x+Math.sin(a)*r,z:o.z+Math.cos(a)*r,w:side?o.d:o.w,a,edge};});}
function wcRectBounds(o){const a=o.a||0,X=(Math.abs(Math.cos(a))*o.w+Math.abs(Math.sin(a))*o.d)/2,Z=(Math.abs(Math.sin(a))*o.w+Math.abs(Math.cos(a))*o.d)/2;return [o.x-X,o.z-Z,o.x+X,o.z+Z];}
function wcAttachLateHomes(rows,extra,blocks,chunks,roads,land,hit){
 const nearby=wcSpatialBuildings(blocks,wcRectBounds),localRoad=wcRoadLocal(wcRoadSegments(roads)),batches=new Map(),stats={houses:0,entrances:0,blocked:0};
 for(const o of rows){if(o.type||o.w<4||o.d<4||o.h<2.6)continue;stats.houses++;
  const entry=wcChooseEntry(wcRectEdges(o),localRoad(o.x,o.z),(x,z)=>land(x,z)&&!nearby(x,z,.4).some(v=>v!==o&&hit(x,z,.31,v)));
  if(!entry){stats.blocked++;continue;}
  const id=extra.length+1;Object.assign(o,{type:'explore',style:o.h>18?'office':'apartment',id,name:'Gebäude '+id,door:entry.p,wcEntry:entry});extra.push(o);stats.entrances++;
  const X=Math.floor(o.x/64)*64+32,Z=Math.floor(o.z/64)*64+32,k=X+','+Z;if(!batches.has(k))batches.set(k,{x:X,z:Z,b:new Mesh()});wcEmitEntrance(batches.get(k).b,entry,0,entry.width);wcRepairLateFacade(batches.get(k).b,o,entry);
 }
 for(const v of batches.values())chunks.push({x:v.x,z:v.z,m:v.b.upload()});
 return stats;
}
function wcGeoEdges(f){const r=f.rings[0],edges=[];let area=0;for(let i=0;i<r.length;i++){const a=r[i],b=r[(i+1)%r.length];area+=a[0]*b[1]-b[0]*a[1];}
 for(let i=0;i<r.length;i++){const a=r[i],b=r[(i+1)%r.length],dx=b[0]-a[0],dz=b[1]-a[1],w=Math.hypot(dx,dz);if(w<1.6)continue;
  const s=area>=0?1:-1,nx=dz/w*s,nz=-dx/w*s;edges.push({x:(a[0]+b[0])/2,z:(a[1]+b[1])/2,w,a:Math.atan2(nx,nz),edge:i});}
 return edges;
}
function wcGeoAccess(f,nearby,segments,water){
 if(f.base>1||f.h<2.6||!f.rings?.[0])return null;
 const blocked=(x,z)=>water(x,z)||nearby(x,z,.4).some(o=>o.base<2&&x>=o.b[0]-.03&&x<=o.b[2]+.03&&z>=o.b[1]-.03&&z<=o.b[3]+.03&&wcPointRing(x,z,o.rings[0]));
 return wcChooseEntry(wcGeoEdges(f),segments,(x,z)=>!blocked(x,z));
}
function wcGeoEntryGrid(tile){
 const grid=new Map();for(const f of tile.buildings){if(!f.wcEntry)continue;const p=f.wcEntry.p,k=Math.floor(p.x/32)+','+Math.floor(p.z/32);if(!grid.has(k))grid.set(k,[]);grid.get(k).push(f);}tile.wcEntries=grid;
}
// Lazily generated residential interiors. Every door has its own persistent building identity,
// while 12 furnished variants share GPU geometry instead of allocating an entire city indoors.
function wcDetailedHome(variant){
 const b=new Mesh(),obs=[],scheme=variant%3,layout=Math.floor(variant/3),wall=[[.83,.80,.74],[.76,.81,.81],[.80,.77,.71]][scheme],wood=[[.45,.31,.20],[.59,.48,.35],[.36,.27,.20]][scheme],fabric=[[.27,.41,.49],[.42,.34,.29],[.34,.44,.33]][scheme],whiteRoom=[.88,.86,.81],metal=[.22,.25,.27],glass=[.28,.45,.53];
 const mirror=layout%2===0?1:-1;
 const box=(x,y,z,w,h,d,c,m=0)=>b.box(x*mirror,y,z,w,h,d,c,m);
 const prop=(x,z,w,d,h,c)=>{box(x,0,z,w,h,d,c);obs.push({x:x*mirror,z,w,d,h});};
 const trim=(x,z,w,d,h=.11)=>box(x,.035,z,w,h,d,wood);
 // A central 3.4m corridor links four separately lit, furnished zones.
 b.floor(-8,-7,8,7,0,[.59,.53,.44],9.6);
 for(let i=0;i<17;i++)b.floor(-7.9,-6.9+i*.8,7.9,-6.89+i*.8,.016,[.43,.37,.31],9.6);
 for(const x of [-7.95,7.95])box(x,0,0,.24,3.8,14,wall);
 box(0,0,6.94,16,3.8,.24,wall);for(const x of [-4.6,4.6])box(x,0,-6.94,6.8,3.8,.24,wall);
 // Partition flanks with wide door openings to the living room, kitchen, bedroom and bathroom.
 for(const x of [-1.85,1.85]){for(const [z,d] of [[-5.8,2.1],[-.65,3.2],[5.60,2.6]]){prop(x,z,.15,d,3.45,wall);trim(x,z,.23,d);}
  for(const z of [-3.6,2.55]){box(x,2.36,z,.23,.20,1.9,wood);box(x,0,z-.95,.23,2.4,.09,wood);box(x,0,z+.95,.23,2.4,.09,wood);}}
 for(const x of [-4.9,4.9])prop(x,1.04,5.9,.15,3.45,wall);
 // Living room: sofa, cushions, coffee table, cabinet, wall-mounted TV, rug, books, lamp.
 prop(-6.0,-3.3,1.42,3.0,.48,fabric);box(-6.60,.48,-3.3,.25,.55,3.0,fabric);
 for(const z of [-4.5,-2.1])box(-6.0,.47,z,1.42,.27,.25,fabric);
 for(const z of [-4.1,-3.3,-2.5])box(-6.06,.53,z,.68,.19,.68,layout>1?[.72,.60,.37]:whiteRoom);
 prop(-4.3,-3.4,1.0,1.58,.40,wood);box(-4.3,.40,-3.4,1.14,.085,1.66,wood);
 box(-4.4,.49,-3.3,.23,.06,.36,[.72,.63,.40]);box(-4.0,.49,-3.8,.17,.13,.17,whiteRoom);
 prop(-4.8,-6.29,3.2,.65,.65,wood);box(-4.8,1.05,-6.57,2.40,1.25,.10,metal);box(-4.8,1.15,-6.50,2.20,1.04,.02,[.10,.15,.19],4);
 b.floor(Math.min(-5.4*mirror,-3.2*mirror),-5.1,Math.max(-5.4*mirror,-3.2*mirror),-1.7,.025,fabric,1);
 prop(-7.0,-.10,.40,.40,.12,metal);box(-7,0,-.10,.07,1.7,.07,metal);b.ell(-7*mirror,1.72,-.10,.28,.22,.28,[.92,.83,.63],12,6);
 // Kitchen: cabinets, countertop, sink/faucet, hob, oven, refrigerator and dining area.
 prop(6.84,-3.05,1.45,5.3,.88,whiteRoom);box(6.82,.88,-3.05,1.52,.10,5.42,metal);
 for(let z=-5.1;z<=-1.0;z+=.84){box(6.06,.14,z,.045,.58,.72,wood);box(6.025,.61,z,.04,.055,.33,metal);box(7.23,1.70,z,.75,.70,.74,wood);}
 box(6.76,.981,-4.35,.76,.019,.78,[.52,.55,.57],33.7);box(6.76,.999,-4.35,.52,.014,.58,[.20,.26,.29]);box(7.02,1.0,-4.49,.045,.25,.05,metal);box(6.87,1.23,-4.49,.34,.045,.05,metal);
 box(6.64,.985,-2.52,.85,.025,.79,metal);for(const x of [6.43,6.83])for(const z of [-2.75,-2.29])b.disk(x*mirror,z,1.017,.14,[.09,.10,.11]);
 box(6.055,.33,-2.52,.05,.40,.68,[.12,.15,.17],4);box(6.02,.68,-2.52,.09,.045,.52,metal);
 prop(4.0,-6.25,1.02,1.16,2.02,[.70,.73,.72]);box(4.0,.72,-5.64,.98,.045,.06,metal);box(4.37,.93,-5.62,.05,.37,.07,metal);
 prop(4.58,-2.70,1.35,1.45,.76,wood);box(4.58,.76,-2.70,1.46,.08,1.57,wood);
 for(const z of [-3.81,-1.58]){prop(4.58,z,.54,.56,.45,fabric);box(4.58,.45,z+(z<-2.7?-.25:.25),.54,.48,.07,wood);}
 // Bedroom: double bed, individual pillows, folded bedding, wardrobe, nightstand.
 prop(-5.92,4.76,2.70,3.25,.43,wood);box(-5.92,.43,4.76,2.60,.25,3.15,whiteRoom);box(-5.92,.69,4.37,2.56,.075,2.21,fabric);
 box(-5.92,.43,6.35,2.77,.77,.13,wood);
 for(const x of [-6.53,-5.31]){box(x,.71,5.82,1.02,.18,.52,[.96,.94,.89]);}
 prop(-3.65,5.85,.65,.60,.63,wood);box(-3.65,.63,5.85,.30,.23,.30,[.88,.82,.60],5);
 prop(-7.30,2.22,1.06,1.85,2.32,wood);for(const z of [1.79,2.65]){box(-6.74,.07,z,.045,2.13,.77,wood);box(-6.69,1.04,z,.06,.23,.045,metal);}
 // Bathroom: tiled floor, shower enclosure, sink, mirror, toilet, towels.
 b.floor(Math.min(2.0*mirror,7.8*mirror),1.2,Math.max(2.0*mirror,7.8*mirror),6.8,.025,[.69,.75,.74],9.6);
 for(let z=1.3;z<6.7;z+=.6)box(7.78,.42,z,.055,2.1,.56,[.79,.83,.81],33.5);
 prop(6.45,5.65,2.10,1.8,.15,[.83,.84,.80]);box(7.45,.15,5.65,.055,2.0,1.8,glass,4.12);box(6.45,.15,6.54,2.10,2.0,.055,glass,4.12);box(7.4,1.85,5.25,.13,.08,.28,metal);
 prop(4.68,6.20,1.02,.68,.78,wood);box(4.68,.78,6.20,1.16,.11,.80,whiteRoom);b.ell(4.68*mirror,.88,6.2,.32,.045,.22,[.70,.73,.71],12,6);
 box(4.68,1.15,6.78,1.02,1.06,.08,metal);box(4.68,1.22,6.72,.88,.92,.035,glass,4.12);
 prop(6.87,2.50,.65,1.15,.42,whiteRoom);b.ell(6.87*mirror,.45,2.5,.32,.12,.43,whiteRoom,12,6);box(6.87,.42,2.98,.65,.63,.30,whiteRoom);
 box(7.76,1.13,3.30,.10,.70,.64,fabric);
 // Plinths, real window geometry and curtains, ceiling lights, pictures.
 for(const side of [-1,1]){for(const z of [-3.55,4.55]){box(side*7.79,1.04,z,.10,1.45,2.10,metal);box(side*7.71,1.12,z,.035,1.28,1.94,glass,4.12);box(side*7.68,1.12,z,.035,1.28,.055,wood);
  if(layout!==3)for(const dz of [-1.03,1.03])box(side*7.55,.88,z+dz,.12,1.81,.32,fabric);
  box(side*7.50,2.58,z,.065,.065,2.45,metal);}
  trim(side*7.78,0,.08,13.55);}
 for(const x of [-4.75,4.75])for(const z of [-3.0,4.0]){box(x,3.44,z,.84,.07,.84,metal);box(x,3.40,z,.72,.045,.72,[.97,.92,.76],5);}
 for(const z of [-4,0,4])box(0,3.58,z,.57,.07,.57,[.96,.91,.76],5);
 for(const z of [-1.0,3.5]){box(1.75,1.55,z,.055,.78,.85,wood);box(1.71,1.62,z,.025,.64,.71,[.35,.49,.43]);}
 b.floor(-.96,-6.79,.96,-5.67,.031,[.35,.58,.43],1);
 return {m:b.upload(),obs};
}
function wcHomeVariant(o){return Math.floor(wcAssetHash(o.x||0,o.z||0,o.id||0)*12);}
function wcOrientedRing(r,outer=true){let area=0;for(let i=0;i<r.length;i++){const a=r[i],q=r[(i+1)%r.length];area+=a[0]*q[1]-q[0]*a[1];}return (area>=0)===outer?r:r.slice().reverse();}
function wcBasicFacade(b,a,q,base,top,seed,entry=null){
 const dx=q[0]-a[0],dz=q[1]-a[1],L=Math.hypot(dx,dz),H=top-base;if(L<3||H<2.6)return;
 const ux=dx/L,uz=dz/L,nx=uz,nz=-ux,cols=Math.min(4,Math.max(1,Math.floor(L/3.2))),rows=Math.min(9,Math.max(1,Math.floor(H/2.8))),step=L/(cols+1),fh=H/rows;
 const P=(u,y,v)=>[a[0]+u*ux+v*nx,y,a[1]+u*uz+v*nz];
 const face=(u,y,w,h,depth,c,m)=>b.quad(P(u+w/2,y,depth),P(u-w/2,y,depth),P(u-w/2,y+h,depth),P(u+w/2,y+h,depth),c,m);
 const trim=[[.65,.62,.56],[.74,.72,.68],[.47,.50,.49]][Math.floor(seed*3)];
 for(let f=0;f<rows;f++)for(let j=1;j<=cols;j++){const u=step*j,y=base+f*fh+.64,w=Math.min(1.46,step*.68),h=Math.min(1.5,fh*.54);if(y+h>top-.12)continue;if(f===0&&entry&&Math.hypot(a[0]+u*ux-entry.x,a[1]+u*uz-entry.z)<1.55)continue;face(u,y-.065,w+.13,h+.13,.038,trim,33.5);face(u,y,w,h,.051,[.25,.36,.42],4.12);face(u,y,.045,h,.064,trim,33.7);}
}
function wcRepairLateFacade(b,o,entry){
 if(!o.cc37Suburb&&!o.cc50Infill&&o.cc33House)return; // other city models already have four-sided glazing
 if(o.ccIVCompact)return;
 const edges=wcRectEdges(o),top=o.h-(o.cc37Suburb?1.05:.30);
 for(const e of edges){if(o.cc37Suburb&&e.edge===0)continue;const ux=Math.cos(e.a),uz=-Math.sin(e.a),a=[e.x+ux*e.w/2,e.z+uz*e.w/2],q=[e.x-ux*e.w/2,e.z-uz*e.w/2];wcBasicFacade(b,a,q,0,top,wcAssetHash(o.x,o.z,e.edge),entry);}
}
