function lifeFor(t){
 if(geoLife.has(t))return geoLife.get(t);const people=[],traffic=[],segments=[];let n=0;
 for(const r of t.roads){if(r.water||r.w<5)continue;for(let i=1;i<r.points.length;i++){const a=r.points[i-1],b=r.points[i],L=Math.hypot(b[0]-a[0],b[1]-a[1]);if(L<8)continue;const dir=Math.atan2(b[0]-a[0],b[1]-a[1]);segments.push({a,b,L,dir,w:r.w});}}
 const step=Math.max(1,Math.floor(segments.length/90));
 for(let k=0;k<segments.length&&n<90;k+=step){const q=segments[k];if(q.L<18)continue;n++;let {a,b,L,dir,w}=q,side=n%2?1:-1,off=w/2+1.1,x=-Math.cos(dir)*off*side,z=Math.sin(dir)*off*side;people.push({a0:[a[0]+x,a[1]+z],b0:[b[0]+x,b[1]+z],x:a[0]+x,z:a[1]+z,a:dir,L,offset:n*9,phase:n,kind:n%5,civilian:true,hp:100});
 if(n%2===0){const c=makeCar(a[0],a[1],dir);c.geoTraffic=true;c.mode='traffic';c.v=5;c.wcRoute=q;c.wcS=L*((n*.618)%1);c.wcDir=n%4===0?-1:1;wcGeoPose(c);traffic.push(c);}}
 const v={people,traffic,segments};geoLife.set(t,v);return v;
}
function wcGeoPose(c){const q=c.wcRoute,k=c.wcS/q.L,dir=q.dir+(c.wcDir<0?Math.PI:0),off=Math.min(1.7,q.w*.23);c.a=dir;c.x=q.a[0]+(q.b[0]-q.a[0])*k+Math.cos(dir)*off;c.z=q.a[1]+(q.b[1]-q.a[1])*k-Math.sin(dir)*off;c.wcGround=heightAt(c.x,c.z);}
let wcGeoPedestrians=[];
function wcGeoTick(dt,p){
 const active=new Set(),routes=[],ped=[];for(const t of tiles.values()){const b=t.bounds;if(p.x<b[0]-220||p.x>b[2]+220||p.z<b[1]-220||p.z>b[3]+220)continue;const v=lifeFor(t);for(const seg of v.segments)routes.push(seg);for(const q of v.people){if(D(q,p)>160)continue;ped.push(q);if(q.wcRagdoll){wcTickRagdoll(q,dt,geoClear);continue;}q.offset+=dt*1.25;const f=(q.offset%(2*q.L))/q.L,k=f<1?f:2-f;q.x=q.a0[0]+(q.b0[0]-q.a0[0])*k;q.z=q.a0[1]+(q.b0[1]-q.a0[1])*k;q.a=Math.atan2(q.b0[0]-q.a0[0],q.b0[1]-q.a0[1])+(f>1?Math.PI:0);}
 for(const c of v.traffic){if(c!==car&&D(c,p)>240)continue;active.add(c);if(!cars.includes(c)&&!cars.some(o=>D(o,c)<5))cars.push(c);}}
 cars=cars.filter(c=>!c.geoTraffic||c===car||c.mode==='player'||active.has(c));wcGeoPedestrians=ped;
 for(const c of active){if(c===car)continue;if(wcCoast(c,dt,geoCarClear))continue;if(c.mode!=='traffic'||!cars.includes(c))continue;
 const lead=cars.some(o=>o!==c&&D(c,o)<9&&Math.cos(c.a)*Math.cos(o.a)+Math.sin(c.a)*Math.sin(o.a)>.4&&Math.sin(c.a)*(o.x-c.x)+Math.cos(c.a)*(o.z-c.z)>0);
 c.v=Math.max(0,Math.min(11,c.v+(lead?-6:2.4)*dt));const prev={x:c.x,z:c.z,a:c.a,s:c.wcS,route:c.wcRoute,dir:c.wcDir};c.wcS+=c.wcDir*c.v*dt;
 if(c.wcS<0||c.wcS>c.wcRoute.L){const q=c.wcRoute,end=c.wcDir>0?q.b:q.a;let best=null,score=-2;for(const r of routes){if(r===q)continue;for(const d of [1,-1]){const pt=d>0?r.a:r.b;if(Math.hypot(pt[0]-end[0],pt[1]-end[1])>2.2)continue;const a=r.dir+(d<0?Math.PI:0),s=Math.cos(a-c.a);if(s>score){best={r,d};score=s;}}}if(best){c.wcRoute=best.r;c.wcDir=best.d;c.wcS=best.d>0?0:best.r.L;}else{c.wcS=Math.max(0,Math.min(q.L,c.wcS));c.wcDir*=-1;c.v=1;}}
 wcGeoPose(c);if(!geoCarClear(c,c.x,c.z,c.a)||cars.some(o=>o!==c&&D(c,o)<3.7&&boxHit(c.x,c.z,1.05,o))){Object.assign(c,{x:prev.x,z:prev.z,a:prev.a,wcS:prev.s,wcRoute:prev.route,wcDir:prev.dir,v:0});continue;}
 for(const q of ped)if(wcCanImpact(q)&&boxHit(q.x,q.z,.35,c))wcVehicleImpact(q,c,c);
 }
}
function drawGeoLife(t,p,now){const v=lifeFor(t);for(const q of v.people){if(D(q,p)>100||wetAt(q.x,q.z)||collides(q.x,q.z))continue;geoY=heightAt(q.x,q.z);human(q,now*.006+q.phase,q.kind);geoY=0;}}
