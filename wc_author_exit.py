"""Use the existing authored source exit pose, with a timed safe exit state."""
from pathlib import Path
JS=Path(__file__).with_suffix('.js').read_bytes()
def apply(source):
 def one(a,b):
  nonlocal source
  if isinstance(a,str):a=a.encode()
  if isinstance(b,str):b=b.encode()
  if source.count(a)!=1:raise RuntimeError('source exit anchor '+repr(a[:100])+': '+str(source.count(a)))
  source=source.replace(a,b)
 one('function wcCabinRenderBody(c,lift,pitch,roll){',JS+b'\nfunction wcCabinRenderBody(c,lift,pitch,roll){')
 # Real fixed-step gameplay clock, not a frame count or setTimeout.
 one('while(acc>=1/30){physics(1/30);releaseTick(1/30);acc-=1/30}',
     'while(acc>=1/30){wcAuthorExitTick(1/30);physics(1/30);releaseTick(1/30);acc-=1/30}')
 one('function action(){if(!active())return;', 'function action(){if(wcAuthorExitState)return;if(!active())return;')
 # Classic roads use the existing safe-point test, left driver side first.
 one("let c=car;for(let s of [-1,1]){let x=c.x+Math.cos(c.a)*s*2,z=c.z-Math.sin(c.a)*s*2;if(clearWalk(x,z)){player.x=x;player.z=z;player.a=c.a;car=null;c.mode='park';c.v=0;stopRadio();resetInput();friendTransition();return}}",
     "let c=car;for(let s of [1,-1]){let x=c.x+Math.cos(c.a)*s*2,z=c.z-Math.sin(c.a)*s*2;if(clearWalk(x,z)){if(wcAuthorExitStart(c,{x,z},()=>{stopRadio();resetInput();friendTransition();},p=>clearWalk(p.x,p.z)))return;}}")
 # Geographic safe exit point stays inside that IIFE, without leaking private state.
 one("function exit(c,env){if(!finite(c?.x)||!finite(c?.z))return null;",
     "function exit(c,env){if(!finite(c?.x)||!finite(c?.z))return null;")
 one("const f=Math.min(.55,(s.front-s.back)*.16);for(const side of [-1,1]){",
     "const f=Math.min(.55,(s.front-s.back)*.16);for(const side of [1,-1]){")
 one("action=function(){if(!activated||roomAt)return oldActionGeo();if(!active()||geoSeatBusy)return;",
     "action=function(){if(wcAuthorExitState)return;if(!activated||roomAt)return oldActionGeo();if(!active()||geoSeatBusy)return;")
 one("player.a=car.a;car.v=0;car.mode='park';car=null;geoFlight=false;}else{if(wcNewCity){",
     "const c=car,target={x:player.x,z:player.z,deltaY:heightAt(player.x,player.z)-heightAt(c.x,c.z)};if(wcAuthorExitStart(c,target,()=>{geoFlight=false;resetInput();},p=>{const env=wcGeoVehicleAccessEnv();return geoDry(p.x,p.z)&&!env.vehicles.some(v=>WCGeoVehicleAccess.overlap(p,v,env));}))return;player.x=c.x;player.z=c.z;return;}else{if(wcNewCity){")
 one("if(!m||!m.wcHumanV3)return true;\n const f=wcTrafficCabinFit(key,m,{i}),state=",
     "if(!m||!m.wcHumanV3)return true;if(local&&i===0&&wcAuthorExitState?.c===c)return wcAuthorExitSkin(m,row,c);\n const f=wcTrafficCabinFit(key,m,{i}),state=")
 # Prevent the old bridge from restarting carExit after the actual transition.
 one("if(st.car&&!inCar)st.exit=now;",
     "if(st.car&&!inCar)st.exit=now;")
 return source
