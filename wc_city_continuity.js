// The far city is derived from the same collision/plot registry as the close city.
// No invented streets or extra structures are placed at the edge of a chunk.
function wcHorizonBuild(blocks){
 const tiles=new Map(),seen=new Set(),palette=[[.72,.69,.64],[.79,.74,.66],[.63,.67,.67],[.70,.63,.54],[.74,.75,.70]];
 for(const o of blocks){if(!o||o.h<2.6||o.w<4||o.d<4)continue;const identity=[o.x.toFixed(2),o.z.toFixed(2),o.w.toFixed(2),o.d.toFixed(2)].join('/');if(seen.has(identity))continue;seen.add(identity);
  const x=Math.floor(o.x/96)*96+48,z=Math.floor(o.z/96)*96+48,k=x+','+z;if(!tiles.has(k))tiles.set(k,{x,z,b:new Mesh(),count:0});
  const t=tiles.get(k),q=wcAssetHash(o.x,o.z,13),col=palette[Math.floor(q*palette.length)],h=o.h,w=Math.max(2,o.w-.13),d=Math.max(2,o.d-.13),a=o.a||0;
  // Mesh slightly inset to avoid z-fighting in the complementary near/far dissolve.
  const b=new Mesh(),roof=h>4&&h<15&&q>.48?.70:0;
  b.box(0,0,0,w,h-roof,d,col,2);
  if(roof){const A=[-w/2,h-roof,-d/2],B=[w/2,h-roof,-d/2],C=[w/2,h-roof,d/2],D=[-w/2,h-roof,d/2],R=[0,h,-d/2],S=[0,h,d/2],c=[.40,.30,.23];b.quad(A,D,S,R,c,0);b.quad(C,B,R,S,c,0);b.tri(A,R,B,col,0);b.tri(D,C,S,col,0);}
  else b.box(0,h-.19,0,w+.03,.18,d+.03,col.map(c=>c*.75),0);
  const cs=Math.cos(a),sn=Math.sin(a);
  for(let i=0;i<b.v.length;i+=10){const v=b.v;t.b.v.push(o.x+cs*v[i]+sn*v[i+2],v[i+1],o.z-sn*v[i]+cs*v[i+2],cs*v[i+3]+sn*v[i+5],v[i+4],-sn*v[i+3]+cs*v[i+5],v[i+6],v[i+7],v[i+8],v[i+9]);}
  t.count++;
 }
 return [...tiles.values()].map(t=>({x:t.x,z:t.z,m:t.b.upload(),count:t.count}));
}
function wcDrawHorizon(w,c,r){
 const start=Math.max(92,r-48),end=r+28;
 cc45Range(-start,end);
 for(const o of w.wcHorizon||[]){const d=Math.hypot(o.x-c.e[0],o.z-c.e[2]);if(d<start-80||d>970||!cc45Chunk(o,c,920,95))continue;draw(o.m);}
 cc45Range();
}
// Stable priority, including all tiles close enough to enter the visible scene.
function wcStreamPlan(tx,ty,x,z,vx,vz,bounds,radius=970){
 const rows=[];
 for(let dx=-2;dx<=2;dx++)for(let dz=-2;dz<=2;dz++){
  const X=tx+dx,Z=ty+dz,b=bounds(X,Z,14),d=Math.hypot(Math.max(b[0]-x,0,x-b[2]),Math.max(b[1]-z,0,z-b[3])),future=Math.hypot(Math.max(b[0]-x-vx,0,x+vx-b[2]),Math.max(b[1]-z-vz,0,z+vz-b[3]));
  if(d<=radius||future<=radius*.8||dx===0&&dz===0)rows.push({tx:X,ty:Z,z:14,k:'14/'+X+'/'+Z,priority:dx===0&&dz===0?-1:Math.min(d,future+65),d});
 }
 return rows.sort((a,b)=>a.priority-b.priority||a.tx-b.tx||a.ty-b.ty);
}
function wcLoadedViewDistance(x,z,tx,ty,has,bounds){
 let closest=Infinity;
 for(let dx=-2;dx<=2;dx++)for(let dz=-2;dz<=2;dz++){if(has(tx+dx,ty+dz))continue;const b=bounds(tx+dx,ty+dz,14),d=Math.hypot(Math.max(b[0]-x,0,x-b[2]),Math.max(b[1]-z,0,z-b[3]));closest=Math.min(closest,d);}
 // While an adjacent real tile is downloading, blend the loaded edge into atmospheric haze.
 return Number.isFinite(closest)?Math.max(28,Math.min(900,closest+2)):900;
}
// Flush physical street details at the real road/sidewalk elevations. No fabricated obstacles.
function wcSurfaceQuad(b,x,z,ux,uz,w,d,y,col,m=0){const nx=-uz,nz=ux,p=(u,v)=>[x+ux*u+nx*v,y,z+uz*u+nz*v];b.quad(p(-d/2,-w/2),p(-d/2,w/2),p(d/2,w/2),p(d/2,-w/2),col,m);}
function wcStreetDrain(b,x,y,z,ux,uz){
 wcSurfaceQuad(b,x,z,ux,uz,.30,.62,y,[.18,.19,.19],33.7);
 wcSurfaceQuad(b,x,z,ux,uz,.22,.54,y+.001,[.085,.09,.09],33.7);
 for(let i=0;i<8;i++){const u=-.245+i*.07;wcSurfaceQuad(b,x+ux*u,z+uz*u,ux,uz,.216,.025,y+.003,[.31,.32,.31],33.7);}
}
function wcStreetDetails(roads,opts={}){
 const batch=new Map(),used=new Set(),surface=opts.surface||((x,z,road)=>road?.04:.02),available=opts.available||(()=>true),asphalt=[.19,.205,.215],metal=[.22,.24,.25],dark=[.09,.10,.10];
 let count=0;
 function mesh(x,z){const X=Math.floor(x/48)*48+24,Z=Math.floor(z/48)*48+24,k=X+','+Z;if(!batch.has(k))batch.set(k,{x:X,z:Z,b:new Mesh()});return batch.get(k).b;}
 for(const r of roads){if(r.bridge||r.water||r.w<5||r.w>26)continue;const pts=r.pts||r.points;if(!pts||pts.length<2)continue;let carry=6+wcAssetHash(...wcRoadPoint(pts[0]),23)*7;
  for(let i=1;i<pts.length;i++){const A=wcRoadPoint(pts[i-1]),B=wcRoadPoint(pts[i]),dx=B[0]-A[0],dz=B[1]-A[1],L=Math.hypot(dx,dz);if(L<.01)continue;const ux=dx/L,uz=dz/L;
   for(;carry<L;carry+=17.5){const x=A[0]+ux*carry,z=A[1]+uz*carry,k=Math.round(x/5)+','+Math.round(z/5);if(used.has(k)||!available(x,z,true))continue;used.add(k);const q=wcAssetHash(x,z,63),b=mesh(x,z);
    if(q>.28){const side=q>.66?1:-1,X=x-uz*side*(r.w/2-.34),Z=z+ux*side*(r.w/2-.34);if(available(X,Z,true)){const y=surface(X,Z,true);if(Number.isFinite(y))wcStreetDrain(b,X,y+.009,Z,ux,uz);}}
    if(q<.67){const X=x+uz*.85,Z=z-ux*.85,y=surface(X,Z,true);if(Number.isFinite(y)&&available(X,Z,true)){b.disk(X,Z,y+.009,.34,metal,33.7);b.disk(X,Z,y+.012,.29,dark,33.7);for(let n=0;n<6;n++)wcSurfaceQuad(b,X+ux*(n-2.5)*.068,Z+uz*(n-2.5)*.068,ux,uz,.41,.026,y+.014,metal,33.7);}}
    // Subtle irregular road patches and seam strips, not large rectangles of black pavement.
    if(q>.52){const X=x+ux*1.6,Z=z+uz*1.6,y=surface(X,Z,true);if(Number.isFinite(y))wcSurfaceQuad(b,X,Z,ux,uz,.75,1.35,y+.005,asphalt,32);}
    for(const side of [-1,1]){const X=x-uz*side*(r.w/2+.92),Z=z+ux*side*(r.w/2+.92),y=surface(X,Z,false);if(!available(X,Z,false)||!Number.isFinite(y))continue;
     // Utility access cover with frame, recessed dark plate and real fixing screws.
     if(q>.40){wcSurfaceQuad(b,X,Z,ux,uz,.36,.48,y+.007,metal,33.7);wcSurfaceQuad(b,X,Z,ux,uz,.30,.42,y+.009,dark,33.7);for(const t of [-1,1])for(const v of [-1,1])b.disk(X+ux*t*.16-uz*v*.11,Z+uz*t*.16+ux*v*.11,y+.012,.014,[.51,.52,.52],0);}
     // Small irregular fallen leaf litter near curb, sparse enough for a maintained urban street.
     for(let j=0;j<4;j++){const h=wcAssetHash(X,Z,j+90),a=h*Math.PI*2,px=X+ux*(h-.5)*2.1-uz*(.08+j*.095),pz=Z+uz*(h-.5)*2.1+ux*(.08+j*.095),Y=surface(px,pz,false);if(!Number.isFinite(Y)||!available(px,pz,false))continue;const dx=Math.cos(a)*.045,dz=Math.sin(a)*.045,c=[.30+.14*h,.22+.08*h,.10+.035*h];b.tri([px-dx,Y+.008,pz-dz],[px+dx,Y+.016,pz+dz],[px-dz*.43,Y+.020,pz+dx*.43],c,0);}
     if(q>.83){const px=X+ux*.42,pz=Z+uz*.42;wcSurfaceQuad(b,px,pz,ux,uz,.025,.085,y+.013,[.79,.76,.65],0);}
    }
    count++;
   }
   carry-=L;
  }
 }
 return {count,chunks:[...batch.values()].filter(o=>o.b.v.length).map(o=>({x:o.x,z:o.z,m:o.b.upload(),wcStreetMicro:true}))};
}
