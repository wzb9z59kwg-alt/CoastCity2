// Real geographic road graph driving: source lane alignment, continuous route arcs, smooth braking.
function wcNaturalRoadId(q){if(q.wcNaturalId)return q.wcNaturalId;const p=[q.a,q.b].map(v=>Math.round(v[0]*100)+','+Math.round(v[1]*100)).sort();return q.wcNaturalId=p.join('|');}
function wcNaturalGraph(groups){
 // Actual source short connector pieces are used for routing, not extra car spawning.
 const old=wcNaturalGraph.cache;if(old&&old.groups.length===groups.length&&old.groups.every((v,i)=>v===groups[i]))return old;
 const keys=new Set(),ends=new Map();let total=0;
 for(const a of groups)for(const r of a){const key=wcNaturalRoadId(r);if(keys.has(key)||(r.airport&&!r.sourceTraffic))continue;keys.add(key);total++;
  for(const d of (r.sourceTraffic?[1]:[1,-1])){const pt=d>0?r.a:r.b,k=Math.floor(pt[0]/3)+','+Math.floor(pt[1]/3),v=ends.get(k)||[];v.push({r,d,pt,key});ends.set(k,v);}}
 return wcNaturalGraph.cache={groups:groups.slice(),ends,keys,total,revision:(old?.revision||0)+1};
}
function wcNaturalLane(q,d,s){const a=q.dir+(d<0?Math.PI:0),k=d>0?s/q.L:1-s/q.L,off=q.sourceTraffic?0:Math.min(1.7,q.w*.23);return [q.a[0]+(q.b[0]-q.a[0])*k+Math.cos(a)*off,q.a[1]+(q.b[1]-q.a[1])*k-Math.sin(a)*off,a];}
function wcNaturalAngle(a){return Math.atan2(Math.sin(a),Math.cos(a));}
function wcNaturalCurve(p,u){const v=1-u,[a,b,c,d]=p.ctrl,x=v*v*v*a[0]+3*v*v*u*b[0]+3*v*u*u*c[0]+u*u*u*d[0],z=v*v*v*a[1]+3*v*v*u*b[1]+3*v*u*u*c[1]+u*u*u*d[1],dx=3*v*v*(b[0]-a[0])+6*v*u*(c[0]-b[0])+3*u*u*(d[0]-c[0]),dz=3*v*v*(b[1]-a[1])+6*v*u*(c[1]-b[1])+3*u*u*(d[1]-c[1]);return [x,z,Math.atan2(dx,dz)];}
function wcNaturalCurveAt(p,s){const rows=p.lengths;let i=1;while(i<rows.length-1&&rows[i]<s)i++;const f=(s-rows[i-1])/Math.max(.0001,rows[i]-rows[i-1]);return wcNaturalCurve(p,(i-1+Math.max(0,Math.min(1,f)))/(rows.length-1));}
function wcNaturalOptions(q,dir,graph){
 const end=dir>0?q.b:q.a,inA=q.dir+(dir<0?Math.PI:0),ox=Math.floor(end[0]/3),oz=Math.floor(end[1]/3),candidates=[];
 for(let x=ox-1;x<=ox+1;x++)for(let z=oz-1;z<=oz+1;z++)for(const o of graph.ends.get(x+','+z)||[]){
  if(o.key===wcNaturalRoadId(q))continue;const gap=Math.hypot(o.pt[0]-end[0],o.pt[1]-end[1]);if(gap>2.2)continue;
  const a=o.r.dir+(o.d<0?Math.PI:0),angle=wcNaturalAngle(a-inA);if(Math.abs(angle)>2.57)continue;candidates.push({...o,gap,angle});
 }
 if(!candidates.length)return [];
 const minGap=Math.min(...candidates.map(v=>v.gap));return candidates.filter(v=>v.gap<=Math.max(.16,minGap+.30));
}
function wcNaturalRank(opts,c,q){
 if(opts.length<2)return opts;
 const salt=(c.wcNaturalTurns||0)*13+(c.wcNaturalSeed||0)*97,random=v=>{const a=Math.sin(v.r.a[0]*12.9898+v.r.a[1]*78.233+v.d*8.373+salt)*43758.5453;return a-Math.floor(a);},turnChoice=Math.sin(salt*2.83+q.a[0]*.317+q.b[1]*.139);
 // The deterministic score depends on the route and car state, not sort
 // position. Keep the original stable comparator and in-place result.
 const score=v=>Math.abs(v.angle)*(turnChoice>.45?.20:1.55)+v.gap*2+random(v)*(turnChoice>.45?1.80:.32);
 if(opts.length===2)return opts.sort((a,b)=>score(a)-score(b)||a.key.localeCompare(b.key)||a.d-b.d);
 const ranked=opts.map(v=>({v,score:score(v)}));
 ranked.sort((a,b)=>a.score-b.score||a.v.key.localeCompare(b.v.key)||a.v.d-b.v.d);
 for(let i=0;i<opts.length;i++)opts[i]=ranked[i].v;
 return opts;
}
function wcNaturalPlan(c,graph){
 const q=c.wcRoute,dir=c.wcDir,s=dir>0?c.wcS:q.L-c.wcS,inA=q.dir+(dir<0?Math.PI:0),opts=wcNaturalRank(wcNaturalOptions(q,dir,graph),c,q);
 for(const original of opts){
  if(original.r.sourceTraffic&&((c.w||2.1)>2.30||(c.d||4.3)>4.36))continue;
  let o=original,via=[],ahead=0;
  // Inline short connectors must not force right-angle curves to begin inside the junction.
  // Look through up to 3 nearly collinear source pieces; all are traversed geometrically.
  for(let i=0;i<3&&o.r.L<5&&ahead+o.r.L<6.2&&Math.abs(wcNaturalAngle(o.r.dir+(o.d<0?Math.PI:0)-inA))<.17;i++){
   const follow=wcNaturalRank(wcNaturalOptions(o.r,o.d,graph).filter(v=>v.key!==wcNaturalRoadId(q)&&!via.some(r=>r===v.key)),c,o.r);if(!follow.length)break;
   via.push(o.key);ahead+=o.r.L+o.gap;o=follow[0];
  }
  const outA=o.r.dir+(o.d<0?Math.PI:0),angle=Math.abs(wcNaturalAngle(outA-inA)),wantIn=angle<.12?1.8:Math.max(1.4,Math.min(5.8,q.w*.58)),wantOut=angle<.12?1.8:Math.max(1.4,Math.min(5.8,o.r.w*.58)),cut=Math.min(Math.max(0,q.L-s),q.L*.55,Math.max(.10,wantIn-ahead)),start=q.L-cut;
  let out=Math.min(o.r.L*.43,wantOut),exit=o;
  // Extend the exit through collinear short source pieces where needed for a proper tangent.
  for(let i=0,remain=wantOut;i<3&&exit.r.L<remain+1.6;i++){
   const follow=wcNaturalOptions(exit.r,exit.d,graph).filter(v=>v.key!==wcNaturalRoadId(q)&&!via.includes(v.key)&&Math.abs(v.angle)<.14);if(follow.length!==1)break;
   const next=follow[0];remain-=exit.r.L+next.gap;if(remain<.10)break;via.push(exit.key);exit=next;out=Math.min(exit.r.L*.43,remain);
  }
  const a=wcNaturalLane(q,dir,start),d=wcNaturalLane(exit.r,exit.d,out),dist=Math.hypot(d[0]-a[0],d[1]-a[1]);
  if(dist<.035)continue;const handle=Math.max(.035,dist*(angle>.6?.40:.33)),b=[a[0]+Math.sin(a[2])*handle,a[1]+Math.cos(a[2])*handle],cc=[d[0]-Math.sin(d[2])*handle,d[1]-Math.cos(d[2])*handle];
  const p={r:exit.r,dir:exit.d,start,out,ctrl:[a,b,cc,d],lengths:[0],turn:angle,inA,via};let prev=a,total=0,safe=true,curv=0;
  for(let i=1;i<=16;i++){const pos=wcNaturalCurve(p,i/16),seg=Math.hypot(pos[0]-prev[0],pos[1]-prev[1]),rot=Math.abs(wcNaturalAngle(pos[2]-prev[2]));total+=seg;p.lengths.push(total);prev=pos;curv=Math.max(curv,rot/Math.max(.03,seg));
   if(rot>1.0||i%4===0&&!geoCarClear(c,pos[0],pos[1],pos[2])){safe=false;break;}}
  if(!safe||total<.03)continue;p.total=total;p.limit=Math.max(.85,Math.min(12,Math.sqrt(2.4/Math.max(.014,curv)),.16/Math.max(.014,curv)/.05));return p;
 }
 return null;
}
function wcNaturalGrid(list){const grid=new Map();for(const o of list){const k=Math.floor(o.x/12)+','+Math.floor(o.z/12),a=grid.get(k)||[];a.push(o);grid.set(k,a);}return grid;}
function wcNaturalNeighbors(grid,c,range){const a=[],x0=Math.floor((c.x-range)/12),x1=Math.floor((c.x+range)/12),z0=Math.floor((c.z-range)/12),z1=Math.floor((c.z+range)/12);for(let x=x0;x<=x1;x++)for(let z=z0;z<=z1;z++)for(const o of grid.get(x+','+z)||[])if(o!==c)a.push(o);return a;}
function wcNaturalDesired(c,near,target){const fx=Math.sin(c.a),fz=Math.cos(c.a),v=Math.max(0,c.v||0),d=c.d||4.3;let wanted=target;
 for(const o of near){const dx=o.x-c.x,dz=o.z-c.z,front=fx*dx+fz*dz;
  if(front<=0||front>32)continue;
  const side=Math.abs(fz*dx-fx*dz),lane=side<((c.w||1.9)+(o.w||1.9))*.52+.32;
  // Neither lane following nor crossing priority can use a car outside
  // both unchanged lateral/front envelopes. Avoid its orientation trig.
  if(!lane&&!(side<12&&front<16))continue;
  const along=Math.cos(c.a-(o.a||0)),otherV=Math.max(0,o.v||0);
  if(lane&&(along>-.35||otherV<.2)){
   const gap=front-(d+(o.d||4.3))*.5;
   // Speed-adjusted bumper gap, not raw center radius or cars in opposite/parallel lanes.
   const ov=otherV*Math.max(0,along),headway=1.6+v*1.10;
   wanted=Math.min(wanted,Math.max(0,ov+(gap-headway)*.70),Math.sqrt(ov*ov+2*3.8*Math.max(0,gap-1.6)));
  }else if(Math.abs(along)<.8&&side<12&&front<16){
   // Predict crossing paths. Occupied junction has priority; equal arrival yields to right side.
   const vx=Math.sin(o.a||0),vz=Math.cos(o.a||0),den=fx*vz-fz*vx;
   if(Math.abs(den)>.35){const a=(dx*vz-dz*vx)/den,b=(dx*fz-dz*fx)/den;
    if(a>0&&a<14&&b>-(o.d||4.3)*.65&&b<otherV*2.8+3){const tA=a/Math.max(1,v),tB=Math.max(0,b)/Math.max(1,otherV),right=fz*dx-fx*dz>0;
     if(tA<3.0&&(b<3||tB+.48<tA||Math.abs(tA-tB)<.65&&right)&&Math.abs(tA-tB)<1.9)wanted=Math.min(wanted,Math.sqrt(2*3.0*Math.max(0,a-d*.70-1.6)));}}
  }
 }
 return wanted;
}
// Prior pose overlap only matters once the proposed pose exceeds the
// existing minimum contact threshold. Keep the same oriented contact test.
function wcNaturalContactWorsens(c,o,prev){
 if(!(Math.abs(c.x-o.x)<7&&Math.abs(c.z-o.z)<7))return false;
 const overlap=wcTrafficOverlap(c,o);
 if(!(overlap>.015))return false;
 return overlap>Math.max(.015,wcTrafficOverlap({...c,x:prev.x,z:prev.z,a:prev.a},o)+.0001);
}
function wcNaturalStep(c,dt,graph,grid){
 if(c.wcNaturalSeed==null)c.wcNaturalSeed=(Math.abs(Math.sin(c.x*2.147+c.z*.773))*1e5)%1;
 const q=c.wcRoute;if(!q||!Number.isFinite(c.wcS))return;let progress=c.wcDir>0?c.wcS:q.L-c.wcS;
 const prev={x:c.x,z:c.z,a:c.a,wcS:c.wcS,wcRoute:q,wcDir:c.wcDir,wcNaturalPlan:c.wcNaturalPlan,wcNaturalArc:c.wcNaturalArc,wcNaturalTurns:c.wcNaturalTurns,wcGround:c.wcGround};
 // Route changes only ahead, and preserve progress through the tangent-continuous curve.
 if(!c.wcNaturalPlan&&progress>=q.L-14&&(!c.wcNaturalRetry||c.wcNaturalRetry<=clock||c.wcNaturalGraph!==graph.revision)){
  c.wcNaturalPlan=wcNaturalPlan(c,graph);c.wcNaturalRetry=clock+.65;c.wcNaturalGraph=graph.revision;}
 // Preserve the tested full source body envelope for both originally spawned
 // source cars and ordinary vehicles joining from the existing bridge.
 if(q.sourceTraffic||c.wcNaturalPlan?.r?.sourceTraffic){if(!c.wcAirportSavedBody)c.wcAirportSavedBody=[c.w,c.d];c.w=Math.max(c.w||2.1,2.30);c.d=Math.max(c.d||4.3,4.36);}
 else if(c.wcAirportSavedBody){[c.w,c.d]=c.wcAirportSavedBody;c.wcAirportSavedBody=null;}
 const p=c.wcNaturalPlan,base=(q.w>=10?11.2:q.w>=7.5?9.5:7.8)*(.86+.24*c.wcNaturalSeed);
 // Start braking before a short piece ends, not only after entering the sharp turn.
 if(p&&p.preview===undefined){p.preview=null;if(p.r.L-p.out<18){const probe={...c,wcRoute:p.r,wcDir:p.dir,wcS:p.dir>0?p.out:p.r.L-p.out,wcNaturalTurns:(c.wcNaturalTurns||0)+1};p.preview=wcNaturalPlan(probe,graph);}}
 let desired=base;if(p){desired=Math.min(desired,c.wcNaturalArc!=null?p.limit:Math.sqrt(p.limit*p.limit+2*2.9*Math.max(0,p.start-progress)));if(p.preview){const dist=(c.wcNaturalArc!=null?Math.max(0,p.total-c.wcNaturalArc):Math.max(0,p.start-progress)+p.total)+Math.max(0,p.preview.start-p.out);desired=Math.min(desired,Math.sqrt(p.preview.limit*p.preview.limit+2*2.5*dist));}}
 else if(progress>q.L-14)desired=Math.min(desired,Math.sqrt(2*2.8*Math.max(0,q.L-progress-.35)));
 const near=wcNaturalNeighbors(grid,c,32),oldV=Math.max(0,c.v||0);desired=wcNaturalDesired(c,near,desired);
 const raw=Math.max(-5.4,Math.min(2.1,(desired-oldV)*1.8)),last=c.wcNaturalAccel||0,jerk=raw<-4.5?9:4.2;
 c.wcNaturalAccel=last+Math.max(-jerk*dt,Math.min(jerk*dt,raw-last));c.v=Math.max(0,Math.min(12.5,oldV+c.wcNaturalAccel*dt));if(desired<.04&&c.v<.07)c.v=0;
 let step=(oldV+c.v)*.5*dt;if(c.v<.002&&desired<.04)step=0;
 const lane=(r,d,s)=>{const pos=wcNaturalLane(r,d,s);c.x=pos[0];c.z=pos[1];c.a=pos[2];c.wcS=d>0?s:r.L-s;};
 if(p&&(c.wcNaturalArc!=null||progress+step>=p.start)){
  const startArc=c.wcNaturalArc??0,approach=c.wcNaturalArc==null?Math.max(0,p.start-progress):0;let arc=startArc+Math.max(0,step-approach),pos=wcNaturalCurveAt(p,Math.min(p.total,arc));
  // Emergency geometric bound for a newly visible very tight corner: advance less on the curve rather than rotate the body in place.
  const maxYaw=Math.max(.035,Math.min(.24,dt*3.4));if(Math.abs(wcNaturalAngle(pos[2]-prev.a))>maxYaw){let lo=startArc,hi=Math.min(p.total,arc);for(let i=0;i<8;i++){const m=(lo+hi)*.5,h=wcNaturalCurveAt(p,m)[2];if(Math.abs(wcNaturalAngle(h-prev.a))<=maxYaw)lo=m;else hi=m;}arc=lo;pos=wcNaturalCurveAt(p,arc);const actual=approach+Math.max(0,arc-startArc);c.v=Math.min(c.v,actual/Math.max(.001,dt));c.wcNaturalAccel=Math.min(0,c.wcNaturalAccel);}
  c.wcNaturalArc=arc;c.x=pos[0];c.z=pos[1];c.a=pos[2];c.wcS=c.wcDir>0?p.start:q.L-p.start;
  if(arc>=p.total){const extra=arc-p.total;c.wcRoute=p.r;c.wcDir=p.dir;lane(p.r,p.dir,Math.min(p.r.L,p.preview?p.preview.start:p.r.L,p.out+extra));c.wcNaturalArc=null;c.wcNaturalPlan=p.preview||null;c.wcNaturalRetry=0;c.wcNaturalTurns=(c.wcNaturalTurns||0)+1;}}
 else lane(q,c.wcDir,Math.min(p?p.start:Math.max(0,q.L-.06),progress+step));
 c.wcGround=wcAirportSourceTrafficGround(c);c.wcJoin=null;
 // Existing oriented footprint contact, only small neighboring grid, rollback progress with the pose.
 if(!geoCarClear(c,c.x,c.z,c.a)||near.some(o=>wcNaturalContactWorsens(c,o,prev))){
  Object.assign(c,prev);c.v=0;c.wcNaturalAccel=0;return;
 }
 // Direction and steering are now the tangent of actual traveled path; no rotation in place.
 const yaw=wcNaturalAngle(c.a-prev.a);if(Math.abs(yaw)<.5)c.wcSteer=Math.max(-.55,Math.min(.55,Math.atan2(2.68*yaw,Math.max(.08,Math.hypot(c.x-prev.x,c.z-prev.z)))));
}
