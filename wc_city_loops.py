"""One thousand virtual New City resident identities on source-certified closed circuits."""
from pathlib import Path
def apply(source):
 def one(a,b):
  nonlocal source
  if source.count(a)!=1:raise RuntimeError('city loop anchor '+repr(a[:100])+': '+str(source.count(a)))
  source=source.replace(a,b,1)
 anchor=b'function wcGeoTick(dt,p){'
 root=Path(__file__).parent
 one(anchor,root.joinpath('wc_city_loop_data.js').read_bytes()+b'\n'+root.joinpath('wc_city_loop_runtime.js').read_bytes()+b'\n'+anchor)
 one(b'const v=lifeFor(t);if(newCity)wcNaturalGroups.push(v.routeSegments||v.segments);',b'const v=lifeFor(t);if(newCity){wcCityLoopRefresh(t,v,p,pedRange);wcNaturalGroups.push(v.routeSegments||v.segments);}')
 one(b'if(!handled)WCLivingNPC.routeStep(q,dt,identity.pace,(x,z)=>geoClear(x,z)&&!wetAt(x,z));',b'if(!handled&&!wcCityLoopStep(q,dt,(x,z)=>geoClear(x,z)&&!wetAt(x,z)))WCLivingNPC.routeStep(q,dt,identity.pace,(x,z)=>geoClear(x,z)&&!wetAt(x,z));')
 return source
