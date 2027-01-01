"""Safe camera geometry for both Classic and streamed source-city views."""
from pathlib import Path
JS=Path(__file__).with_suffix('.js').read_bytes()+b'\n'
CLASSIC=b'''
const wcClassicWallCam=WCCameraWalls.controller();
let wcClassicWallActor=null,wcClassicWallRoom=null,wcClassicWallMode=-1,wcClassicWallRegion=-1;
function wcClassicWallCamera(base){
 if(scene!=='play'||!base?.e||!base?.t){wcClassicWallCam.reset();return base;}
 const p=vehicleEntry?.c||actor(),mode=window.wcCameraMode?.()||0;
 if(!p||!Number.isFinite(p.x)||!Number.isFinite(p.z))return base;
 if(p!==wcClassicWallActor||roomAt!==wcClassicWallRoom||mode!==wcClassicWallMode||regionIndex!==wcClassicWallRegion)wcClassicWallCam.reset();
 wcClassicWallActor=p;wcClassicWallRoom=roomAt;wcClassicWallMode=mode;wcClassicWallRegion=regionIndex;
 const first=mode===3,nearTarget=Math.hypot(base.t[0]-p.x,base.t[2]-p.z)<1.5;
 const h=first?base.e[1]:nearTarget?base.t[1]:(car?1.23+(car.airY||0):1.43+jump);
 const pivot=[p.x,h,p.z],e=base.e,r=Math.hypot(e[0]-p.x,e[2]-p.z)*.5+1;
 // One existing spatial index query for the entire sweep. Rooms have a
 // bounded local obstacle list; never scan all buildings in the city.
 const objects=roomAt?(roomAt.room?.obs||[]):cc36Nearby(blocks,(p.x+e[0])*.5,(p.z+e[2])*.5,r);
 const rows=objects.map(WCCameraWalls.rect).filter(Boolean);
 const clear=roomAt?(x,y,z,skin)=>Math.abs(x)<(roomAt.ivBase?roomAt.w-.1:7.8)-skin&&Math.abs(z)<(roomAt.ivBase?roomAt.d-.1:6.8)-skin&&y>=skin:null;
 return wcClassicWallCam.update(base,pivot,rows,clear,performance.now(),p,first||!nearTarget);
}
function wcUpdateDriverLook(now,dt,c,passenger=false){
 if(!dot3D&&c&&!passenger&&active()&&scene==='play'&&!roomAt){
  [gameLookYaw,gameLookPitch]=WCCameraWalls.followLook(gameLookYaw,gameLookPitch,c.v,now,dt,gameLookAt,window.wcCameraMode?.()||0);
 }
}
'''
GEO=b'''
const wcGeoWallCam=WCCameraWalls.controller(),wcGeoShoulderWallCam=WCCameraWalls.controller();
let wcGeoWallKey=null,wcGeoWallMode=-1,wcGeoWallRegion=-1;
function wcGeoCameraRows(p,e){
 const pad=.48,rows=[],seen=new Set(),a=Math.floor((Math.min(p[0],e[0])-pad)/32),b=Math.floor((Math.max(p[0],e[0])+pad)/32),c=Math.floor((Math.min(p[2],e[2])-pad)/32),d=Math.floor((Math.max(p[2],e[2])+pad)/32);
 // Local source-city tiles/collision cells are aligned in world metres.
 // Include every actual source footprint in the swept AABB, including roofs
 // above pedestrian head height and narrow walls that fall between samples.
 for(let i=a;i<=b;i++)for(let j=c;j<=d;j++){
  const t=need(i*32+16,j*32+16);if(!t?.grid)continue;
  for(const f of t.grid.get(i+','+j)||[]){if(seen.has(f))continue;seen.add(f);if(!f.b||f.b[0]>Math.max(p[0],e[0])+pad||f.b[2]<Math.min(p[0],e[0])-pad||f.b[1]>Math.max(p[2],e[2])+pad||f.b[3]<Math.min(p[2],e[2])-pad)continue;
   const body=WCCameraWalls.geo(f);if(body)rows.push(body);}
 }
 return rows;
}
function wcGeoWallCamera(base,shoulder=false){
 if(!wcLocalWorld||!activated||roomAt||scene!=='play'||!base?.e||!base?.t){wcGeoWallCam.reset();wcGeoShoulderWallCam.reset();return base;}
 const ride=geoRideDriver(),p=car||ride||player,mode=window.wcCameraMode?.()||0,first=mode===3;
 if(p!==wcGeoWallKey||mode!==wcGeoWallMode||regionIndex!==wcGeoWallRegion){wcGeoWallCam.reset();wcGeoShoulderWallCam.reset();}
 wcGeoWallKey=p;wcGeoWallMode=mode;wcGeoWallRegion=regionIndex;
 const swimming=!car&&!ride&&geoSwim(player),nearTarget=Math.hypot(base.t[0]-p.x,base.t[2]-p.z)<1.5;
 const ground=heightAt(p.x,p.z),h=first?base.e[1]:nearTarget?base.t[1]:ground+(car?1.23+flightHeight+geoStuntHeight:ride?1.23+(ride.alt||0):swimming?.62:1.43+jump),pivot=[p.x,h,p.z];
 const rows=wcGeoCameraRows(pivot,base.e);
 const clear=(x,y,z,skin)=>within(x,z)&&!!need(x,z)&&(swimming||y>=heightAt(x,z)+skin);
 return (shoulder?wcGeoShoulderWallCam:wcGeoWallCam).update(base,pivot,rows,clear,performance.now(),p,first||!nearTarget);
}
'''
def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('camera wall anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'function render(){wcFacadePass=false;',JS+CLASSIC+b'function render(){wcFacadePass=false;')
    one(b'let c=camera(),outside=sleepExterior()',b'let c=wcClassicWallCamera(camera()),outside=sleepExterior()')
    # Replace the two leftover whole-map scans in existing Classic shoulder
    # and orbit views; retain their original initial composition and smoothing.
    if b'blocks.some(o=>y<o.h+.10&&boxHit(x,z,.12,o))' in source:one(b'blocks.some(o=>y<o.h+.10&&boxHit(x,z,.12,o))',b'cc36Nearby(blocks,x,z,.4).some(o=>y<o.h+.10&&boxHit(x,z,.12,o))')
    if b'blocks.some(o=>y<o.h+.25&&boxHit(x,z,.3,o))' in source:one(b'blocks.some(o=>y<o.h+.25&&boxHit(x,z,.3,o))',b'cc36Nearby(blocks,x,z,.45).some(o=>y<o.h+.25&&boxHit(x,z,.3,o))')
    one(b'function wcGeoCameraCycle(base,p,ride,h,a,k){',GEO+b'function wcGeoCameraCycle(base,p,ride,h,a,k){')
    # Original non-local Miami retains its camera collision implementation.
    # Local source city uses the exact continuous sweep below for all modes.
    one(b'const rows=wcGeoStaticPlayerCandidates(p.x,p.z,rad+.4);',b'if(wcLocalWorld)return {e:end,t:target,fov:mode===4?57:base.fov,off:mode===4?0:base.off};\n const rows=wcGeoStaticPlayerCandidates(p.x,p.z,rad+.4);')
    one(b'a=!wcLocalWorld&&geoRide?p.a+wcGeoRideYaw:car||ride?p.a+gameLookYaw:yaw,k=!wcLocalWorld&&geoRide?wcGeoRidePitch:car||ride?gameLookPitch:pitch;',
        b'a=!wcLocalWorld&&geoRide?p.a+wcGeoRideYaw:car?(window.wcCameraMode?.()===3?p.a:cc81ChaseHeading(car))+gameLookYaw:ride?p.a+gameLookYaw:yaw,k=!wcLocalWorld&&geoRide?wcGeoRidePitch:car||ride?gameLookPitch:pitch;')
    one(b'return wcGeoCameraCycle({e:[p.x-Math.sin(a)*Math.cos(k)*rad,h+Math.sin(k)*rad,p.z-Math.cos(a)*Math.cos(k)*rad],t:[p.x,h,p.z],fov:car?62:57,off:.24},p,ride,h,a,k);};',
        b'return wcGeoWallCamera(wcGeoCameraCycle({e:[p.x-Math.sin(a)*Math.cos(k)*rad,h+Math.sin(k)*rad,p.z-Math.cos(a)*Math.cos(k)*rad],t:[p.x,h,p.z],fov:car?62:57,off:.24},p,ride,h,a,k));};')
    # Full edition's visual shoulder composition executes after camera().
    # Check its changed eye again with an independent controller; do not
    # double-smooth the ordinary view or touch the player's look input.
    if b'const c=wcGeoPresentationFrame(camera());wcOriginalEye=c.e;' in source:
        one(b'const c=wcGeoPresentationFrame(camera());wcOriginalEye=c.e;',
            b'const baseView=camera(),composedView=wcGeoPresentationFrame(baseView),c=composedView===baseView?baseView:wcGeoWallCamera(composedView,true);if(composedView===baseView)wcGeoShoulderWallCam.reset();wcOriginalEye=c.e;')
    # Actual lookMove is shared by mouse, touch and controller. Zero axis
    # movement no longer counts as deliberate look and suppresses recenter.
    one(b'gameLookAt=performance.now();return;}yaw-=dx*s;',b'if(Math.abs(dx)+Math.abs(dy)>.02)gameLookAt=performance.now();return;}yaw-=dx*s;')
    one(b'if(!dot3D){if(!car){gameLookYaw=0;gameLookPitch=.30;}else if(now-gameLookAt>1700){const k=1-Math.exp(-dt*2.4);gameLookYaw=mix(gameLookYaw,0,k);gameLookPitch=mix(gameLookPitch,.30,k);}}',
        b'if(!dot3D){if(!car){gameLookYaw=0;gameLookPitch=.30;}else wcUpdateDriverLook(now,dt,car,!!mpPassenger);}')
    # Geographic gameplay bypasses the old Classic frame update; restore
    # the same deliberate-look-aware recenter exclusively for the driver.
    one(b'return;}if(now>nextStream){nextStream=now+350;const p=roomAt?roomAt.door:car||player;stream(p.x,p.z);}',
        b'return;}if(!dot3D){if(car)wcUpdateDriverLook(now,dt,car,!!geoRide);else if(!geoRide){gameLookYaw=0;gameLookPitch=.30;}}if(now>nextStream){nextStream=now+350;const p=roomAt?roomAt.door:car||player;stream(p.x,p.z);}')
    return source
