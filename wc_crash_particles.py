"""Install Wurst City pooled collision VFX before _IV_REV on main and peaceful HTML."""
from pathlib import Path
JS=Path(__file__).with_suffix('.js').read_bytes()
VERT=b'''if(m>39.0&&m<39.49){P=p;N=n;C=c;M=m;gl_Position=vp*vec4(p,1.);return;}'''
FRAG=b'''if(M>39.0&&M<39.49){
 if(shadowPass>.5)discard;float radius=length(N.xy);if(radius>=1.)discard;
 bool spark=M>39.20&&M<39.30,fire=M>=39.30&&M<39.40,debris=M>=39.40;
 float turbulence=noise2(N.xy*5.2+vec2(N.z*7.2,M*2.9));
 float edge=spark?1.-smoothstep(.20,1.,radius):debris?1.-smoothstep(.48,.83,max(radius,abs(N.x)*.66+abs(N.y)*.87)+(.5-turbulence)*.28):1.-smoothstep(.14,.97,radius+(.5-turbulence)*.16);
 float a=clamp(N.z*edge*(fire?.75+.25*turbulence:1.),0.,1.);if(a<.009)discard;
 vec3 pc=spark?mix(C,vec3(1.,.88,.43),pow(1.-radius,2.4))*1.55:fire?mix(C,vec3(1.,.83,.24),pow(1.-radius,3.))*1.25:C*(.32+.68*light)*(.73+.24*turbulence);
 gl_FragColor=vec4(wcP4Output(pc),a);return;
}'''
def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('crash particle anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'void main(){localP=p;wcHumanTexUV=vec2(0.);',b'void main(){localP=p;wcHumanTexUV=vec2(0.);'+VERT)
    one(b'vec4 wcHumanPixel=vec4(1.);',FRAG+b'vec4 wcHumanPixel=vec4(1.);')
    one(b'function damageCar(c,speed,other=null){',JS+b'\nfunction damageCar(c,speed,other=null){wcCrashImpact(c,speed,other,contactZone(c,other));')
    one(b'damageCar=function(c,...args){if(c.ownedId===\'coast-bolide\')return;',b"damageCar=function(c,...args){if(c.ownedId==='coast-bolide'){wcCrashImpact(c,args[0],args[1],contactZone(c,args[1]));return;}")
    one(b'cc48Sidewalks();cc93Tick(now,dt);',b'cc48Sidewalks();wcCrashTick(now,dt);cc93Tick(now,dt);')
    one(b'if(!outside){ivStreetMetro();drawFX()}}',b'if(!outside){ivStreetMetro();drawFX();wcCrashDraw(c)}}')
    one(b'geoY=0;}};\nconst oldGameFrame',b'geoY=0;}wcCrashDraw(c);};\nconst oldGameFrame')
    one(b'wcGeoRules={active:()=>activated,swimming:geoSwim};',b'wcGeoRules={active:()=>activated,swimming:geoSwim,heightAt:(x,z)=>need(x,z)?heightAt(x,z):null};')
    one(b"function impactFX(x,y,z,count=7,kind='hit'){",b"function impactFX(x,y,z,count=7,kind='hit'){if(kind==='dust'&&wcCrashDust(x,y,z,count))return;")
    one(b"if(Math.abs(car.v)>4){impactFX(x,.5,z,6,'dust');damageFlash",b"if(Math.abs(car.v)>4){damageFlash")
    one(b'function cc93Blast(x,z,power=1){cc93Context();cc93Fx.push({x,z,t:performance.now(),power});',b'function cc93Blast(x,z,power=1,legacyVisual=true){cc93Context();if(legacyVisual)cc93Fx.push({x,z,t:performance.now(),power});')
    one(b'cc93Blast(c.x,c.z);cc93Publish(c,2);',b'wcCrashWreck(c,c.cc93Wet);cc93Blast(c.x,c.z,1,false);cc93Publish(c,2);')
    one(b'cc93Blast(d.x,d.z);if(car?.mpId===d.carId',b'wcCrashWreck(c||{x:d.x,z:d.z,a:d.a||0},d.wet);cc93Blast(d.x,d.z,1,false);if(car?.mpId===d.carId')
    one(b'function geoDisableCar(c,wet){',b'function geoDisableCar(c,wet){wcCrashWreck(c,wet);')
    # Drop only old vehicle-smoke geometry, preserving actual damage/occupant draw and other game FX.
    a=source.index(b'function cc93Smoke(c){');b=source.index(b'\nfunction cc93DrawFX()',a)
    source=source[:a]+b'function cc93Smoke(c){/* pooled smoke emitted once per simulation frame */}'+source[b:]
    one(b'if(d>75&&D(o,actor())<42){for(let i=0;i<3;i++){let t=(clock*.9+i/3)%1;let x=o.x+Math.sin(o.a)*1.25+t*.22,z=o.z+Math.cos(o.a)*1.25;draw(dustMesh,x,1+t*1.4,z,0,[.42,.44,.47],[1+t*2,1+t*2,1+t*2]);}}',b'')
    return source
