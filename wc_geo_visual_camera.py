"""Geographic visual camera and crosshair-aligned shot view for the full edition."""
from pathlib import Path
JS=Path(__file__).with_suffix('.js').read_bytes()

def apply(source):
    if b'wcFamilyEdition' in source:raise RuntimeError('Visual shoulder adapter must not be added to family mode')
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('Visual camera anchor '+repr(a[:90])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    hook=b'''\nconst wcGeoPresentation=WCGeoVisualCamera.controller();let wcGeoPresentationLast=null,wcGeoShotView=null;
function wcGeoPresentationScope(){
 return activated&&!roomAt&&scene==='play'&&!car&&!geoRideDriver()&&!vehicleEntry&&!geoSwim(player)&&!window.wcFamilyEdition;
}
// The crosshair belongs to the last rendered view, not the unshifted gameplay camera.
// A context change invalidates cached presentation data rather than aiming from an old scene.
window.wcGeoShotCamera=()=>{
 const q=wcGeoShotView;
 if(!q||!wcGeoPresentationScope()||q.actor!==player||q.region!==regionIndex||Math.hypot(player.x-q.x,player.z-q.z)>9)return null;
 return q.view;
};
function wcGeoPresentationFrame(base){
 const scope=wcGeoPresentationScope();
 if(!scope){wcGeoPresentation.update(base,null,0,false,performance.now(),()=>false,false);wcGeoPresentationLast=null;wcGeoShotView=null;return base;}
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
 // Keep an independent copy of the exact view passed to the renderer. Calling
 // the smoothing controller again from a shot would advance its transition twice.
 wcGeoShotView={actor:player,region:regionIndex,x:player.x,z:player.z,view:{...frame.view,e:frame.view.e.slice(),t:frame.view.t.slice()}};
 return frame.view;
}
window.wcGeoPresentationSnapshot=()=>wcGeoPresentationLast?{...wcGeoPresentationLast,eye:wcGeoPresentationLast.eye.slice(),baseEye:wcGeoPresentationLast.baseEye.slice()}:null;
'''
    # The geographic closure owns actual source collision queries. This adapter
    # stays render-only; only existing shot ray call sites share its presented view.
    anchor=b'const oldCamera=camera;camera=function(){if(!activated||roomAt)return oldCamera();'
    one(anchor,JS+hook+anchor)
    one(b'const c=camera();wcOriginalEye=c.e;const p=car||player,light=realDay(worldClock(),rainMode)',b'const c=wcGeoPresentationFrame(camera());wcOriginalEye=c.e;const p=car||player,light=realDay(worldClock(),rainMode)')
    # Ordinary local, online, and both generations of vehicle/prop ray queries
    # use the same camera projection. Keep the existing hit ranges, cooldowns,
    # input guards, collision and damage logic; do not override camera() globally.
    ray=b'cam=camera(),f=norm(sub(cam.t,cam.e)),r=norm(cross(f,[0,1,0])),u=cross(r,f),dir=norm(f.map((v,i)=>v+u[i]*cam.off*Math.tan(cam.fov*PI/360)))'
    shot_ray=ray.replace(b'cam=camera()',b'cam=window.wcGeoShotCamera?.()||camera()',1)
    if source.count(ray)!=4:raise RuntimeError('Crosshair ray anchors: '+str(source.count(ray)))
    source=source.replace(ray,shot_ray)
    return source
