"""Keep player collision authority aligned with source meshes actually resident.
Planning/nav/AI still see structural rings so streaming does not change authoring.
"""
def apply(source):
 def one(a,b):
  nonlocal source
  if source.count(a)!=1:raise RuntimeError('visible contact anchor '+repr(a[:100])+': '+str(source.count(a)))
  source=source.replace(a,b,1)
 # Both the individual and batched genuine source furniture upload can establish
 # that a registered placement has a renderable mesh. Do not clear the flag when
 # the camera turns, or change the protected navigation/placement geometry.
 one(b'draw(model,a.x+ox,a.y+oy,a.z+oz,a.a||0,white,scale);',b'draw(model,a.x+ox,a.y+oy,a.z+oz,a.a||0,white,scale);a.wcContactVisible=true;')
 one(b'r={cell,key,mesh,bytes};cell.gpu.set(key,r);',b'r={cell,key,mesh,bytes};for(const [a] of items)a.wcContactVisible=true;cell.gpu.set(key,r);')
 # Mark only actual source furniture, not procedural fountain/planters or
 # other visible geometry. Exact same placement coordinates/kind link identity.
 old=b'wcTree:true};wcLocalGridInsert(t,f);'
 if source.count(old)==2:source=source.replace(old,b'wcTree:true,wcContactSource:["tree",x,z]};wcLocalGridInsert(t,f);')
 else:raise RuntimeError('street tree markers')
 one(b'wcLamp:true});',b'wcLamp:true,wcContactSource:referenceLamp?["lamp",x,z]:null});')
 one(b'wcPark:tag});',b'wcPark:tag,wcContactSource:({"street-bin":"bin","street-hydrant":"hydrant",bench:"bench",lamp:"lamp","transfer-bench":"bench"}[tag])?[({"street-bin":"bin","street-hydrant":"hydrant",bench:"bench",lamp:"lamp","transfer-bench":"bench"}[tag]),x,z]:null});')
 one(b'wcPark:\'tree\'});',b'wcPark:\'tree\',wcContactSource:["tree",x,z]});')
 one(b't.wcTreeOriginal=props.wcOriginal||[];props.wcOriginal=[];',b'''t.wcTreeOriginal=props.wcOriginal||[];props.wcOriginal=[];
 if(wcLocalNewCityActive()){
  const key=(kind,x,z)=>kind+':'+x+':'+z,placements=new Map(t.wcTreeOriginal.map(a=>[key(a.kind,a.x,a.z),a]));
  for(const f of new Set([...t.grid.values()].flat()))if(f.wcContactSource){const a=placements.get(key(...f.wcContactSource));if(a)f.wcContactPlacement=a;}
 }''')
 # Facility collision source tiles have independent asynchronous uploads. A
 # pending/failed mesh cannot act as a solid invisible wall for player motion.
 one(b'mesh.wcFacility=true;r.t.meshes.push(mesh);',b'mesh.wcFacility=true;r.t.meshes.push(mesh);if(r.t.wcContactFacilityStatus)r.t.wcContactFacilityStatus.ready=true;')
 one(b'wcFacilityWall:true});',b'wcFacilityWall:true,wcContactFacilityStatus:t.wcContactFacilityStatus||(t.wcContactFacilityStatus={ready:false})});')
 one(b'function wcGeoStaticPlayerCandidates(x,z,travel){',b'''function wcGeoColliderPresent(f){
 if(f.wcContactFacilityStatus)return !!f.wcContactFacilityStatus.ready;
 if(f.wcContactPlacement)return !!f.wcContactPlacement.wcContactVisible;
 // A cross-tile lot is duplicated for navigation, but only its center-owning
 // tile contains the visible facade. Until that tile is resident the duplicate
 // must not be a player wall. Preserve every loaded owner's solid footprint.
 if(f.owned===false&&Number.isFinite(f.lotId)&&!need(f.x,f.z))return false;
 return true;
}
function wcGeoStaticPlayerCandidates(x,z,travel){''')
 one(b'if(seen.has(f)||!f.b||!f.rings?.length||!(f.base<2||f.wcLamp||f.wcTree||f.wcPark||f.wcLuna||f.wcFacilityWall))continue;',b'if(seen.has(f)||!wcGeoColliderPresent(f)||!f.b||!f.rings?.length||!(f.base<2||f.wcLamp||f.wcTree||f.wcPark||f.wcLuna||f.wcFacilityWall))continue;')
 one(b'function wcGeoPlayerCarContacts(c,x,z,a){',b'function wcGeoPlayerCarContacts(c,x,z,a,liveOnly=false){')
 one(b'if(seen.has(f))continue;seen.add(f);if(f.base>=2||!f.rings?.length||!wcGeoBoxOverlap(b,f.b))continue;',b'if(seen.has(f))continue;seen.add(f);if((liveOnly&&!wcGeoColliderPresent(f))||f.base>=2||!f.rings?.length||!wcGeoBoxOverlap(b,f.b))continue;')
 one(b'const next=wcGeoPlayerCarContacts(c,x,z,a);if(!next.size)return true;\n const previous=wcGeoPlayerCarContacts(c,c.x,c.z,c.a);',b'const next=wcGeoPlayerCarContacts(c,x,z,a,true);if(!next.size)return true;\n const previous=wcGeoPlayerCarContacts(c,c.x,c.z,c.a,true);')
 one(b'return !wcGeoPlayerCarContacts(c,x,z,a).size;',b'return !wcGeoPlayerCarContacts(c,x,z,a,true).size;')
 # Walking should use same rendered vehicle readiness as player driving and
 # the exact source convex hull, not the broad legacy rectangle. A saved or
 # newly streamed overlap can move toward its exit on tiny continuous steps.
 one(b'if(!Number.isFinite(c.x)||!Number.isFinite(c.z)||!Number.isFinite(c.a)||!Number.isFinite(c.w)||!Number.isFinite(c.d)||c.w<=0||c.d<=0||Math.abs(c.v||0)>.7||c.airborne||(c.airY||0)>.5)return false;',b'if(!wcVehicleCollisionPresent(c)||!Number.isFinite(c.x)||!Number.isFinite(c.z)||!Number.isFinite(c.a)||!Number.isFinite(c.w)||!Number.isFinite(c.d)||c.w<=0||c.d<=0||Math.abs(c.v||0)>.7||c.airborne||(c.airY||0)>.5)return false;')
 a=b'''}).map(c=>({x:c.x,z:c.z,w:c.w/2,d:c.d/2,C:Math.cos(c.a),S:Math.sin(c.a)})):[];
 const separation=(c,x,z)=>{const X=x-c.x,Z=z-c.z,u=Math.abs(c.C*X-c.S*Z)-c.w,v=Math.abs(c.S*X+c.C*Z)-c.d;return Math.hypot(Math.max(0,u),Math.max(0,v))+Math.min(0,Math.max(u,v));};'''
 b=b'''}).map(c=>{const rings=[wcGeoPlayerHull(c,c.x,c.z,c.a)];return {rings,b:bbox(rings[0])};}):[];
 const separation=(c,x,z)=>wcGeoStaticPlayerSeparation(c,x,z);'''
 one(a,b)
 # A generic point gate rejected movement inside an already intersected ring,
 # defeating the existing capsule retreat. Use exact structural presence for
 # loaded bounds, then the continuous geometry pass for every player step.
 one(b'const canWalk=(x,z)=>geoClear(x,z)&&(!statics.length||wcGeoStaticPlayerPass(statics,player.x,player.z,x,z))&&!parked.some(c=>{',b'const canWalk=(x,z)=>(wcNewCity&&s>2.8?within(x,z)&&!!need(x,z)&&wcGeoStaticPlayerPass(statics,player.x,player.z,x,z):geoClear(x,z))&&!parked.some(c=>{')
 return source
