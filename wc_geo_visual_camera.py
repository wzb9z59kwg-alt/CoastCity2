"""Local visual camera adapter for the geographic full-edition renderer only."""
from pathlib import Path
JS=Path(__file__).with_suffix('.js').read_bytes()

def apply(source):
    if b'wcFamilyEdition' in source:raise RuntimeError('Visual shoulder adapter must not be added to family mode')
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('Visual camera anchor '+repr(a[:90])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    hook=b'''\nconst wcGeoPresentation=WCGeoVisualCamera.controller();let wcGeoPresentationLast=null;
function wcGeoPresentationFrame(base){
 const scope=activated&&!roomAt&&scene==='play'&&!car&&!geoRideDriver()&&!vehicleEntry&&!geoSwim(player)&&!window.wcFamilyEdition;
 if(!scope){wcGeoPresentation.update(base,null,0,false,performance.now(),()=>false,false);wcGeoPresentationLast=null;return base;}
 const ground=heightAt(player.x,player.z),p={actor:player,region:regionIndex,x:player.x,z:player.z,ground,jump};
 // Query locally indexed source colliders once; missing geometry fails closed.
 // This is a camera-only clearance callback, never used for player or vehicles.
 let rows=null;
 function clear(x,y,z){
  if(!within(x,z)||!need(x,z)||!Number.isFinite(y)||y<heightAt(x,z)+.24)return false;
  if(rows===null)rows=wcGeoStaticPlayerCandidates(player.x,player.z,5.25);
  for(const f of rows){const b=f.b;if(!b||x<b[0]-.16||x>b[2]+.16||z<b[1]-.16||z>b[3]+.16)continue;
   if(Number.isFinite(f.h)&&y>heightAt(x,z)+(Number(f.base)||0)+f.h+.18)continue;
   if(wcGeoStaticPlayerSeparation(f,x,z)<.16)return false;
  }
  return true;
 }
 const frame=wcGeoPresentation.update(base,p,yaw,!!aim,performance.now(),clear,true);
 wcGeoPresentationLast={blend:frame.blend,eye:frame.view.e.slice(),baseEye:base.e.slice(),fov:frame.view.fov,baseFov:base.fov,safe:frame.blend===0||clear(...frame.view.e)};
 return frame.view;
}
window.wcGeoPresentationSnapshot=()=>wcGeoPresentationLast?{...wcGeoPresentationLast,eye:wcGeoPresentationLast.eye.slice(),baseEye:wcGeoPresentationLast.baseEye.slice()}:null;
'''
    # The geographic closure owns actual source collision queries. This adapter
    # is only applied at the render site, never on camera() itself.
    anchor=b'const oldCamera=camera;camera=function(){if(!activated||roomAt)return oldCamera();'
    one(anchor,JS+hook+anchor)
    one(b'const c=camera();wcOriginalEye=c.e;const p=car||player,light=realDay(worldClock(),rainMode)',b'const c=wcGeoPresentationFrame(camera());wcOriginalEye=c.e;const p=car||player,light=realDay(worldClock(),rainMode)')
    return source
