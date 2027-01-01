"""V49 remaster: bounded procedural microfacet pass; original shader fallback."""
import json

ANCHOR = 'col*=mix(vec3(.60,.69,.79),vec3(1.),vis);'
IV_ANCHOR = 'col*=mix(vec3(.50,.62,.75),vec3(1.),vis);'
MATERIAL_PASS = r'''
// CC50: procedural roughness, micro-normal and GGX/Schlick direct reflection.
if(dist<95. && light>.10 && interiorLight<.5){
 float rough=-1.,metal=0.,bump=0.;
 if(M>.5&&M<1.5){rough=.78;bump=.095;}
 else if(M>2.5&&M<3.5){rough=.29;bump=.012;}
 else if(M>8.5&&M<9.5){rough=.69;bump=.075;}
 else if(M>31.5&&M<32.5){rough=.86;bump=.14;}
 else if(M>33.2&&M<33.4){rough=.84;bump=.12;}
 else if(M>=33.4&&M<33.6){rough=.72;bump=.08;}
 else if(M>=33.6&&M<33.8){rough=.37;metal=.65;bump=.035;}
 if(rough>0.){
  float fade=1.-smoothstep(35.,95.,dist);
  float detail=1.-smoothstep(8.,38.,dist);
  vec3 mn=n;
  if(detail>.01){
   vec3 tangent=normalize(cross(abs(n.y)>.9?vec3(0.,0.,1.):vec3(0.,1.,0.),n));
   vec3 bitangent=cross(n,tangent),wp=mod(P,vec3(64.));
   vec2 uv=vec2(dot(wp,tangent),dot(wp,bitangent))*9.;
   float h=noise2(uv);
   float hu=noise2(uv+vec2(.31,0.))-h,hv=noise2(uv+vec2(0.,.31))-h;
   mn=normalize(n+(tangent*hu+bitangent*hv)*bump*detail*(1.-wet*.65));
   rough+=(h-.5)*.16*detail;
  }
  // IV: scale-aware facade weathering and contact darkening, no texture downloads.
  if(M>33.2&&M<33.8&&abs(n.y)<.65){
   vec2 wall=vec2(mod(abs(n.x)>.5?P.z:P.x,128.),P.y);
   float runoff=noise2(wall*vec2(2.4,.15))*noise2(wall*vec2(.65,.31));
   float baseDamp=1.-smoothstep(.1,1.3,P.y);
   float age=(1.-smoothstep(25.,65.,dist));
   col*=1.-age*(.13*runoff+.16*baseDamp);
   rough+=.08*runoff*age;
   // IV: staggered masonry joints on stone only, filtered by screen footprint.
   if(M>=33.4&&M<33.6){
    vec2 brick=wall/vec2(.60,.30);
    brick.x+=.5*mod(floor(brick.y),2.);
    vec2 cell=fract(brick);
    vec2 edge=min(cell,1.-cell);
    float footprint=max(.012,dist*.0018);
    float joint=1.-smoothstep(.025,.025+footprint,min(edge.x*2.,edge.y));
    float nearWall=1.-smoothstep(8.,30.,dist);
    col*=1.-joint*.18*nearWall;
    rough+=joint*.07*nearWall;
   }
  }
  // IV: fine asphalt aggregate and wet patch variation, fading before distant aliasing.
  if(M>.5&&M<1.5&&n.y>.85&&dist<32.){
   float roadDetail=1.-smoothstep(7.,32.,dist);
   float aggregateFade=1.-smoothstep(4.,16.,dist);
   vec2 roadUV=mod(P.xz,64.);
   float aggregate=.5;
   if(aggregateFade>.01)aggregate=noise2(roadUV*18.);
   float wcWetPatch=noise2(roadUV*.45);
   col*=1.+aggregateFade*(aggregate-.5)*.09-roadDetail*(.04+.06*wet)*wcWetPatch;
   rough+=aggregateFade*(aggregate-.5)*.12;
  }
  // IV: painted metal panel variation and subtle horizontal concrete weathering.
  if(M>=33.6&&M<33.8&&abs(n.y)<.65&&dist<28.){
   float panelFade=1.-smoothstep(6.,28.,dist);
   float axis=abs(n.x)>.5?P.z:P.x;
   float panel=noise2(vec2(floor(axis/1.2),floor(P.y/2.95)));
   col*=1.+(panel-.5)*.10*panelFade;
   rough+=(panel-.5)*.10*panelFade;
  }
  if(M>33.2&&M<33.4&&abs(n.y)<.65&&dist<24.){
   float plasterFade=1.-smoothstep(5.,24.,dist);
   float grain=noise2(vec2(mod(abs(n.x)>.5?P.z:P.x,64.),mod(P.y,64.))*14.);
   col*=1.+(grain-.5)*.075*plasterFade;
   rough+=(grain-.5)*.08*plasterFade;
  }
  // IV terrain and masonry: distance-filtered material variation.
  if(M>31.5&&M<32.5&&n.y>.35){
   vec2 terrainUV=mod(P.xz,128.);
   float terrainFade=1.-smoothstep(20.,65.,dist);
   float soil=noise2(terrainUV*.42);
   // PIXEL #5: fade fine grass detail sooner than broad soil colour.
   float bladeFade=1.-smoothstep(8.,30.,dist);
   float blades=.5;
   if(bladeFade>.01)blades=noise2(terrainUV*8.);
   col*=1.+terrainFade*(soil-.5)*.24+bladeFade*(blades-.5)*.08;
   rough+=terrainFade*(soil-.5)*.12;
  }
  if(M>=33.4&&M<33.6&&abs(n.y)<.65){
   vec2 stoneUV=vec2(abs(n.x)>.5?P.z:P.x,P.y);
   vec2 course=stoneUV/vec2(.60,.30);
   course.x+=.5*mod(floor(course.y),2.);
   float stoneTint=noise2(floor(course)*.73);
   col*=1.+(stoneTint-.5)*.19*(1.-smoothstep(12.,42.,dist));
  }
  // IV multi-scale facade and road surface shading.
  if(M>33.2&&M<33.8&&abs(n.y)<.65){
   vec2 worldWall=vec2(abs(n.x)>.5?P.z:P.x,P.y);
   float macroFade=1.-smoothstep(40.,65.,dist);
   // Include the perpendicular world coordinate to distinguish parallel facades.
   float planeOffset=abs(n.x)>.5?P.x:P.z;
   float variation=noise2(worldWall*.19+vec2(planeOffset*.071,planeOffset*.043));
   // PIXEL #5: vary facade tint per storey, blending across floor boundaries.
   float storey=P.y/3.;
   float storeyIndex=floor(storey);
   vec2 facadeSeed=floor(P.xz/12.);
   float storeyTint=mix(noise2(facadeSeed+vec2(storeyIndex*.37,storeyIndex*.71)),noise2(facadeSeed+vec2((storeyIndex+1.)*.37,(storeyIndex+1.)*.71)),smoothstep(.85,1.,fract(storey)));
   col*=1.+(storeyTint-.5)*.12*(1.-smoothstep(20.,50.,dist));
   float streak=noise2(worldWall*vec2(1.7,.09));
   float floorBand=1.-smoothstep(.025,.11+dist*.002,abs(fract(P.y/3.)-.5));
   col*=1.+macroFade*((variation-.5)*.22-(streak-.5)*.10-floorBand*.035);
   rough+=macroFade*(variation-.5)*.13;
  }
  if(M>.5&&M<1.5&&n.y>.85){
   vec2 roadWorld=mod(P.xz,128.);
   float patchWet=smoothstep(.35,.72,noise2(roadWorld*.32));
   float wetSurface=clamp(wet*(.45+.55*patchWet),0.,1.);
   col*=1.-wetSurface*.16;
   rough=mix(rough,rough*.65,wetSurface);
  }
  // IV: analytic hemispherical irradiance. Unlike direct sun, indirect light
  // remains visible inside the sun shadow; ground bounce warms vertical surfaces.
  float skyExposure=clamp(mn.y*.5+.5,0.,1.);
  vec3 diffuseSky=max(vec3(0.),atmosphere(vec3(0.,1.,0.)));
  vec3 diffuseHorizon=max(vec3(0.),atmosphere(vec3(1.,0.,0.)));
  vec3 skyIrradiance=mix(diffuseHorizon,diffuseSky,skyExposure);
  vec3 groundBounce=vec3(.19,.16,.12)*(.35+.65*light)*(1.-wet*.45);
  vec3 irradiance=skyIrradiance*skyExposure+groundBounce*(1.-skyExposure);
  float nearContact=1.;
  if(abs(n.y)<.65&&M>33.2&&M<33.8)nearContact=mix(.72,1.,smoothstep(.05,1.4,max(0.,P.y)));
  vec3 diffuseAlbedo=clamp(C*tint,0.,1.)*(1.-metal*.85);
  float indirectWeight=(.12+.18*(1.-clamp(vis,0.,1.)))*light*fade*nearContact;
  col+=min(vec3(.19),diffuseAlbedo*irradiance*indirectWeight);
  rough=clamp(mix(rough,max(.24,rough*.48),wet*.78),.24,.96);
  vec3 v=(eye-P)/max(.001,dist),l=sunDirection;
  vec3 hs=v+l;vec3 hv=hs/max(.001,length(hs));
  float nv=clamp(dot(mn,v),.02,1.),nl=clamp(dot(mn,l),0.,1.),nh=clamp(dot(mn,hv),0.,1.);
  float vh=clamp(dot(v,hv),0.,1.);
  float a=rough*rough,a2=a*a,den=nh*nh*(a2-1.)+1.;
  float distribution=a2/max(.003,3.14159*den*den);
  float k=(rough+1.)*(rough+1.)*.125;
  float geometry=(nv/(nv*(1.-k)+k))*(nl/(nl*(1.-k)+k));
  vec3 f0=mix(vec3(.04),clamp(C*tint,0.,1.),metal);
  vec3 fresnel=f0+(1.-f0)*pow(1.-vh,5.);
  vec3 spec=min(vec3(.65),distribution*geometry*fresnel/max(.08,4.*nv*max(nl,.02)));
  col+=spec*nl*light*vis*fade*vec3(1.,.96,.89)*.65;
  // IV: analytic sky/ground environment lighting, roughness-filtered.
  // No scene capture: reflections represent the sky, not nearby geometry.
  vec3 r=reflect(-v,mn);
  float horizon=smoothstep(-.16,.65,r.y);
  vec3 skyEnv=atmosphere(normalize(mix(r,vec3(0.,1.,0.),rough*rough*.55)));
  vec3 groundEnv=vec3(.16,.145,.12)*(.25+.75*light);
  vec3 env=mix(groundEnv,skyEnv,horizon);
  vec3 envF=f0+(max(vec3(1.-rough),f0)-f0)*pow(1.-nv,5.);
  float envWeight=(1.-rough*.72)*(.25+.75*light)*fade;
  float reflectionOcclusion=mix(.45,1.,clamp(vis,0.,1.))*nearContact;
  col+=min(vec3(.32),max(vec3(0.),env)*envF*envWeight*reflectionOcclusion);
  // Preserve diffuse energy on metal and wet grazing surfaces.
  col*=1.-fade*clamp(metal*.22+wet*.08*pow(1.-nv,3.),0.,.30);
 }
}
'''

WINDOW_ANCHOR = "if(M>4.1&&M<4.4){vec2 pane=vec2(abs(n.x)>.5?P.z:P.x,P.y);float seed=hash2(floor(pane/vec2(2.4,2.7))+floor(P.xz*.07));float night=1.-smoothstep(.25,.68,light);float blinds=smoothstep(.22,.31,fract(P.y*8.5));vec3 room=mix(vec3(.82,.52,.22),vec3(.58,.68,.77),step(.82,seed));col=mix(col,room*(.73+.27*blinds),step(.56,seed)*night*.87);if(seed<.19)col*=.85;}"
WINDOW_PASS = r'''
if(M>4.1&&M<4.4){
 float seed=clamp((M-4.11)/.27,0.,1.);
 float night=1.-smoothstep(.24,.66,light);
 float threshold=.23+.59*seed;
 // INFINITY 12.2: stable dark apartments even at full night.
 float occupied=smoothstep(threshold-.045,threshold+.045,night)*(1.-step(.72,seed));
 vec3 v=(eye-P)/max(.001,dist);
 float fresnel=.04+.86*pow(1.-clamp(abs(dot(v,n)),0.,1.),5.);
 float axis=abs(n.x)>.5?P.z:P.x;
 vec2 uv=vec2(mod(axis,64.),mod(P.y,64.));
 float closeDetail=1.-smoothstep(10.,45.,dist);
 float pleat=.5+.5*cos(uv.x*33.+seed*19.);
 float blinds=.5+.5*cos(uv.y*63.+seed*11.);
 float fabric=mix(pleat,blinds,step(.58,seed));
 float curtain=mix(1.,.72+.28*fabric,closeDetail*step(.22,seed)*step(seed,.80));
 vec3 warm=mix(vec3(.77,.49,.25),vec3(.82,.77,.66),step(.53,seed));
 float brightness=mix(.48,1.,fract(seed*17.));
 vec3 inside=mix(vec3(.018,.022,.028),warm*brightness*curtain,occupied);
 vec3 reflected=atmosphere(reflect(-v,n));
 vec3 glazing=mix(inside,reflected*(.68+.32*light),fresnel);
 float frameShade=1.-smoothstep(.015,.10+dist*.002,min(fract(uv.y/2.7),1.-fract(uv.y/2.7)));
 glazing*=1.-frameShade*.10*closeDetail;
 float dirt=noise2(uv*5.)*closeDetail;
 glazing*=1.-dirt*.08;
 float daylightGlass=(.28+.46*fresnel)*(.65+.35*closeDetail);
 col=mix(col,glazing,clamp(night*.78+daylightGlass*(1.-night),0.,.92));
}
'''
PANE_ANCHOR = "const glazing=(f,i,side)=>"
PANE_SETUP = "const cc50Pane=(f,i,side,axis)=>{let a=Math.sin(x*.071+z*.13+f*1.71+i*2.39+side*1.13+axis*4.19)*43758.5453;return 4.11+.27*(a-Math.floor(a));};"
PANE_GLASS = "glazing(f,i,side),4.2"

def apply(html: bytes) -> bytes:
    """Apply only to compatible V49 shader; safe no-op for unexpected anchors."""
    compatible = [a for a in (ANCHOR, IV_ANCHOR) if html.count(a.encode()) == 1]
    if len(compatible) != 1:
        print('CC50 materials disabled: incompatible shadow anchor', flush=True)
        return html
    anchor = compatible[0]
    anchors = [b'const fs=`', b'function cc44ShaderSource(',
               b'if(!gl.getShaderParameter(a,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(a));return a}',
               anchor.encode()]
    if any(html.count(a) != 1 for a in anchors):
        print('CC50 materials disabled: incompatible shader anchors', flush=True)
        return html
    living = (html.count(WINDOW_ANCHOR.encode()) == 1 and
              html.count(PANE_ANCHOR.encode()) == 1 and html.count(PANE_GLASS.encode()) == 2)
    if living:
        html=html.replace(PANE_ANCHOR.encode(), (PANE_SETUP+PANE_ANCHOR).encode(), 1)
        html=html.replace(PANE_GLASS.encode(), b'glazing(f,i,side),cc50Pane(f,i,side,0)', 1)
        html=html.replace(PANE_GLASS.encode(), b'glazing(f,i,side),cc50Pane(f,i,side,1)', 1)
    window_hook = ('fs=fs.replace('+json.dumps(WINDOW_ANCHOR)+','+json.dumps(WINDOW_PASS)+');\n') if living else ''
    material_pass = MATERIAL_PASS
    if b'wcUrbanBRDF(' in html:
        # Dedicated urban shading already contains GGX, weather and normal detail.
        material_pass = material_pass.replace(
            'if(dist<95. && light>.10 && interiorLight<.5){',
            'if(dist<95. && light>.10 && interiorLight<.5 && !(M>.5&&M<1.5) && !(M>31.5&&M<32.5) && !(M>=33.2&&M<33.6)){', 1)
    hook = ('const cc50BaseFS=fs;\n'
            'if(new URLSearchParams(location.search).get("materials")!=="legacy"){'
            'fs=fs.replace('+json.dumps(anchor)+','+json.dumps(anchor+'\n'+material_pass)+');\n'
            +window_hook+'}\n'
            'window.cc50MaterialRenderer=fs===cc50BaseFS?"legacy":"microfacet";\n')
    fallback = ('if(!gl.getShaderParameter(a,gl.COMPILE_STATUS)&&t===gl.FRAGMENT_SHADER&&fs!==cc50BaseFS){'
                'console.warn("CC50 materials fallback:",gl.getShaderInfoLog(a));fs=cc50BaseFS;'
                'window.cc50MaterialRenderer="legacy";gl.shaderSource(a,cc44ShaderSource(fs,true,cc44Backend.modern,'
                '!!(preciseFragments&&preciseFragments.precision>0)));gl.compileShader(a);}'
                'if(!gl.getShaderParameter(a,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(a));return a}')
    return (html.replace(anchors[0], b'let fs=`',1)
            .replace(anchors[1],hook.encode()+anchors[1],1)
            .replace(anchors[2],fallback.encode(),1))
