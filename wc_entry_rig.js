// Arm repair: reuse the ORIGINAL mesh, shoulder/elbow/wrist/hand joint hierarchy
// and vertex bone IDs. No approximate position-based vertex stretching.
function studioArmAngles(clip,phase,mode,amount,elapsed){
 const result={},q=phase*Math.PI*2,t=elapsed;
 for(const sg of [1,-1]){
   const sh=sg===1?2:5,el=sh+1,hand=sh+2,wr=sg===1?14:15;
   const set=(a,b,c,d)=>{result[sh]=a;result[el]=b;result[wr]=c||[0,0,0];result[hand]=d||[0,0,0];};
   const rest=()=>set([0,-sg*5,-sg*(63+2*Math.sin(t*2+sg))],[0,-sg*7,sg*7],[0,0,sg*3]);
   rest();
   if(mode==='stand'){
     if(!['idle','walk','run'].includes(clip))return null; // original baked action clips remain intact
     if(clip==='walk'||clip==='run'){
       const swing=Math.sin(q)*sg,amp=clip==='walk'?26:48;
       set([0,-sg*swing*amp,-sg*(61+5*Math.cos(q))],
           [0,-sg*(15+24*Math.max(0,swing)),sg*(10+7*Math.cos(q))],
           [0,sg*8*swing,sg*4]);
     }
   }else if(mode==='ambientWave'){
     if(sg===1){
       set([0,-12,-12],[0,-6,104+13*Math.sin(t*7)],
           [0,8*Math.sin(t*7),26*Math.sin(t*7)],[0,0,5*Math.sin(t*7)]);
     }
   }else if(mode==='ambientPhone'){
     if(sg===1){
       set([0,-8,-4],[0,-5,146+3*Math.sin(t*2.7)],
           [0,-13,-5]);
     }else{
       const h=Math.sin(t*3);
       set([0,8,-sg*56],[0,sg*-(12+10*h),sg*(12+10*h)]);
     }
   }else if(mode==='ambientChat'){
     const h=Math.sin(t*3.6+sg*.7),beat=Math.sin(t*5.2+sg*1.7);
     set([0,-sg*(34+12*h),-sg*(35+13*beat)],
         [0,-sg*(12+9*beat),sg*(66+24*h)],
         [0,sg*12*h,sg*15*beat]);
   }else if(mode==='wipe'){
     if(sg===1){
       const wipe=Math.sin(t*5.8);
       set([0,-24-8*wipe,6+7*wipe],[0,-18,130+12*wipe],[0,11*wipe,-15]);
     }
   }else if(mode==='ambientLook'){
     if(sg===1)set([0,-27,-25],[0,-18,106+12*Math.sin(t*2)],[0,0,-12]);
   }else if(mode==='swim'){
     const f=t*5+(sg===1?0:Math.PI);
     set([0,-sg*(65*Math.cos(f)),sg*(16+63*Math.sin(f))],
         [0,-sg*18,sg*(24+28*Math.max(0,Math.sin(f)))],[0,sg*8,0]);
   }else if(mode==='carDoor'||mode==='carClose'){
     if(sg===1)set([0,-72,-8],[0,-12,16],[0,0,5]);
   }else if(mode==='carPull'){
     set([0,-sg*(72-26*amount),-sg*(12+10*amount)],[0,-sg*12,sg*(18+42*amount)]);
   }else if(mode==='carStep'){
     set([0,-sg*(35+20*amount),-sg*(48-12*amount)],[0,-sg*15,sg*42]);
   }else if(mode==='carSeat'||mode==='carDriver'){
     set([0,-sg*67,-sg*15],[0,-sg*10,sg*40]);
   }else if(mode==='seat'||mode==='entry'){
     const a=mode==='seat'?1:amount;
     set([0,-sg*(5+48*a),-sg*(63-23*a)],[0,-sg*(7+22*a),sg*(7+65*a)]);
   }else if(mode==='action'){
     set([0,-sg*(20+25*amount),-sg*(55-32*amount)],[0,-sg*22,sg*(45+38*amount)]);
   }else if(mode==='land'){
     set([0,-sg*(10+40*amount),-sg*(63-22*amount)],[0,-sg*20,sg*(7+40*amount)]);
   }else return null; // jump and lying retain their original baked / whole-body motion
 }
 return result;
}
function applyArmPose(m,v,clip,phase,mode,amount,elapsed){
 const angles=studioArmAngles(clip,phase,mode,amount,elapsed);
 if(!angles||!m.originalJoints)return;
 const bones=m.originalJoints,read=i=>[v[i*10],v[i*10+1],v[i*10+2]],
 anchor=read(m.anchorStart),restAnchor=m.rest[m.anchorStart];
 const axes=[1,2,3].map(i=>norm(sub(read(m.anchorStart+i),anchor)));
 // Matrix columns: direction; exact affine hierarchy from the game rig.
 const mul=(a,b)=>[a[0][0]*b[0]+a[1][0]*b[1]+a[2][0]*b[2],a[0][1]*b[0]+a[1][1]*b[1]+a[2][1]*b[2],a[0][2]*b[0]+a[1][2]*b[1]+a[2][2]*b[2]];
 const rot=(v,r)=>{let [x,y,z]=v,[a,b,c]=r.map(k=>k*Math.PI/180),co=Math.cos(a),si=Math.sin(a);[y,z]=[y*co-z*si,y*si+z*co];co=Math.cos(b);si=Math.sin(b);[x,z]=[x*co+z*si,-x*si+z*co];co=Math.cos(c);si=Math.sin(c);return [x*co-y*si,x*si+y*co,z];};
 const matrices={},origins={};
 for(const chain of [[2,3,14,4],[5,6,15,7]]){
   for(let i=0;i<chain.length;i++){
     const j=chain[i],parent=chain[i-1],r=angles[j]||[0,0,0],
       parentAxes=i?matrices[parent]:axes,
       parentPos=i?origins[parent]:anchor,
       parentRest=i?bones[parent].o:restAnchor;
     const local=[[1,0,0],[0,1,0],[0,0,1]].map(a=>rot(a,r));
     matrices[j]=local.map(a=>mul(parentAxes,a));
     const d=mul(parentAxes,sub(bones[j].o,parentRest));
     origins[j]=parentPos.map((a,k)=>a+d[k]);
   }
 }
 // The entire bread segment, its end cap and wrist move together; normals rotate too.
 // Only the original arm-bone vertices are touched; face and body remain game-original.
 if(!m.armVertices){m.armVertices=[];for(let i=0;i<m.n;i++)if([2,3,4,5,6,7,14,15].includes(m.bones[i]))m.armVertices.push(i);}
 for(const i of m.armVertices){
   const b=m.bones[i],mat=matrices[b],org=origins[b],rr=m.rest[i],joint=bones[b].o,k=i*10,
     px=rr[0]-joint[0],py=rr[1]-joint[1],pz=rr[2]-joint[2],n=m.restNormals[i];
   for(let a=0;a<3;a++){
      v[k+a]=org[a]+mat[0][a]*px+mat[1][a]*py+mat[2][a]*pz;
      v[k+3+a]=mat[0][a]*n[0]+mat[1][a]*n[1]+mat[2][a]*n[2];
   }
 }
 m.armOrigins=origins; // also useful for positioning a hand prop and verifying poses
}

function applyCarLegs(m,v,mode,amount){
 if(!['carStep','carSeat','carClose','carDriver'].includes(mode))return;
 const sit=mode==='carStep'?clamp((amount-.45)/.55,0,1):1,
 step=mode==='carStep'?Math.sin(clamp(amount,0,1)*PI):0;
 const bones=m.originalJoints, matrices={},origins={};
 const rx=a=>[[1,0,0],[0,Math.cos(a),Math.sin(a)],[0,-Math.sin(a),Math.cos(a)]];
 const mul=(a,b)=>a[0].map((_,k)=>a[0][k]*b[0]+a[1][k]*b[1]+a[2][k]*b[2]);
 for(const [side,chain] of [[1,[8,9,16,10]],[-1,[11,12,17,13]]]){
   const lift=side===1?step:step*.35;
   const angles=[-1.47*sit-.85*lift,1.40*sit+1.25*lift,-.06*sit,-.07*lift];
   for(let j=0;j<chain.length;j++){
     let id=chain[j],prev=chain[j-1],r=rx(angles[j]),p=bones[id].o;
     if(!j){matrices[id]=r;origins[id]=p.slice();}
     else{matrices[id]=r.map(col=>mul(matrices[prev],col));let q=mul(matrices[prev],sub(p,bones[prev].o));origins[id]=q.map((v,k)=>v+origins[prev][k]);}
   }
 }
 for(let i=0;i<m.n;i++){const id=m.bones[i],mat=matrices[id];if(!mat)continue;const xyz=mul(mat,sub(m.rest[i],bones[id].o)),n=mul(mat,m.restNormals[i]),k=i*10;
    for(let d=0;d<3;d++){v[k+d]=origins[id][d]+xyz[d];v[k+d+3]=n[d];}
 }
}
