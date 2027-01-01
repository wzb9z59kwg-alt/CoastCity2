"""Keep the geographic online passenger's view independent of repeated lobby seat snapshots."""
def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:
            raise RuntimeError('Geo passenger camera anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'let s=.0035*Number($(\'sens\').value)/100;if(dot3D){dotCancelLook();',
        b'let s=.0035*Number($(\'sens\').value)/100;if(window.wcGeoPassengerLook?.(dx*s,dy*s))return;if(dot3D){dotCancelLook();')
    one(b"let geoRide=null,geoOwnVehicle='',geoSeatBusy=false,geoSeatRevision=0;",
        b"""let geoRide=null,geoOwnVehicle='',geoSeatBusy=false,geoSeatRevision=0;
let wcGeoRideYaw=0,wcGeoRidePitch=.30;
function wcGeoResetRideLook(){wcGeoRideYaw=0;wcGeoRidePitch=.30;}
window.wcGeoPassengerLook=(dx,dy)=>{
 if(wcLocalWorld||!activated||roomAt||!geoRide)return false;
 if(Number.isFinite(dx)&&Number.isFinite(dy)){
  const a=wcGeoRideYaw-dx;wcGeoRideYaw=Math.atan2(Math.sin(a),Math.cos(a));wcGeoRidePitch=clampG(wcGeoRidePitch+dy,-.05,.75);
 }
 return true;
};""")
    one(b'geoRide=null;player.walkSpeed=0;resetInput();closeWheel();aim=false;',
        b'geoRide=null;if(!wcLocalWorld)wcGeoResetRideLook();player.walkSpeed=0;resetInput();closeWheel();aim=false;')
    one(b'  geoRide={vehicleId:row.vehicleId,seatIndex:row.seatIndex};\n  const [x,z]=coord(row.lon,row.lat);Object.assign(player,{x,z,a:row.heading*Math.PI/180,walkSpeed:0});',
        b'''  if(!wcLocalWorld&&geoRide?.vehicleId===row.vehicleId&&geoRide.seatIndex===row.seatIndex){
   // The physics tick already follows the interpolated driver on a known seat.
   // Do not snap to the packet's centre or reset a held stick on each poll.
   if(!geoRideDriver()){const [x,z]=coord(row.lon,row.lat);Object.assign(player,{x,z,a:row.heading*Math.PI/180,walkSpeed:0});}
   return;
  }
  if(!wcLocalWorld)wcGeoResetRideLook();
  geoRide={vehicleId:row.vehicleId,seatIndex:row.seatIndex};
  const [x,z]=coord(row.lon,row.lat);Object.assign(player,{x,z,a:row.heading*Math.PI/180,walkSpeed:0});''')
    one(b'a=car||ride?p.a+gameLookYaw:yaw,k=car||ride?gameLookPitch:pitch;',
        b'a=!wcLocalWorld&&geoRide?p.a+wcGeoRideYaw:car||ride?p.a+gameLookYaw:yaw,k=!wcLocalWorld&&geoRide?wcGeoRidePitch:car||ride?gameLookPitch:pitch;')
    return source
