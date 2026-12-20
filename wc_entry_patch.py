"""Wurst City: local, fail-closed eye/vehicle entry animation patches.
No network, persistence, economy, NPC health or multiplayer authority changes.
"""
from pathlib import Path
from eye_fix import fix_eyes

def one(s,a,b):
    if s.count(a)!=1:
        raise ValueError(f'entry patch requires exactly one anchor: {a[:90]!r}, found {s.count(a)}')
    return s.replace(a,b,1)

def span(s,start,end,new):
    if s.count(start)!=1: raise ValueError(f'entry patch start missing/ambiguous: {start}')
    lo=s.index(start);hi=s.index(end,lo)
    return s[:lo]+new+s[hi:]

def apply(html, *, occupied=True):
    s=html.decode('utf-8')
    # Both modes share the genuine Jannick eye correction.
    lo=s.index('function makeJannick(){');hi=s.index('let jannick=null;',lo)
    rig=fix_eyes(s[lo:hi])
    if not occupied: return (s[:lo]+rig+s[hi:]).encode('utf-8')
    rig=one(rig,'wcLiving:true,faceStart,faceEnd,anchorStart','wcLiving:true,faceStart,faceEnd,anchorStart,rest:pos,restNormals:nor,originalJoints:joints')
    rig+=Path(__file__).with_name('wc_entry_rig.js').read_text()+'\n'
    s=s[:lo]+rig+s[hi:]
    # This applies to locally controlled parked cars and simulated traffic NPCs only.
    s=one(s,"if(c){if(c.mode==='traffic'){beginVehicleEntry(c);return;}finishVehicleEntry(c);}", "if(c){if(['traffic','park'].includes(c.mode)){beginVehicleEntry(c);return;}finishVehicleEntry(c);}")
    runtime=Path(__file__).with_name('wc_entry_runtime.js').read_text()+'\n'
    s=span(s,'function beginVehicleEntry(c)','function driverReact(p,dt)',runtime)
    s=span(s,'if(vehicleEntry&&(p===player||p===vehicleEntry.driver)){','\n let armed=p===player?', '''if(vehicleEntry&&(p===player||p===vehicleEntry.driver)){
 let e=vehicleEntry;
 if(p===player){
   if(e.pPose==='walk'){draw(model,p.x,0,p.z,p.a,white,bodyScale,0,[e.t*12,0,0,.65],[0,0,0,0],0,face);}
   else{let k=e.pAction||0;draw(model,p.x,e.pY||0,p.z,p.a,white,bodyScale,0,[0,0,0,2],[0,0,1.05,.75*k],0,face);}
 }else if(e.dWalk){draw(model,p.x,0,p.z,p.a,white,bodyScale,0,[p.phase||0,0,0,.65],[0,0,0,0],0,face);}
 else{let k=e.dSit||0;draw(model,p.x,e.dY||0,p.z,p.a,white,bodyScale,0,[0,0,0,k>.05?2:0],[.65*k,.95*k,.55,.42],0,face);}
 return;}
''')
    s=one(s,"if(vehicleEntry?.driver&&!people.includes(vehicleEntry.driver)&&vehicleEntry.t>=vehicleEntry.walkTime+.25)","if(vehicleEntry?.driver&&!people.includes(vehicleEntry.driver))")
    old="else if(own&&vehicleEntry){if(vehicleEntry.t<vehicleEntry.walkTime){clip='walk';phase=vehicleEntry.t*1.6;}else{poseMode='entry';action=clamp((vehicleEntry.t-vehicleEntry.walkTime)/1.5,0,1);}}"
    # The game’s imported mesh needs these poses before the generic character modes.
    s=one(s,old,"")
    first="if(mode< -2.5){poseMode='lie';action=face?.[0]||0;}"
    new="""if(own&&vehicleEntry){const e=vehicleEntry;if(e.pPose==='walk'){clip='walk';phase=e.t*1.6;}else{clip='idle';phase=0;poseMode=e.pPose;action=e.pAction||0;}}
  else if(mode< -2.5){poseMode='lie';action=face?.[0]||0;}"""
    s=one(s,first,new)
    # Cache must include animation time, as arm and leg geometry is articulated live.
    s=one(s,"+(m.wcLiving?':'+wobble.join(','):'');","+(m.wcLiving?':'+wobble.join(','):'')+(poseMode.startsWith('car')?':'+Math.round(clock*30):'');")
    s=one(s,"gl.bufferSubData(gl.ARRAY_BUFFER,0,v);m.frame=k;","if(m.wcLiving&&poseMode.startsWith('car')){applyArmPose(m,v,clip,phase,poseMode,action,clock);applyCarLegs(m,v,poseMode,action);}gl.bufferSubData(gl.ARRAY_BUFFER,0,v);m.frame=k;")
    return s.encode('utf-8')
