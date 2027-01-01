"""Late cabin presentation transforms; no vehicle driving physics changes."""
from pathlib import Path
JS=Path(__file__).with_suffix('.js').read_bytes()

def apply(source):
    def one(a,b):
        nonlocal source
        if isinstance(a,str):a=a.encode()
        if isinstance(b,str):b=b.encode()
        if source.count(a)!=1:raise RuntimeError('cabin motion anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one('function wcDrawCarOccupant(c){',JS+b'\nfunction wcDrawCarOccupant(c){')
    one('function drawCarDamage(o){wcDrawCarOccupant(o);let d=','function drawCarDamage(o){let d=')
    one('let m=vehicleEntry.models;draw(m.body,o.x,0,o.z,o.a,o.t);','let m=vehicleEntry.models;wcCabinRenderBody(o,0,0,0);draw(m.body,o.x,0,o.z,o.a,o.t);')
    one('draw(model,o.x,wcBodyY,o.z,o.a,o.cc93Wreck===2?','wcCabinRenderBody(o,wcBodyY,wcBodyPitch,wcBodyRoll);draw(model,o.x,wcBodyY,o.z,o.a,o.cc93Wreck===2?')
    one('if(c===car)geoDrawRiders(c,geoOwnVehicle);drawCarDamage(c);','drawCarDamage(c);')
    one('geoDrawOccupant(o,o,0);geoDrawRiders(o,o.vehicleId);window.coastCity63.drawWheels(o,()=>draw(wcMoreVehicleModel(o)||carModels[0],o.x,0,o.z,o.a,o.t||[.2,.65,.75]));','window.coastCity63.drawWheels(o,()=>{wcCabinRenderRemote(o);draw(wcMoreVehicleModel(o)||carModels[0],o.x,0,o.z,o.a,o.t||[.2,.65,.75]);});')
    # Geographic occupants live inside a later IIFE. Only forward the existing
    # local/remote drawing callbacks, and keep private seat state in that IIFE.
    one('function geoPeerInterpolation(o,dt){',"""window.wcV3RenderLocalGeoRiders=function(c){if(activated&&c===car)geoDrawRiders(c,geoOwnVehicle);};
window.wcV3RenderRemoteGeoCabin=function(c){if(activated&&c){geoDrawOccupant(c,c,0);geoDrawRiders(c,c.vehicleId);}};
function geoPeerInterpolation(o,dt){""")
    one("if(i>=2&&(key==='sport'||key==='hyper'))return false;","if(i>=2&&(key==='sport'||key==='hyper')){if(!wcCabinBadSeats.has(row)){wcCabinBadSeats.add(row);if(local)notice('Dieser Sportwagen hat nur zwei Sitze. Bitte aussteigen.');else console.warn('Legacy seat outside two-seat cabin',row.slot);}return true;}")
    one('if(!m)return false;\n const f=wcTrafficCabinFit(key,m,{i}),p=carLightPoint(c,f.x,f.z),state=', 'if(!m||!m.wcHumanV3)return true;\n const f=wcTrafficCabinFit(key,m,{i}),state=')
    one('try{WCHumanV3.render(m,row,state,[p.x,f.y+(c===car?(c.airY||0):0),p.z,c.a,f.size,0,0]);return true;}finally{bound=null;}', 'return wcCabinMotionSkin(m,row,c,f,state,key);')
    one('const f=wcTrafficCabinFit(key,m,seat),p=carLightPoint(c,f.x,f.z),t=performance.now()/1000;', 'const f=wcTrafficCabinFit(key,m,seat),t=performance.now()/1000;')
    one('try{WCHumanV3.render(m,seat,state,[p.x,f.y+(c.airY||0),p.z,c.a,f.size,0,0]);return true;}\n finally{bound=null;}', 'return wcCabinMotionSkin(m,seat,c,f,state,key);')
    # WCHumanV3 lives inside the character IIFE, not the outer renderer.
    # Keep it private; give the outer cabin presenter only the narrow draw bridge.
    one('window.wcV3DrawDriver=function(c,x,y,z,a,scale){','window.wcV3RenderCabin=function(m,row,state,pose){if(!m||!m.wcHumanV3)return false;try{WCHumanV3.render(m,row,state,pose);return true;}finally{bound=null;}};\nwindow.wcV3DrawDriver=function(c,x,y,z,a,scale){')
    # Ordinary non-geographic traffic uses the same fitted full transform.
    one('try{WCHumanV3.render(m,p,{time:performance.now()/1000,seated:true,driving:true},[x,y,z,a,[scale,scale,scale],0,0]);}\n finally{bound=null;}', 'const key=wcTrafficCabinKey(c),f=wcTrafficCabinFit(key,m,{i:0});return wcCabinMotionSkin(m,p,c,f,{time:performance.now()/1000,seated:true,driving:true,cabinFootLift:f.footLift},key);')
    # No replacement identity for the local or known network driver while exact model loads.
    one('if(c===car&&!c.wcDriverOut&&window.wcV3GeoActive?.()&&window.wcV3DrawGeoOccupant?.(c,player,0,true))return;', 'if(c===car&&!c.wcDriverOut&&window.wcV3DrawGeoOccupant?.(c,player,0,true))return;')
    # Existing static wheel in older untextured intermediate cabin variants.
    one('const X=.40,Y=h+.13,Z=.40,R=.17;\n for(let i=0;i<20;i++){let a=i*Math.PI/10,e=(i+1)*Math.PI/10,P=(t,r)=>[X+Math.cos(t)*r,Y+Math.sin(t)*r,Z-Math.sin(t)*.04];b.quad(P(a,R),P(e,R),P(e,R-.027),P(a,R-.027),trim);}\n b.box(X,Y,Z,.13,.055,.065,trim);b.box(X,Y,Z,.04,.25,.04,trim);','/* Wheel is a separate rotating cabin presentation mesh. */')
    one('b.box(0,.56,.43,1.24,.15,.24,carbon);b.ell(.30,.76,.42,.15,.15,.028,carbon,10,5);','b.box(0,.56,.43,1.24,.15,.24,carbon);')
    # Existing runtime bone palette retains all previous states; driver-specific overlay only.
    one(' function strideFor(speed,run){'," function wcCabinDriverHands(mat,m,targets){\n  const rig=modelPivots(m);\n  for(const [index,h,e,w] of [[0,6,7,8],[1,12,13,14]]){\n   const H=pivot(mat,h,rig[h]),E=pivot(mat,e,rig[e]),W=pivot(mat,w,rig[w]),o=w*16;\n   const source=m.handRest?.[w],pr=source&&source[3]>0?source.slice(0,3).map(v=>v/source[3]):[w===8?.5115:-.5115,.99985,.27425];\n   const p=[0,1,2].map(k=>mat[o+k]*pr[0]+mat[o+4+k]*pr[1]+mat[o+8+k]*pr[2]+mat[o+12+k]),off=vsub(p,W);\n   const upper=Math.hypot(...vsub(rig[e],rig[h])),lower=Math.hypot(...vsub(rig[w],rig[e])),oldFore=vsub(W,E),oldUpper=vsub(E,H);\n   let target=vsub(targets[index],off),N=E,T=W,nextFore=oldFore;\n   // Solve both arm segments and move the palm, not the whole torso or seat.\n   for(let i=0;i<20;i++){\n    const d0=vsub(target,H),d=clamp(Math.hypot(...d0),Math.abs(upper-lower)+.002,upper+lower-.002),u=unit3(d0);\n    T=vadd(H,vmul(u,d));const along=(upper*upper-lower*lower+d*d)/(2*d),bend=Math.sqrt(Math.max(0,upper*upper-along*along));\n    let out=vsub(oldUpper,vmul(u,oldUpper[0]*u[0]+oldUpper[1]*u[1]+oldUpper[2]*u[2]));if(Math.hypot(...out)<1e-4)out=vsub([0,-1,0],vmul(u,-u[1]));\n    N=vadd(H,vadd(vmul(u,along),vmul(unit3(out),bend)));nextFore=vsub(T,N);\n    const next=vsub(targets[index],rotateV(off,oldFore,nextFore)),error=vsub(next,target);if(Math.hypot(...error)<.00002)break;target=vadd(target,vmul(error,.55));\n   }\n   boneFit(mat,h,H,oldUpper,vsub(N,H),rig);boneFit(mat,e,N,oldFore,nextFore,rig);\n   boneFit(mat,w,T,oldFore,nextFore,rig);\n  }\n }\n function wcCabinSoleMin(m,mat,side){\n  let low=Infinity;const p=m.support;\n  // Cached source support samples are already grouped by skinned shoe cells.\n  for(let i=0;i<p.length;i+=11){if((p[i]>=0?1:-1)!==side)continue;let y=0;\n   for(let j=0;j<4;j++){const b=p[i+3+j],w=p[i+7+j];y+=w*(mat[b+1]*p[i]+mat[b+5]*p[i+1]+mat[b+9]*p[i+2]+mat[b+13]);}\n   low=Math.min(low,y);\n  }return low;\n }\n function wcCabinFootContact(mat,m,floor,forward=null,lateral=null,exact=false){\n  const rig=modelPivots(m);\n  for(const [side,h,k,f] of [[1,9,10,11],[-1,15,16,17]]){\n   const driving=Number.isFinite(forward);if(driving){const p=pivot(mat,f,rig[f]),o=f*16;for(let a=0;a<3;a++)for(let b=0;b<3;b++)mat[o+a*4+b]=a===b?1:0;setPivot(mat,f,p,rig);}\n   for(let pass=0;pass<(driving?4:3);pass++){\n    const low=wcCabinSoleMin(m,mat,side),rise=floor-low;if(!Number.isFinite(rise)||(pass>0&&(driving?Math.abs(rise):rise)<.002))break;\n    const H=pivot(mat,h,rig[h]),K=pivot(mat,k,rig[k]),F=pivot(mat,f,rig[f]),l1=Math.hypot(...vsub(rig[k],rig[h])),l2=Math.hypot(...vsub(rig[f],rig[k]));\n    const target=[pass===0&&driving&&Number.isFinite(lateral)?clamp(F[0],-lateral,lateral):F[0],F[1]+(driving?rise+.003:(rise>=.002?rise+.003:0)),pass===0&&driving?(exact?forward:Math.max(F[2],forward)):F[2]],delta=vsub(target,H),d=clamp(Math.hypot(...delta),Math.abs(l1-l2)+.002,l1+l2-.002),u=unit3(delta),T=vadd(H,vmul(u,d));\n    const along=(l1*l1-l2*l2+d*d)/(2*d),bend=Math.sqrt(Math.max(0,l1*l1-along*along)),old=vsub(K,H);let n=vsub(old,vmul(u,dot3(old,u)));if(Math.hypot(...n)<.001)n=vsub([0,0,1],vmul(u,u[2]));\n    const N=vadd(H,vadd(vmul(u,along),vmul(unit3(n),bend)));\n    boneFit(mat,h,H,old,vsub(N,H),rig);boneFit(mat,k,N,vsub(F,K),vsub(T,N),rig);setPivot(mat,f,T,rig);\n   }\n  }\n }\n function strideFor(speed,run){")
    one('gl.uniformMatrix4fv(g.bones,false,cabinMat);','if(Number.isFinite(s.cabinFloor)){wcCabinBones.set(st.mat);cabinMat=wcCabinBones;wcCabinFootContact(cabinMat,m,s.cabinFloor,s.driving?s.cabinFootForward:null,s.driving?s.cabinFootLateral:null,!!s.cabinFootExact);}if(s.driving&&s.cabinSteering?.length===2){if(cabinMat===st.mat){wcCabinBones.set(st.mat);cabinMat=wcCabinBones;}wcCabinDriverHands(cabinMat,m,s.cabinSteering);}gl.uniformMatrix4fv(g.bones,false,cabinMat);')
    # Separate steering-only finger articulation; other grip values retain the exact prior shader.
    one("float curl=wcHumanGrip*handW*smoothstep(.035,.085,length(p-palm));\n restP=mix(p,palm+(p-palm)*.68,curl*.65);", """if(wcHumanGrip>1.5){
 vec3 axis=normalize(vec3(sign(p.x)*.04,-.079,.096));
 vec3 inward=normalize(vec3(-sign(p.x)*.89,-.40,0.));
 float reach=max(0.,dot(p-palm,axis)-.012);
 float angle=1.35*clamp(reach/.067,0.,1.);
 float curved=angle>.001?reach*sin(angle)/angle:reach;
 float fold=angle>.001?reach*(1.-cos(angle))/angle:0.;
 restP=p+handW*(axis*(curved-reach)+inward*fold);
 }else{
 float curl=wcHumanGrip*handW*smoothstep(.035,.085,length(p-palm));
 restP=mix(p,palm+(p-palm)*.68,curl*.65);
 }""")
    one('gl.uniform1f(g.grip,m.grip);','gl.uniform1f(g.grip,s.driving&&s.cabinSteering?.length===2?2:m.grip);')
    # Only ordinary driving hand skin is kept out of the solid round rim. No
    # changes to the existing bones, non-driving motions or other scene meshes.
    one('uniform float wcHumanOn,wcHumanGrip;','uniform float wcHumanOn,wcHumanGrip;uniform vec4 wcSteerWheel;uniform vec2 wcSteerRim;')
    one("grip:loc('wcHumanGrip'),","grip:loc('wcHumanGrip'),steerWheel:loc('wcSteerWheel'),steerRim:loc('wcSteerRim'),")
    one('gl.uniform1f(g.grip,s.driving&&s.cabinSteering?.length===2?2:m.grip);','const steerGrip=Boolean(s.driving&&s.cabinWheel&&s.cabinSteering?.length===2);gl.uniform1f(g.grip,steerGrip?2:m.grip);if(steerGrip){const w=s.cabinWheel;gl.uniform4f(g.steerWheel,...w.center,w.major);gl.uniform2f(g.steerRim,w.tube,w.tilt);}')
    one('vec3 q=rz(rx((h*vec4(restP,1.)).xyz*scale,bend.x),bend.y);',"""vec3 bodyP=(h*vec4(restP,1.)).xyz*scale;
 if(wcHumanGrip>1.5&&handW>.001){
  vec3 z=rx(bodyP-wcSteerWheel.xyz,-wcSteerRim.y);
  float rxy=length(z.xy);
  if(rxy>.0001){
   vec3 rr=vec3(z.xy/rxy,0.),center=rr*wcSteerWheel.w;
   vec2 delta=vec2(rxy-wcSteerWheel.w,z.z);float d=length(delta);
   if(d<wcSteerRim.x+.003){
    vec2 safe=(d>.00001?delta/d:vec2(1.,0.))*(wcSteerRim.x+.003);
    bodyP=rx(center+rr*safe.x+vec3(0.,0.,safe.y),wcSteerRim.y)+wcSteerWheel.xyz;
   }
  }
 }
 vec3 q=rz(rx(bodyP,bend.x),bend.y);""")
    return source

def apply_backend(source):
    old="    taken={p['seatIndex'] for p in MIAMI_PLAYERS.values() if p['vehicleId']==vehicle_id}\n    idx=next((i for i in (1,2,3) if i not in taken),None)\n    if idx is None:return 409,{'error':'Auto voll (4/4).'}"
    new="    taken={p['seatIndex'] for p in MIAMI_PLAYERS.values() if p['vehicleId']==vehicle_id}\n    capacity=2 if driver.get('carModel') in ('sport','hyper') else 4\n    idx=next((i for i in range(1,capacity) if i not in taken),None)\n    if idx is None:return 409,{'error':f'Auto voll ({capacity}/{capacity}).'}"
    if source.count(old)!=1:raise RuntimeError('cabin capacity anchor')
    return source.replace(old,new,1)
