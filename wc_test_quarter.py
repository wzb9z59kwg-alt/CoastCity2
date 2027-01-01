"""Opt-in single-neighborhood lighting/material presentation test, New City only.
Default Classic and ordinary New City rendering/state remain unchanged. No save,
physics, map coordinate, traffic route, online, or family edition changes.
"""
def apply(source):
    def one(a,b):
        nonlocal source
        a=a.encode();b=b.encode()
        if source.count(a)!=1:raise RuntimeError('Test Quarter anchor '+repr(a[:100])+' x '+str(source.count(a)))
        source=source.replace(a,b,1)
    one('uniform float wcStreetNight;', 'uniform float wcStreetNight;uniform float wcTestQuarter;')
    one("'wcStreetNight'", "'wcStreetNight','wcTestQuarter'")
    one('vec3 wcArchitecturalGlow(float seed){', '''vec3 wcArchitecturalGlow(float seed){
 if(wcTestQuarter>.001){
   vec3 room=seed<.24?vec3(.025,.031,.040):seed<.48?vec3(1.,.58,.22):seed<.78?vec3(1.,.76,.42):vec3(1.,.94,.76);
   return room*(.90+.24*fract(seed*17.73));
 }''')
    one('vec3 wcArchitecturalAuthoredGlow(vec3 authored,float seed){', '''vec3 wcArchitecturalAuthoredGlow(vec3 authored,float seed){
 if(wcTestQuarter>.001)return wcArchitecturalGlow(seed);''')
    one('float wcAllWindowsNight=wcStreetNight;', '''float wcAllWindowsNight=wcStreetNight;
 if(wcTestQuarter>.001&&M>4.401&&M<4.409)wcWindowRadiance=wcArchitecturalGlow(wcArchitecturalSeed(floor(clamp(C,0.,1.)*16.+.5)));''')
    one('float sunAmt=pow(max(0.,dot(normalize(P-eye),sunDirection)),6.);vec3 haze=sky+vec3(.20,.12,.03)*sunAmt*light*(1.-interiorLight);', '''float sunAmt=pow(max(0.,dot(normalize(P-eye),sunDirection)),6.);vec3 haze=sky+vec3(.20,.12,.03)*sunAmt*light*(1.-interiorLight);
 if(wcTestQuarter>.001&&interiorLight<.5){float nite=wcStreetNight*wcTestQuarter;fog=max(fog,nite*.90*smoothstep(42.,330.,dist));haze=mix(haze,vec3(.048,.063,.087),nite*.86);}''')
    one('float cone=smoothstep(.77,.94,L.y);','float cone=smoothstep(mix(.77,.71,wcTestQuarter),.94,L.y);')
    one('wcGrassLamp+=wcLamp[li].w*cone*max(0.,dot(n,L))*16./(1.+len*len);}', 'wcGrassLamp+=wcLamp[li].w*cone*max(0.,dot(n,L))*mix(16.,25.,wcTestQuarter)/(1.+len*len);}')
    one('col+=wcFaceAlbedo*vec3(1.,.72,.38)*wcLamp[li].w*cone*max(0.,dot(n,L))*16./(1.+len*len);', '''{float power=wcLamp[li].w*cone*mix(16.,25.,wcTestQuarter)/(1.+len*len);col+=wcFaceAlbedo*vec3(1.,.72,.38)*power*max(0.,dot(n,L));
 if(wcTestQuarter>.001&&urbanRoad&&len<18.){vec3 hv=normalize(L+normalize(eye-P));float sp=pow(max(0.,dot(n,hv)),30.);col+=vec3(1.,.70,.31)*power*sp*.13*wcTestQuarter;}}''')
    one('a*.48*wcStreetNight);return;}','a*mix(.48,.72,wcTestQuarter)*wcStreetNight);return;}')
    one('n=wcPhotoPerturb(n,nr.rg,(1.-smoothstep(7.,38.,length(eye-P)))*(wcScannedRoad||wcScannedWalk?.74:.46));', '''n=wcPhotoPerturb(n,nr.rg,(1.-smoothstep(7.,38.,length(eye-P)))*(wcScannedRoad||wcScannedWalk?.74:mix(.46,.79,wcTestQuarter)));''')
    one('roughness=mix(roughness,urbanRoad?.24:.42,film);','if(urbanRoad)film=max(film,wcTestQuarter*wcStreetNight*.16);roughness=mix(roughness,urbanRoad?.24:.42,film);')
    # The query is intentionally restricted to actual New City. A family/Classic
    # request cannot activate it. Preview before/after use the identical source spawn.
    one('function realDay(t,mode){', '''const wcTestQuarterQuery=new URLSearchParams(location.search);
const wcTestQuarterEnabled=wcTestQuarterQuery.get('world')==='newcity'&&wcTestQuarterQuery.get('testviertel')==='1';
const wcTestQuarterAfter=wcTestQuarterEnabled&&wcTestQuarterQuery.get('testlook')!=='before';
const wcTestQuarterPhase=wcTestQuarterEnabled?wcTestQuarterQuery.get('testtime'):'';
const wcTestQuarterCenter=[29.292,-19.415];
window.wcTestQuarterContains=(x,z)=>Math.hypot(x-wcTestQuarterCenter[0],z-wcTestQuarterCenter[1])<105;
window.wcTestQuarterDecor=wcTestQuarterAfter;
window.wcTestQuarterWithin=0;window.wcTestQuarterActive=0;
function wcTestQuarterWeight(x,z){return wcTestQuarterEnabled?1-smoothstepReal(80,105,Math.hypot(x-wcTestQuarterCenter[0],z-wcTestQuarterCenter[1])):0;}
function realDay(t,mode){''')
    one('let hour=realHour(t),h=mode===1?18.1:hour,angle=(h-6)*TAU/24,alt=Math.sin(angle);', '''let hour=realHour(t);if(window.wcTestQuarterWithin>.001&&(wcTestQuarterPhase==='night'||wcTestQuarterPhase==='day')){hour=wcTestQuarterPhase==='night'?22:12;mode=2;}let h=mode===1?18.1:hour,angle=(h-6)*TAU/24,alt=Math.sin(angle);''')
    one('return {hour,level,sun,horizon,zenith};','''if(window.wcTestQuarterActive>.001){const n=wcLocalStreetNight(level,hour)*window.wcTestQuarterActive;horizon=horizon.map((v,i)=>mix(v,[.057,.073,.105][i],n));zenith=zenith.map((v,i)=>mix(v,[.011,.020,.051][i],n));}return {hour,level,sun,horizon,zenith};''')
    one('spawn.splice(0,2,...wcLocalMetadata.spawn);','spawn.splice(0,2,...(wcTestQuarterEnabled?wcTestQuarterCenter:wcLocalMetadata.spawn));')
    one('render=function(){if(!activated||roomAt){wcGeoCarProbeSuspend();geoY=0;return oldRender();}', 'render=function(){if(!activated||roomAt){window.wcTestQuarterWithin=window.wcTestQuarterActive=0;if(U.wcTestQuarter)gl.uniform1f(U.wcTestQuarter,0);wcGeoCarProbeSuspend();geoY=0;return oldRender();}')
    one('const p=car||player,light=realDay(worldClock(),rainMode),sky=light.horizon;', '''const p=car||player;window.wcTestQuarterWithin=wcNewCity?wcTestQuarterWeight(p.x,p.z):0;window.wcTestQuarterActive=wcTestQuarterAfter?window.wcTestQuarterWithin:0;if(U.wcTestQuarter)gl.uniform1f(U.wcTestQuarter,window.wcTestQuarterActive);const light=realDay(worldClock(),rainMode),sky=light.horizon;
 if(wcTestQuarterEnabled)window.wcTestQuarterQA={active:window.wcTestQuarterActive,within:window.wcTestQuarterWithin,phase:wcTestQuarterPhase,position:[p.x,p.z],camera:{eye:c.e.slice(),target:c.t.slice()},loaded:tiles.size,people:wcGeoPedestrians.length,cars:cars.length,level:light.level,hour:light.hour,quality,fps};''')
    # Existing real light pool meshes and actual source-car collision size/heading;
    # bounded to six closest actual moving vehicles, not fake traffic lights.
    one('function wcLocalNightPools(p,day,hour){', '''function wcTestQuarterVehiclePools(p,day,hour){
 const strength=wcLocalStreetNight(day,hour)*window.wcTestQuarterActive;if(strength<.01)return;
 const list=ccIVLightCars(cars,p,car,6);gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE);gl.depthMask(false);
 try{for(const {o,fade} of list){if(o.cc93Wreck===2)continue;const on=o===car?!!extra?.lights:o.mode==='traffic';if(!on)continue;const dl=damageLevels(o),dx=Math.sin(o.a),dz=Math.cos(o.a),half=Math.max(.8,(o.d||4)/2),side=Math.min(.70,(o.w||1.8)*.29),k=fade*strength;
 for(const sign of [-1,1]){const xx=o.x+Math.cos(o.a)*side*sign,zz=o.z-Math.sin(o.a)*side*sign;
 if(dl[0]<3){const x=xx+dx*(half+5.0),z=zz+dz*(half+5.0);geoY=heightAt(x,z);draw(beamMesh,x,0,z,o.a,[k*.92,k*.86,k*.65],[1.30,1,5.2]);}
 if(dl[1]<3){const x=xx-dx*(half+.95),z=zz-dz*(half+.95);geoY=heightAt(x,z);draw(beamMesh,x,0,z,o.a,[k*.32,k*.025,k*.014],[.55,1,1.35]);}
 }} }finally{geoY=0;gl.depthMask(true);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.disable(gl.BLEND);}
}
function wcLocalNightPools(p,day,hour){''')
    one('const near=lamps.slice(8,22).filter(o=>o.d<48);','const near=(window.wcTestQuarterActive>.001?lamps.slice(0,12):lamps.slice(8,22)).filter(o=>o.d<48);')
    one('const radius=Math.max(.65,Math.min(4.8,(o.y-o.base)*WC_LOCAL_POOL_CONE_RADIUS));','const radius=Math.max(.65,Math.min(4.8+.4*window.wcTestQuarterActive,(o.y-o.base)*WC_LOCAL_POOL_CONE_RADIUS*(1+.12*window.wcTestQuarterActive)));')
    one('if(wcLocalWorld)wcLocalNightPools(p,light.level,light.hour);drawGeoRamps(p);','if(wcLocalWorld)wcLocalNightPools(p,light.level,light.hour);if(wcTestQuarterAfter)wcTestQuarterVehiclePools(p,light.level,light.hour);drawGeoRamps(p);')
    one("if(o.braking||o.mode==='traffic'&&o.v<.25)for(let s of [-1,1])", "if(o.braking||o.mode==='traffic'&&o.v<.25||window.wcTestQuarterActive>.001&&wcLocalStreetNight(realDay(worldClock(),rainMode).level,realDay(worldClock(),rainMode).hour)>.5&&(o===car?extra?.lights:o.mode==='traffic'))for(let s of [-1,1])")
    # Existing geometrical real road drains/manholes/utility plates and leaf litter,
    # modestly closer spacing only on source segments in the chosen quarter.
    one('for(;carry<L;carry+=17.5){yield;const x=A[0]+ux*carry,z=A[1]+uz*carry,k=Math.round(x/5)', 'for(;carry<L;carry+=window.wcTestQuarterDecor&&window.wcTestQuarterContains((A[0]+B[0])*.5,(A[1]+B[1])*.5)?13.5:17.5){yield;const x=A[0]+ux*carry,z=A[1]+uz*carry,k=Math.round(x/5)')
    # Current source façade geometries and architectural decor continue to be
    # used. Add one slim rooftop aerial/rail detail to eligible roofs only, never
    # an artificial building or collision change. Existing per-frame budget covers it.
    one('if(v===0&&(f===1||f===4||f===5||f===6||f===7)&&h>8&&q<2){', '''if(window.wcTestQuarterDecor&&window.wcTestQuarterContains(part.x,part.z)&&h>9&&!part.podium){
  if(q===0||q===2){band(1+.05/h,.14/h,metal,33.7);}
  if(q===1){const x=.23,z=-.23; b.box(x,1,z,.045/part.w,.80/h,.045/part.d,metal,33.7);b.box(x,1+.69/h,z,.40/part.w,.035/h,.035/part.d,metal,33.7);}
 }
 if(v===0&&(f===1||f===4||f===5||f===6||f===7)&&h>8&&q<2){''')
    one("Math.round(part.d*4)].join(':');", "Math.round(part.d*4),window.wcTestQuarterDecor&&window.wcTestQuarterContains(part.x,part.z)?1:0].join(':');")
    return source
