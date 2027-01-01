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
    # One common motion state for local, NPC and remote geographic cars.
    prior=b'''  drawCarDamage=function(o){
    let w=mem.get(o);const now=performance.now();
    if(!w){w={x:o.x,z:o.z,a:o.a,spin:0,steer:0,t:now};mem.set(o,w);}
    if(now-w.t>8){
      const dx=o.x-w.x,dz=o.z-w.z,d=dx*Math.sin(o.a)+dz*Math.cos(o.a);
      let goal=w.steer;
      if(o===car&&!(typeof mpPassenger!=='undefined'&&mpPassenger))goal=-(o.steer||0);
      else if(Math.abs(d)>.02){const da=Math.atan2(Math.sin(o.a-w.a),Math.cos(o.a-w.a));goal=clamp(Math.atan(2.65*da/d),-.5,.5);}
      if(Math.abs(d)<6)w.spin=(w.spin+d/.355)%TAU;
      w.steer+=(goal-w.steer)*.5;w.x=o.x;w.z=o.z;w.a=o.a;w.t=now;
    }
    gl.uniform2f(uWheel,w.spin,w.steer);baseCar(o);gl.uniform2f(uWheel,0,0);
  };
  window.coastCity63={wheel:o=>mem.get(o)};'''
    rep(prior,b'''  const uWheelRoll=gl.getUniformLocation(prog,'wcWheelRoll'),uWheelSteer=gl.getUniformLocation(prog,'wcWheelSteer');
  function drawWheels(o,render){
    const now=performance.now(),vehicle=o.vehicleId||null,fit=o.geoOwned==='tank'||o.geoOwned==='flyer'?null:wcMoreVehicleFit(wcMoreSourceKey(o));
    let w=mem.get(o);
    if(!w||w.vehicle!==vehicle||w.fit!==fit){w={x:o.x,z:o.z,a:o.a,spin:0,steer:0,t:now,vehicle,fit,roll:new Float32Array(4),front:new Float32Array(2)};mem.set(o,w);}
    const ws=fit?.wheels,base=ws?(ws[2][2]+ws[3][2]-ws[0][2]-ws[1][2])*.5:2.65;
    if(now-w.t>8){
      const dx=o.x-w.x,dz=o.z-w.z,da=Math.atan2(Math.sin(o.a-w.a),Math.cos(o.a-w.a)),mid=o.a-da*.5;
      const chord=dx*Math.sin(mid)+dz*Math.cos(mid),d=Math.abs(da)>.0001?chord*da/(2*Math.sin(da*.5)):chord;
      const dt=now-w.t,limit=dt<350?Math.max(6,Math.min(25,2+Math.abs(Number(o.v)||0)*dt/1000*1.65)):6;
      const moving=Math.hypot(dx,dz)<limit&&Number.isFinite(d),local=o===car&&!(typeof mpPassenger!=='undefined'&&mpPassenger);
      let goal=local?clamp(-(o.steer||0),-.70,.70):0;
      if(!local&&moving&&Math.abs(d)>.02)goal=clamp(Math.atan(base*da/d),-.56,.56);
      if(moving){
        w.spin=(w.spin+d/wcMoreSourceWheelRadius(o))%TAU;
        if(ws&&Math.abs(d)>.00001){const rear=(ws[0][2]+ws[1][2])*.5;
          for(let i=0;i<4;i++){const h=ws[i],along=d-h[0]*da,lateral=(h[2]-rear)*da;
            const travel=Math.sign(d)*Math.hypot(along,lateral),radius=Math.max(.15,.355*h[4]);
            w.roll[i]=(w.roll[i]+travel/radius)%TAU;
          }
        }
      }else if(!local)goal=0;
      w.steer+=(goal-w.steer)*(1-Math.exp(-Math.min(dt,250)/55));
      w.x=o.x;w.z=o.z;w.a=o.a;w.t=now;
    }
    if(ws){const tan=Math.tan(w.steer);for(let i=0;i<2;i++)w.front[i]=clamp(Math.atan2(base*tan,Math.max(.15,base-ws[i+2][0]*tan)),-.84,.84);}
    gl.uniform2f(uWheel,w.spin,w.steer);
    if(ws){gl.uniform4fv(uWheelRoll,w.roll);gl.uniform3f(uWheelSteer,w.front[0],w.front[1],1);}
    try{return render();}finally{gl.uniform2f(uWheel,0,0);if(ws)gl.uniform3f(uWheelSteer,0,0,0);}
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
