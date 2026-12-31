// Photo reference: physically projecting concrete balconies, slender steel rails,
// separate glazing/frames, sills, AC units. Local axes work on arbitrary footprint edges.
function wcP3Wall(b,a,q,base,top,col,budget,balconies,windows=true){
 const dx=q[0]-a[0],dz=q[1]-a[1],L=Math.hypot(dx,dz);
 if(L<3.6||top-base<5.4||budget.left<100)return;
 const ux=dx/L,uz=dz/L,nx=uz,nz=-ux;
 const p=(u,y,v)=>[a[0]+u*ux+v*nx,y,a[1]+u*uz+v*nz];
 const face=(u0,y0,u1,y1,v,c,m=0)=>{
  if(budget.left<6)return;budget.left-=6;
  b.quad(p(u1,y0,v),p(u0,y0,v),p(u0,y1,v),p(u1,y1,v),c,m);
 };
 const block=(u0,y0,u1,y1,v0,v1,c,m=0)=>{
  if(budget.left<36)return;budget.left-=36;
  const A=p(u0,y0,v0),B=p(u1,y0,v0),C=p(u1,y0,v1),D=p(u0,y0,v1),E=p(u0,y1,v0),F=p(u1,y1,v0),G=p(u1,y1,v1),H=p(u0,y1,v1);
  b.quad(C,D,H,G,c,m);b.quad(A,B,F,E,c,m);b.quad(D,A,E,H,c,m);b.quad(B,C,G,F,c,m);b.quad(H,E,F,G,c,m);b.quad(A,D,C,B,c,m);
 };
 const seed=wcAssetHash(a[0],a[1],q[0]),style=Math.floor(seed*8);
 const trim=col.map(v=>Math.min(.94,v*1.12)),slab=[.65,.65,.62],metal=[.25,.28,.29];
 const floorH=[2.65,2.85,3.05,2.95,2.75,3.15,2.70,2.80][style];
 const floors=Math.min(10,Math.floor((top-base-.35)/floorH)),cols=Math.min(7,Math.max(1,Math.floor(L/[2.2,3.1,2.7,3.3,2.4,2.9,2.5,3.0][style]))),step=L/(cols+1);
 if(style===3||style===6)block(L*.44,base,L*.56,top,.014,.12,trim,33.5);
 for(let f=windows?0:1;f<floors&&budget.left>=100;f++){
  const floor=base+f*floorH;
  if(floor+2.35>top)break;
  const hasBalcony=balconies&&f>0&&f<=9&&L>5.5&&style!==2&&(style!==5||f%2===1);
  if(hasBalcony){
   const u0=L*(style===1?.36:style===4?.22:.12),u1=L*(style===1?.88:style===4?.68:.88),depth=.72+seed*.60;
   block(u0,floor-.13,u1,floor+.06,0,depth,slab,33.5);
   block(u0,floor+.06,u1,floor+.15,depth-.07,depth,trim,33.5);
   const posts=Math.min(7,Math.max(2,Math.ceil((u1-u0)/1.25)));
   for(let j=0;j<=posts;j++){let u=u0+(u1-u0)*j/posts;block(u-.022,floor+.12,u+.022,floor+1.10,depth-.06,depth-.02,metal,33.7);}
   if(style===4||style===7)block(u0,floor+.15,u1,floor+.85,depth-.09,depth-.035,style===4?[.42,.58,.63]:trim,style===4?4.12:33.5);
   for(let y of (style===4||style===7?[1.08]:[.36,.57,.79,1.08]))block(u0,floor+y,u1,floor+y+.028,depth-.065,depth-.018,metal,33.7);
   // Returns close the balcony on the sides.
   for(let u of [u0,u1]){for(let y of [.36,.57,.79,1.08])block(u-.022,floor+y,u+.022,floor+y+.028,.08,depth,metal,33.7);block(u-.022,floor+.12,u+.022,floor+1.1,.09,.135,metal,33.7);}
  }
  if(!windows)continue;
  for(let j=0;j<cols&&budget.left>=100;j++){
   const u=(j+1)*step,ww=Math.min([1.48,1.8,1.1,1.9,1.32,1.52,1.12,2.0][style],step*.71),bottom=floor+(hasBalcony?.12:.60+seed*.26),height=hasBalcony?2.08:[1.4,1.65,1.18,1.7,1.45,1.28,1.55,1.38][style];
   // Window recess illusion: dark reveal, inset reflective glazing and actual metal mullion.
   face(u-ww*.5-.07,bottom-.07,u+ww*.5+.07,bottom+height+.07,.018,metal,33.7);
   face(u-ww*.5,bottom,u+ww*.5,bottom+height,.027,[.15,.23,.28],4.12+.25*((seed+f*.23+j*.17)%1));
   if(style!==2)block(u-.022,bottom,u+.022,bottom+height,.025,.065,trim,33.7);
   if(style===2||style===6){face(u-ww*.5-.19,bottom,u-ww*.5-.04,bottom+height,.04,trim,33.7);face(u+ww*.5+.04,bottom,u+ww*.5+.19,bottom+height,.04,trim,33.7);}
   block(u-ww*.5-.08,bottom-.045,u+ww*.5+.08,bottom+.025,.018,.13,trim,33.5);
   if(hasBalcony&&j===cols-1&&(f+Math.floor(seed*8))%3===0){
    let v=Math.min(L-.48,u+ww*.5+.30);if(v-u>ww*.5+.15){
     block(v-.27,floor+.3,v+.27,floor+.72,.07,.35,[.69,.71,.71],33.7);
     face(v-.21,floor+.38,v+.21,floor+.64,.355,[.22,.25,.26],33.7);
     for(let k=0;k<4;k++)face(v-.19,floor+.40+k*.055,v+.19,floor+.415+k*.055,.36,metal,33.7);
    }
   }
  }
 }
}
function wcP3ClassicBalconies(b,o,col){
 if(o.h<5.4||o.w<5.5)return;
 const budget={left:6500};
 wcP3Wall(b,[o.x+o.w/2,o.z+o.d/2],[o.x-o.w/2,o.z+o.d/2],0,o.h,col,budget,true,false);
}
// Neighbouring footprints must not be intersected by a projecting balcony.
// Conservative bounding rectangle; respects the original building/collision layout.
function wcP3GeoBalconyClear(buildings,f,a,q){
 const dx=q[0]-a[0],dz=q[1]-a[1],l=Math.hypot(dx,dz);if(l<5.5)return false;
 const nx=dz/l,nz=-dx/l,u=[.12,.88],points=[];
 for(const t of u)for(const d of [.04,1.42])points.push([a[0]+dx*t+nx*d,a[1]+dz*t+nz*d]);
 const x0=Math.min(...points.map(p=>p[0])),x1=Math.max(...points.map(p=>p[0]));
 const z0=Math.min(...points.map(p=>p[1])),z1=Math.max(...points.map(p=>p[1]));
 return !buildings.some(o=>o!==f&&o.h>2.6&&o.base<f.h&&o.b[0]<x1&&o.b[2]>x0&&o.b[1]<z1&&o.b[3]>z0);
}
