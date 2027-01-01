"""Main-only civilian reaction consumer for existing delivered game events."""
from pathlib import Path

def apply(source):
 def one(a,b):
  nonlocal source
  if source.count(a)!=1:raise RuntimeError('NPC reaction anchor '+repr(a[:100])+': '+str(source.count(a)))
  source=source.replace(a,b,1)
 root=Path(__file__).parent
 one(b'function ccPanic(p,source,kind,delay=0){',root.joinpath('wc_npc_reaction.js').read_bytes()+b'\nfunction ccPanic(p,source,kind,delay=0){')
 one(b'p.fleeUntil=Math.max(p.fleeUntil||0,p.ccPanicUntil);',b'p.fleeUntil=Math.max(p.fleeUntil||0,p.ccPanicUntil);wcNpcReactionNotice(p,source,kind);')
 one(b"function ccShotPanic(){if(roomAt)return;wcV2Emit('GUNSHOT',player,'jannick');cc91Shot();",b"function ccShotPanic(){if(roomAt)return;wcV2Emit('GUNSHOT',player,'jannick');cc91Shot();window.wcGeoNpcShotEvent?.();")
 one(b'function ccPanicMove(p,dt){',b'function ccPanicMove(p,dt){if(wcNpcReactionClassicStep(p,dt))return true;')
 one(b'p.motion.legStumble=lower;}\n}\nfunction shoot(){',b'p.motion.legStumble=lower;}\n wcNpcReactionHit(p);\n}\nfunction shoot(){')
 one(b'function wcGeoTick(dt,p){',root.joinpath('wc_geo_npc_reaction.js').read_bytes()+b'\nfunction wcGeoTick(dt,p){')
 one(b'const wcV2Frame=wcV2GeoWorld(ped,geoClear,wetAt),wcV2Authority=cc91Sim();',b'const wcV2Frame=wcV2GeoWorld(ped,geoClear,wetAt),wcV2Authority=cc91Sim();wcGeoNpcSense(ped,wcV2Frame);')
 one(b'if(q.dead||q.hp<=0)continue;\n  if(q.stun>0){q.stun=Math.max(0,q.stun-dt);q.wcV3GeoSpeed=0;continue;}',b'if(wcGeoNpcHitPose(q,dt))continue;\n  if(q.dead||q.hp<=0)continue;\n  if(q.stun>0){q.stun=Math.max(0,q.stun-dt);q.wcV3GeoSpeed=0;continue;}')
 one(b'const handled=wcAirportExteriorStep(q,dt,identity.pace)||(wcV2Authority&&wcNpcV2.step(q,dt,wcV2Frame));',b'const handled=(wcV2Authority&&wcGeoNpcEscape(q,dt,wcV2Frame))||wcAirportExteriorStep(q,dt,identity.pace)||(wcV2Authority&&wcNpcV2.step(q,dt,wcV2Frame));')
 one(b'try{WCHumanV3.render(m,p,state,[x,y,z,a,size,tilt,roll]);}',b'wcNpcReactionPresentation(p,state);\n try{WCHumanV3.render(m,p,state,[x,y,z,a,size,tilt,roll]);}')
 return source
