// Deterministic non-palm street trees. Tapered branches, varied crown, fallen leaves.
// Bounded geometry; trees keep existing locations and collision footprints.
function wcP4Tree(b,x,y,z,seed){
 let state=(Math.floor(Math.abs(seed)*1000003)^0x6ab59f)>>>0;
 const rand=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;};
 const h=4.2+rand()*1.65,bare=rand()<.22,autumn=!bare&&rand()<.22;
 const bark=[.30,.235,.18],leaf=autumn?[.52,.40,.16]:[.22,.37,.15];
 const sub=(a,c)=>a.map((v,i)=>v-c[i]),cross=(a,c)=>[a[1]*c[2]-a[2]*c[1],a[2]*c[0]-a[0]*c[2],a[0]*c[1]-a[1]*c[0]],unit=a=>{const l=Math.hypot(...a)||1;return a.map(v=>v/l);};
 function twig(a,c,r0,r1,sides=5){
  const axis=unit(sub(c,a)),u=unit(cross(axis,Math.abs(axis[1])>.9?[1,0,0]:[0,1,0])),v=cross(axis,u);
  const point=(p,r,i)=>p.map((w,j)=>w+r*(u[j]*Math.cos(i*6.2831853/sides)+v[j]*Math.sin(i*6.2831853/sides)));
  for(let i=0;i<sides;i++){let col=bark.map(k=>k*(.85+.22*(i%3)/2));b.quad(point(a,r0,i),point(a,r0,i+1),point(c,r1,i+1),point(c,r1,i),col,35.35);}
 }
 const root=[x,y,z],fork=[x+.09,y+h*.54,z-.08],tip=[x+.16,y+h*.94,z+.15];
 twig(root,fork,.15,.085,7);twig(fork,tip,.085,.023,6);
 for(let i=0;i<5;i++){
  const a=i*6.2831853/5+rand()*.45,r=1.05+rand()*.6;
  const start=[x+.05,y+h*(.43+.06*i),z],mid=[x+Math.cos(a)*r*.60,y+h*(.72+rand()*.12),z+Math.sin(a)*r*.60],end=[x+Math.cos(a)*r,y+h*(.86+rand()*.11),z+Math.sin(a)*r];
  twig(start,mid,.064,.035);twig(mid,end,.035,.012);
  for(let j=0;j<2;j++){
   const k=a+(j?1:-1)*(.5+rand()*.35),p=[end[0]+Math.cos(k)*.47,end[1]+.3+rand()*.32,end[2]+Math.sin(k)*.47];
   twig(mid,p,.022,.006,4);
   if(!bare){
    const c=leaf.map(v=>v*(.83+rand()*.35));
    // Irregular, intersecting opaque leaf clusters with real silhouette.
    const mark=b.v.length;b.ell(p[0],p[1],p[2],.47+rand()*.15,.35+rand()*.16,.42+rand()*.18,c,6,3);for(let n=mark+9;n<b.v.length;n+=10)b.v[n]=35.15;
    for(let k=0;k<4;k++){
     const a=rand()*6.2831853,dx=Math.cos(a)*.14,dz=Math.sin(a)*.14,xx=p[0]+(rand()-.5)*.8,zz=p[2]+(rand()-.5)*.8,yy=p[1]+(rand()-.5)*.6;
     b.tri([xx-dx,yy,zz-dz],[xx+dx,yy+.045,zz+dz],[xx,yy+.19,zz],c,35.15);
     b.tri([xx+dx,yy+.045,zz+dz],[xx-dx,yy,zz-dz],[xx,yy+.19,zz],c,35.15);
    }
   }
  }
 }
 // Small fallen-leaf geometry at tree base; no ground-plane collisions.
 for(let i=0;i<13;i++){
  const a=rand()*6.2831853,r=.23+rand()*.67,xx=x+Math.cos(a)*r,zz=z+Math.sin(a)*r,dx=Math.cos(a+.6)*.07,dz=Math.sin(a+.6)*.07;
  const c=[.28+rand()*.15,.20+rand()*.12,.09+rand()*.05];
  b.tri([xx-dx,y+.018,zz-dz],[xx+dx,y+.024,zz+dz],[xx-dz*.45,y+.027,zz+dx*.45],c,0);
 }
}
// Flush road-edge drain: a steel frame and individually modeled slots/grate bars.
function wcP4Drain(b,x,y,z,ux,uz){
 const nx=-uz,nz=ux,p=(u,v,h)=>[x+ux*u+nx*v,y+h,z+uz*u+nz*v];
 const quad=(u0,v0,u1,v1,h,c)=>b.quad(p(u0,v0,h),p(u0,v1,h),p(u1,v1,h),p(u1,v0,h),c,0);
 quad(-.31,-.15,.31,.15,0,[.18,.19,.19]);
 quad(-.27,-.11,.27,.11,.001,[.085,.09,.09]);
 for(let i=0;i<8;i++){let u=-.245+i*.07;quad(u,-.108,u+.025,.108,.003,[.31,.32,.31]);}
}
