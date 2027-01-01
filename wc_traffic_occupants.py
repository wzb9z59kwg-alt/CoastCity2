"""Late geographic cabin occupants patch; existing player/network seat mechanics untouched."""
from pathlib import Path

def apply(source):
    def rep(old,new):
        nonlocal source
        if source.count(old)!=1:raise RuntimeError('traffic cabin anchor '+repr(old[:110])+': '+str(source.count(old)))
        source=source.replace(old,new,1)
    rep(b'function wcDrawCarOccupant(c){\n',Path(__file__).with_name('wc_traffic_occupants.js').read_bytes()+b'\nfunction wcDrawCarOccupant(c){\n if(wcTrafficDrawCabin(c))return;\n')
    rep(b'window.wcV3DrawRagdoll=function(p){',b'''window.wcV3DrawCabinOccupant=function(c,seat,key,near){
 const m=wcNPCModel(seat,near);if(!m)return false;
 const f=wcTrafficCabinFit(key,m,seat),p=carLightPoint(c,f.x,f.z),t=performance.now()/1000;
 // A real car-entry seated resting pose (frame 0), not the restaurant chair gesture; no hand on an imaginary wheel for passengers.
 const state={time:t,seated:true,driving:f.driver,cabinFootLift:f.footLift};if(!f.driver){state.carPose='carSeat';state.action=0;}
 try{WCHumanV3.render(m,seat,state,[p.x,f.y+(c.airY||0),p.z,c.a,f.size,0,0]);return true;}
 finally{bound=null;}
};
window.wcV3DrawRagdoll=function(p){''')
    # Preserve the real pelvis/cushion contact while folding lower legs into the fitted footwell.
    # Never mutate the persistent blended actor pose; one reused scratch avoids per-seat allocation.
    rep(b'function render(m,p,s,where){',b'const wcCabinBones=new Float32Array(288);\n function render(m,p,s,where){')
    rep(b'gl.uniformMatrix4fv(g.bones,false,st.mat);',b"""let cabinMat=st.mat;if(s.cabinFootLift>0){wcCabinBones.set(st.mat);const lift=Math.min(.52,s.cabinFootLift);for(const j of [9,15])wcCabinBones[j*16+13]+=lift*.22;for(const j of [10,11,16,17])wcCabinBones[j*16+13]+=lift;cabinMat=wcCabinBones;}gl.uniformMatrix4fv(g.bones,false,cabinMat);""")
    # Compact source vehicle cabin matches near/mid seat placement; distant bodies never switch back to prefit tall seat boxes.
    rep(b"const seat=key==='van'||key==='suv'?.72:.51;\n  for(const x of [-.35,.35]){b.box(x,seat,-.05,.46,.12,.43,[.15,.16,.17]);b.box(x,seat+.16,-.28,.45,.32,.11,[.15,.16,.17]);}",b"""const f=wcTrafficCabins[key]||wcTrafficCabins.sedan,rows=key==='sport'||key==='hyper'?[0]:[0,1];
  for(const row of rows)for(const x of [-f[0],f[0]]){const z=f[row?2:1]+(key==='black'&&row&&x<0?.05:key==='luxury'&&!row&&x<0?-.10:0),pad=f[row?4:3];b.box(x,pad-.12,z,.47,.12,.43,[.15,.16,.17]);b.box(x,pad+.035,z-.21,.45,.32,.11,[.15,.16,.17]);}""")
    return source
