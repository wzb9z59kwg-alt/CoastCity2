"""Install vehicle visuals into assembled game HTML before revision/cache calculation."""
from pathlib import Path
JS = Path(__file__).with_suffix('.js').read_bytes()

def apply(source):
    def replace(old,new):
        nonlocal source
        if source.count(old)!=1:
            raise ValueError(f'vehicle patch anchor count {source.count(old)}: {old[:80]!r}')
        source=source.replace(old,new,1)
    # Source body upload uses exact source wheel centers; animate about those
    # fitted axle centers rather than the old universal +/-1.34m pivot.
    replace(b'uniform vec2 wheel;',b'uniform vec2 wheel;uniform float wcWheelFitOn;uniform vec3 wcWheelFit[4];uniform vec4 wcWheelRoll;uniform vec3 wcWheelSteer;')
    replace(b'vec3 hub=vec3(0.,.355,back?-1.34:1.34);',b'vec3 hub=wcWheelFitOn>.5?(back?(p.x<0.?wcWheelFit[0]:wcWheelFit[1]):(p.x<0.?wcWheelFit[2]:wcWheelFit[3])):vec3(0.,.355,back?-1.34:1.34);')
    replace(b'vec3 axis=vec3(p.x>0.?.95:-.95,.355,1.34);',b'vec3 axis=wcWheelFitOn>.5?hub:vec3(p.x>0.?.95:-.95,.355,1.34);')
    # Four independent rolling phases and two actual front wheel yaw angles.
    # Source motion flag allows legacy preview/compatibility draws to retain wheel.x/y.
    replace(b'vec3 w=rx(p-hub,wheel.x)+hub;vec3 wn=rx(n,wheel.x);',b'vec4 r=wcWheelRoll;bool sourceWheel=wcWheelFitOn>.5&&wcWheelSteer.z>.5;float spin=sourceWheel?(back?(p.x<0.?r.x:r.y):(p.x<0.?r.z:r.w)):wheel.x;vec3 w=rx(p-hub,spin)+hub;vec3 wn=rx(n,spin);')
    replace(b'w=ry(w-axis,wheel.y)+axis;wn=ry(wn,wheel.y);',b'float steer=sourceWheel?(p.x<0.?wcWheelSteer.x:wcWheelSteer.y):wheel.y;w=ry(w-axis,steer)+axis;wn=ry(wn,steer);')
    replace(b'uniform vec3 eye,tint,sky;', b'uniform vec3 eye,tint,sky;uniform float wcVehicleTint;')
    replace(b'vec4 wcHumanPixel=vec4(1.);', b'vec3 wcSurfaceTint=(wcVehicleTint>.5&&!(M>2.5&&M<3.5))?vec3(1.):tint;vec4 wcHumanPixel=vec4(1.);')
    source=source.replace(b'C*tint', b'C*wcSurfaceTint')
    replace(b'const model=opaque.upload();model.cc99Vertices=raw;', b'const model=opaque.upload();model.wcVehicle=true;model.cc99Vertices=raw;')
    replace(b"gl.uniform3fv(U.tint,t);gl.uniform2f(U.bend", b"gl.uniform3fv(U.tint,t);gl.uniform1f(U.wcVehicleTint,m.wcVehicle?1:0);wcMoreBindWheelFit(m);gl.uniform2f(U.bend")
    replace(b"'eye','tint','sky','light'", b"'eye','tint','wcVehicleTint','wcWheelFitOn','wcWheelFit[0]','sky','light'")
    replace(b"function cc12SportModel(id){", JS+b"\nfunction cc12SportModel(id){")
    replace(b'const mat=j===0||j===1||j===9?0:3;b.tri(A,B,C,mat?paint:carbon',b'if(j===5&&i>=3&&i<=5)continue;const mat=j===0||j===1||j===9?0:3;b.tri(A,B,C,mat?paint:carbon')
    replace(b'panel(.045,.955,glass,4.0);',b'panel(.045,.955,glass,[4.02,4.04,4.01,4.03][i]);')
    replace(b'b.quad(hi[3],hi[2],hi[1],hi[0],bolide?carbon:paint,bolide?0:3);',
      b'b.quad(hi[3],hi[2],hi[1],hi[0],bolide?carbon:paint,bolide?0:3);\n b.box(0,.35,-.10,1.28,.07,1.45,carbon);for(const x of [-.31,.31]){b.box(x,.43,-.10,.47,.12,.48,carbon);b.ell(x,.57,-.15,.22,.06,.24,[.19,.20,.21],8,4);b.box(x,.51,-.32,.46,.38,.11,carbon);b.ell(x,.94,-.36,.13,.09,.07,carbon,8,4);}b.box(0,.56,.43,1.24,.15,.24,carbon);b.ell(-.30,.76,.42,.15,.15,.028,carbon,10,5);')
    replace(b'const m=b.upload();m.cc99Vertices=new Float32Array(b.v);cc12CarMeshes.set(id,m);return m;', b'const m=wcVehicleUpload(b);cc12CarMeshes.set(id,m);return m;')
    replace(b"modelForCar=function(c){return c.ownedId==='coast-lambo'||c.ownedId==='coast-bolide'?cc12SportModel(c.ownedId):cc12PreviousCarModel(c);};",
      b"if(!releaseCatalog.some(c=>c.id==='coast-luxury'))releaseCatalog.push({id:'coast-luxury',name:'Royal Grand',price:60000,kind:1,t:[.16,.18,.21],label:'Luxuslimousine',speed:230/3.6,accel:1.55,steer:.90});\nmodelForCar=function(c){return c.ownedId==='coast-luxury'?wcLuxuryModel():c.ownedId==='coast-lambo'||c.ownedId==='coast-bolide'?cc12SportModel(c.ownedId):cc12PreviousCarModel(c);};")
    replace(b'if(vehicleEntry?.c===o&&vehicleEntry.models){let m=vehicleEntry.models;', b"if(vehicleEntry?.c===o&&vehicleEntry.models&&!['coast-luxury','coast-lambo','coast-bolide'].includes(o.ownedId)){let m=vehicleEntry.models;")
    # Cosmetic lamps are separate draw calls, but must be rigidly attached to
    # the exact body pose (lift, pitch, roll), not drawn at ground height.
    replace(b'draw(m.door,p.x,0,p.z,o.a-vehicleEntry.open*1.35,o.t);}else {const st=',b'draw(m.door,p.x,0,p.z,o.a-vehicleEntry.open*1.35,o.t);extraDrawCar(o);}else {const st=')
    replace(b'draw(model,o.x,(o.airY||0)+cc95CarSink(o)+cc94Lift(o),o.z,o.a,o.cc93Wreck===2?[.055,.052,.049]:o.t,unit,(o.airPitch||0)+(o.airborne||o.loop?0:st.p-.035*k*Math.sin(k*9)),[0,0,0,0],[0,0,0,0],(o.airRoll||0)+(o.airborne||o.loop?0:st.r)+cc94Roll(o));}extraDrawCar(o);',b'''const wcBodyY=(o.airY||0)+cc95CarSink(o)+cc94Lift(o),wcBodyPitch=(o.airPitch||0)+(o.airborne||o.loop?0:st.p-.035*k*Math.sin(k*9)),wcBodyRoll=(o.airRoll||0)+(o.airborne||o.loop?0:st.r)+cc94Roll(o);
draw(model,o.x,wcBodyY,o.z,o.a,o.cc93Wreck===2?[.055,.052,.049]:o.t,unit,wcBodyPitch,[0,0,0,0],[0,0,0,0],wcBodyRoll);extraDrawCar(o,wcBodyY,wcBodyPitch,wcBodyRoll,model);}''')
    replace(b'function extraDrawCar(o){if(o.cc93Wreck===2)return;',b'''// Match the existing vertex shader's rz(rx(local,pitch),roll), then ry(yaw).
function wcVehicleLampPoint(o,x,y,z,lift,pitch,roll){
 const sp=Math.sin(pitch),cp=Math.cos(pitch),sr=Math.sin(roll),cr=Math.cos(roll);
 const Y=cp*y-sp*z,Z=sp*y+cp*z,X=cr*x-sr*Y;
 const P=carLightPoint(o,X,Z);return {x:P.x,y:lift+sr*x+cr*Y,z:P.z};
}
function extraDrawCar(o,lift=0,pitch=0,roll=0,model=null){if(o.cc93Wreck===2)return;''')
    # Source lamps are emissive highlights, not floating .43m white boxes.
    # The original source lens remains the visible daytime headlight; traffic
    # highlights are enabled in darkness/rain, player switch stays unchanged.
    replace(b'b.box(0,0,0,.24,.13,.09,[1,1,1],5);extraLamp=b.upload();',b'b.ell(0,0,0,.070,.023,.009,[1,1,1],6,3);for(let i=9;i<b.v.length;i+=10)b.v[i]=5;extraLamp=b.upload();')
    replace(b"if(o===car?extra.lights:o.mode==='traffic')",b"if(o===car?extra.lights:o.mode==='traffic'&&(typeof SUN==='undefined'||SUN[1]<.23||(typeof rainMode!=='undefined'&&rainMode>.25)))")
    replace(b'let p=carLightPoint(o,side,z);draw(extraLamp,p.x,h,p.z,o.a,color,size);',b"const name=z>0&&color[1]>.8?'LampHead':color[1]<.2?'LampTail':color[1]>.25&&color[1]<.7?'Amber':null,src=name&&model?.wcMoreFit?.lamps?.[name]?.[(side<0?-1:1)+':'+(z>0?1:-1)],local=src||[side,h,z],raw=model?.wcMoreLampLevels?wcMoreDamageLampPoint(model,...local):null,q=model?.wcMoreFit?wcMoreBodyFitPoint(model.wcMoreKey,...(raw||local)):raw;let p=wcVehicleLampPoint(o,q?q[0]:side,q?q[1]:h,q?q[2]:z,lift,pitch,roll);draw(extraLamp,p.x,p.y,p.z,o.a,color,size,pitch,undefined,undefined,roll);")
    replace(b"for(const key of ['coast-lambo','coast-bolide'])",b"for(const key of ['coast-lambo','coast-bolide','coast-luxury'])")
    replace(b'art.innerHTML=bolide?',b'''art.innerHTML=key==='coast-luxury'?'<svg viewBox="0 0 220 70" width="100%"><path d="M8 49L16 32L56 30L68 16L150 16L174 31L208 33L214 53L8 53Z" fill="#404650"/><path d="M70 18H149L169 31H60Z" fill="#97aebe"/><path d="M200 34H210V48H200Z" fill="#ccc"/><circle cx="49" cy="53" r="13" fill="#181a20" stroke="#b3b6bc" stroke-width="4"/><circle cx="174" cy="53" r="13" fill="#181a20" stroke="#b3b6bc" stroke-width="4"/></svg>':bolide?''')
    return source
