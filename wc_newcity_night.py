"""Approved test-night lighting port for expanded New City only.
Preserves ordinary day clock, Classic and family behavior, source geometry and bounded lamps/traffic lights.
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
    one('n=wcPhotoPerturb(n,nr.rg,(1.-smoothstep(7.,38.,length(eye-P)))*(wcScannedRoad||wcScannedWalk?.74:.46));', '''n=wcPhotoPerturb(n,nr.rg,(1.-smoothstep(7.,38.,length(eye-P)))*(wcScannedRoad||wcScannedWalk?.74:mix(.46,.79,wcTestQuarter*wcStreetNight)));''')
    one('roughness=mix(roughness,urbanRoad?.24:.42,film);','if(urbanRoad)film=max(film,wcTestQuarter*wcStreetNight*.16);roughness=mix(roughness,urbanRoad?.24:.42,film);')
    # Approved effect follows the real New City clock; no forced phase or spawn.
    one('function realDay(t,mode){', '''const wcTestQuarterQuery=new URLSearchParams(location.search);
const wcTestQuarterEnabled=wcTestQuarterQuery.get('world')==='newcity';
const wcTestQuarterAfter=wcTestQuarterEnabled;
window.wcTestQuarterWithin=0;window.wcTestQuarterActive=0;window.wcNewNightStrength=0;
function realDay(t,mode){''')
    one('return {hour,level,sun,horizon,zenith};','''if(window.wcTestQuarterActive>.001){const n=wcLocalStreetNight(level,hour)*window.wcTestQuarterActive;horizon=horizon.map((v,i)=>mix(v,[.057,.073,.105][i],n));zenith=zenith.map((v,i)=>mix(v,[.011,.020,.051][i],n));}return {hour,level,sun,horizon,zenith};''')
    one('render=function(){if(!activated||roomAt){wcGeoCarProbeSuspend();geoY=0;return oldRender();}', 'render=function(){if(!activated||roomAt){window.wcTestQuarterWithin=window.wcTestQuarterActive=window.wcNewNightStrength=0;if(U.wcTestQuarter)gl.uniform1f(U.wcTestQuarter,0);wcGeoCarProbeSuspend();geoY=0;return oldRender();}')
    one('const p=car||player,light=realDay(worldClock(),rainMode),sky=light.horizon;', '''const p=car||player;window.wcTestQuarterWithin=wcNewCity&&wcTestQuarterEnabled?1:0;window.wcTestQuarterActive=wcTestQuarterAfter?window.wcTestQuarterWithin:0;if(U.wcTestQuarter)gl.uniform1f(U.wcTestQuarter,window.wcTestQuarterActive);const light=realDay(worldClock(),rainMode),sky=light.horizon;window.wcNewNightStrength=wcLocalStreetNight(light.level,light.hour)*window.wcTestQuarterActive;''')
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
    one("if(o.braking||o.mode==='traffic'&&o.v<.25)for(let s of [-1,1])", "if(o.braking||o.mode==='traffic'&&o.v<.25||window.wcNewNightStrength>.5&&(o===car?extra?.lights:o.mode==='traffic'))for(let s of [-1,1])")
    return source
