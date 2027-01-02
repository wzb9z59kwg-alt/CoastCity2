/* Fictional ground vehicle contact: remove inward normal velocity, retain a
   small verified tangential displacement. Never create airborne state. */
function wcGroundContactNormal(cx,cz,dx,dz,ring){
 if(!Array.isArray(ring)||ring.length<3)return null;
 let area=0;for(let i=0;i<ring.length;i++){const p=ring[i],q=ring[(i+1)%ring.length];area+=p[0]*q[1]-q[0]*p[1];}
 if(!Number.isFinite(area)||Math.abs(area)<1e-8)return null;
 let best=null,dist=Infinity,approach=-Infinity;
 for(let i=0;i<ring.length;i++){
  const p=ring[i],q=ring[(i+1)%ring.length],ex=q[0]-p[0],ez=q[1]-p[1],L=Math.hypot(ex,ez);if(L<1e-6)continue;
  const f=Math.max(0,Math.min(1,((cx-p[0])*ex+(cz-p[1])*ez)/(L*L))),u=cx-p[0]-ex*f,v=cz-p[1]-ez*f,d=u*u+v*v;
  const sign=area>0?1:-1,nx=sign*ez/L,nz=-sign*ex/L,into=-(dx*nx+dz*nz);
  if(d<dist-1e-7||Math.abs(d-dist)<1e-7&&into>approach){dist=d;approach=into;best=[nx,nz];}
 }return best;
}
function wcGroundContactRectangle(o){
 if(!o||![o.x,o.z,o.w,o.d].every(Number.isFinite)||o.w<=0||o.d<=0)return null;
 const C=Math.cos(o.a||0),S=Math.sin(o.a||0),w=o.w*.5,d=o.d*.5;
 return [[-w,-d],[w,-d],[w,d],[-w,d]].map(([x,z])=>[o.x+C*x+S*z,o.z-S*x+C*z]);
}
function wcGroundContactZone(c,n){
 if(!n)return c.v<0?1:0;const dx=-n[0],dz=-n[1],f=dx*Math.sin(c.a)+dz*Math.cos(c.a),s=dx*Math.cos(c.a)-dz*Math.sin(c.a);
 return Math.abs(f)/2.15>=Math.abs(s)/1.05?(f>=0?0:1):(s<0?2:3);
}
function wcGroundContactMotion(c,x,z,a,ring,allowed){
 const dx=x-c.x,dz=z-c.z,L=Math.hypot(dx,dz),v=c.v||0;
 let n=wcGroundContactNormal(c.x,c.z,dx,dz,ring);if(!n||!Number.isFinite(L)||L<1e-6||c.airborne||c.loop||(c.airY||0)>.12){c.v=0;return false;}
 const f=dx*n[0]+dz*n[1],toward=Math.max(0,-f)/L;
 // A head-on jam stops. For genuine glancing contact, only use the safe
 // tangent, damped in proportion to impact and limited by original travel.
 const retention=Math.max(.35,.82-toward*.36),tx=(dx-n[0]*f)*retention,tz=(dz-n[1]*f)*retention,m=Math.hypot(tx,tz);
 if(toward>.76||m<.012||f>1e-5||!allowed||!allowed(c.x+tx,c.z+tz,a)){c.v=0;return false;}
 c.x+=tx;c.z+=tz;c.a=a;
 c.v=Math.sign(v)*Math.min(Math.abs(v)*Math.min(1,m/L),toward>.35?6:14);return true;
}
