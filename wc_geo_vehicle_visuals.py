"""Visual-only geographic multiplayer car/occupant consistency and source warmup.
Apply after wc_traffic_occupants and all human motion patches. Backend cosmetic state handled separately by apply_backend().
"""
from pathlib import Path

def apply(source):
    def rep(old,new):
        nonlocal source
        if source.count(old)!=1:raise RuntimeError('geo visual anchor '+repr(old[:110])+': '+str(source.count(old)))
        source=source.replace(old,new,1)
    lead=Path(__file__).with_name('geo_lead_bounds.json').read_bytes().strip()
    rep(b'function wcTrafficCabinFit(key,m,seat){',b'const wcGeoLeadCabinBounds='+lead+b';\nfunction wcTrafficCabinFit(key,m,seat){')
    rep(b'ref=wcCabinHumanBounds[m.name],b=',b'ref=wcCabinHumanBounds[m.name]||wcGeoLeadCabinBounds[m.name],b=')
    rep(b'window.wcV3GeoOffset=()=>geoY;',b'window.wcV3GeoOffset=()=>geoY;window.wcV3GeoActive=()=>activated&&!roomAt;')
    rep(b'window.wcV3DrawCabinOccupant=function(c,seat,key,near){',b'''window.wcV3AvatarCode=()=>3+selection;
window.wcV3DrawGeoOccupant=function(c,row,i,local=false){
 const key=wcTrafficCabinKey(c);if(!local&&!wcTrafficCabinView(c).visible)return true;
 // The authoritative four-player lobby retains its existing slots. Two-seat source
 // sports/hypercars have no rear seat mesh, so preserve the existing compatibility draw for rear riders.
 if(i>=2&&(key==='sport'||key==='hyper'))return false;
 let m;if(local)m=modelAt(selection);else if([3,4,6].includes(row.avatar))m=modelAt(row.avatar-3);
 else{if(row.wcV2Seed==null)row.wcV2Seed=wcTrafficHash('geo-peer:'+row.name+'|'+row.slot);m=wcNPCModel(row,false);}
 if(!m)return false;
 const f=wcTrafficCabinFit(key,m,{i}),p=carLightPoint(c,f.x,f.z),state={time:performance.now()/1000,seated:true,driving:f.driver,cabinFootLift:f.footLift};
 if(!f.driver){state.carPose='carSeat';state.action=0;}
 try{WCHumanV3.render(m,row,state,[p.x,f.y+(c===car?(c.airY||0):0),p.z,c.a,f.size,0,0]);return true;}finally{bound=null;}
};
window.wcV3DrawCabinOccupant=function(c,seat,key,near){''')
    rep(b'if(wcTrafficDrawCabin(c))return;\n',b'if(wcTrafficDrawCabin(c))return;\n if(c===car&&!c.wcDriverOut&&window.wcV3GeoActive?.()&&window.wcV3DrawGeoOccupant?.(c,player,0,true))return;\n')
    rep(b'function geoDrawOccupant(c,row,i,local=false){\n',b'function geoDrawOccupant(c,row,i,local=false){\n if(window.wcV3DrawGeoOccupant?.(c,row,i,local))return;\n')
    rep(b'function geoSeatPoint(c,i){return carLightPoint(c,i===0||i===2?-.40:.40,i<=1?.36:-.69);}',b'''function geoSeatPoint(c,i){const key=wcTrafficCabinKey(c),q=wcTrafficCabins[key]||wcTrafficCabins.sedan;
 if(i>=2&&(key==='sport'||key==='hyper'))return carLightPoint(c,i===2?.40:-.40,-.69);
 const x=(i===0||i===2?1:-1)*q[0],z=(i<=1?q[1]:q[2])+(key==='black'&&i===3?.05:key==='luxury'&&i===1?-.10:0),p=wcMoreBodyFitPoint(key,x,0,z);return carLightPoint(c,p[0],p[2]);}''')
    rep(b'const side=i===1||i===3?1:-1;',b'const side=i===1||i===3?-1:1;')
    # Render source occupants before transparent glazing (same order as local/NPC driver).
    rep(b'drawCarDamage(c);if(c===car)geoDrawRiders(c,geoOwnVehicle);',b'if(c===car)geoDrawRiders(c,geoOwnVehicle);drawCarDamage(c);')
    rep(b'draw(wcMoreVehicleModel(o)||carModels[0],o.x,0,o.z,o.a,[.2,.65,.75]);geoDrawOccupant(o,o,0);geoDrawRiders(o,o.vehicleId);',b'geoDrawOccupant(o,o,0);geoDrawRiders(o,o.vehicleId);window.coastCity63.drawWheels(o,()=>draw(wcMoreVehicleModel(o)||carModels[0],o.x,0,o.z,o.a,o.t||[.2,.65,.75]));')
    # Geographic peers previously bypassed the wheel-aware local/traffic wrapper.
    # Share its WeakMap across both draw paths; only displacement updates phase,
    # and keep the original mesh, tint, occupant ordering and simulation unchanged.
    rep(b'  drawCarDamage=function(o){\n    let w=mem.get(o);const now=performance.now();\n    if(!w){w={x:o.x,z:o.z,a:o.a,spin:0,steer:0,t:now};mem.set(o,w);}',b'''  function drawWheels(o,render){
    let w=mem.get(o);const now=performance.now(),vehicle=o.vehicleId||null;
    if(!w||w.vehicle!==vehicle){w={x:o.x,z:o.z,a:o.a,spin:0,steer:0,t:now,vehicle};mem.set(o,w);}''')
    rep(b'      let goal=w.steer;\n',b'      let goal=0;\n')
    rep(b'      if(Math.abs(d)<6)w.spin=(w.spin+d/.355)%TAU;',b'''      // A stale/culling jump must not spin the wheels across an entire road.
      // For a normally interpolated peer allow a longer step at lower frame rate.
      const dt=now-w.t,remote=!!(o.car&&o.vehicleId),limit=remote&&dt<350?Math.max(6,Math.min(25,2+Math.abs(Number(o.v)||0)*dt/1000*1.65)):6;
      if(Math.hypot(dx,dz)<limit)w.spin=(w.spin+d/wcMoreSourceWheelRadius(o))%TAU;
      else goal=0;''')
    rep(b'    gl.uniform2f(uWheel,w.spin,w.steer);baseCar(o);gl.uniform2f(uWheel,0,0);\n  };\n  window.coastCity63={wheel:o=>mem.get(o)};',b'''    gl.uniform2f(uWheel,w.spin,w.steer);
    try{return render();}finally{gl.uniform2f(uWheel,0,0);}
  }
  drawCarDamage=function(o){return drawWheels(o,()=>baseCar(o));};
  window.coastCity63={wheel:o=>mem.get(o),drawWheels};''')
    # Actual selected avatar and source vehicle appearance are cosmetic optional fields.
    rep(b'drive:!!car,alt:flightHeight}).then(d=>',b"drive:!!car,alt:flightHeight,avatar:window.wcV3AvatarCode?.()??null,carModel:car&&!['tank','flyer'].includes(car.geoOwned)?wcMoreSourceKey(car):null,carTint:car&&Array.isArray(car.t)?car.t.slice(0,3):null}).then(d=>")
    rep(b"seatIndex:q.seatIndex??-1});",b"seatIndex:q.seatIndex??-1,avatar:[3,4,6].includes(q.avatar)?q.avatar:null,wcGeoVehicleKey:typeof q.carModel==='string'&&Object.hasOwn(wcMoreData,q.carModel)?q.carModel:null,t:Array.isArray(q.carTint)&&q.carTint.length===3&&q.carTint.every(v=>Number.isFinite(v)&&v>=0&&v<=1)?q.carTint:null});")
    rep(b"function wcMoreSourceKey(c){\n",b"function wcMoreSourceKey(c){\n if(c.vehicleId&&c.car&&typeof c.wcGeoVehicleKey==='string'&&Object.hasOwn(wcMoreData,c.wcGeoVehicleKey))return c.wcGeoVehicleKey;\n")
    # All eight source tiny meshes together are ~132KiB; prewarm during menu rather than switch to visible legacy bodies at first movement.
    rep(b"if(typeof scene!=='undefined'&&scene==='play')for(const k of ['sedan','suv','black','classic','van'])wcMoreGet(k,'tiny',6);",b"if(typeof scene!=='undefined'&&(scene==='menu'||scene==='play'))for(const k of ['sedan','suv','black','classic','van','luxury','sport','hyper'])wcMoreGet(k,'tiny',6);")
    # Actual geographic render reaches approx 180m; don't return legacy vehicle merely because tiny cutoff was 165m.
    rep(b'const maxRange=high?190:quality===2?190:165;',b'const maxRange=c.geoTraffic||c.vehicleId?210:high?190:quality===2?190:165;')
    return source

def apply_backend(source):
    """Apply narrowly scoped backwards-compatible geographic cosmetic API changes to server.py text."""
    def rep(old,new):
        nonlocal source
        if source.count(old)!=1:raise RuntimeError('geo visual backend anchor '+repr(old[:110])+': '+str(source.count(old)))
        source=source.replace(old,new,1)
    rep("return {k:r[k] for k in ('slot','name','lon','lat','heading','v','drive','alt','seat','seatIndex','vehicleId')}","return {k:r[k] for k in ('slot','name','lon','lat','heading','v','drive','alt','seat','seatIndex','vehicleId')} | {'avatar':r.get('avatar'),'carModel':r.get('carModel') if r['seat']=='driver' else None,'carTint':r.get('carTint') if r['seat']=='driver' else None}")
    rep("r.update(seat='foot',seatIndex=-1,vehicleId='',drive=False,alt=0,v=0)","r.update(seat='foot',seatIndex=-1,vehicleId='',drive=False,alt=0,v=0,carModel=None,carTint=None)")
    rep("r['seen']=r['last']=now\n        if r['seat']!='passenger':",'''r['seen']=r['last']=now
        avatar=d.get('avatar')
        if type(avatar) is int and avatar in (3,4,6):r['avatar']=avatar
        if r['seat']!='passenger':''')
    rep("r.update(seat='driver',seatIndex=0,vehicleId=secrets.token_hex(12))","r.update(seat='driver',seatIndex=0,vehicleId=secrets.token_hex(12),carModel=None,carTint=None)")
    rep("r.update(lon=miami_number(d.get('lon'),-80.42,-79.96,r['lon']),",'''if driving:
                model=d.get('carModel');tint=d.get('carTint')
                if type(model) is str and model in ('sedan','suv','black','classic','luxury','sport','hyper','van'):r['carModel']=model
                if isinstance(tint,list) and len(tint)==3 and all(type(v) in (int,float) and math.isfinite(v) for v in tint):r['carTint']=[max(0.,min(1.,float(v))) for v in tint]
            r.update(lon=miami_number(d.get('lon'),-80.42,-79.96,r['lon']),''')
    return source
