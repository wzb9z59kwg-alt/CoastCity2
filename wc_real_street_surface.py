"""Existing Poly Haven scans on authored New City road and curb geometry."""
EDITS=[
 (b'float shadowDepth(vec4 t)',b'''// Street-only wrapped atlas coordinates must not create spurious seams.
vec2 wcStreetAtlasScale(){return ivMaterialsOn>3.5?vec2(.25):vec2(.5,ivMaterialsOn>2.5?.25:.5);}
vec3 wcStreetPhoto(sampler2D img,vec2 uv,float tile,float distance){
 vec2 at=wcPhotoUV(uv,tile);
 #ifdef WC_STREET_GRAD
 vec2 gain=wcStreetAtlasScale()*.9765625;
 return textureGrad(img,at,dFdx(uv)*gain,dFdy(uv)*gain).rgb;
 #else
 vec2 f=fract(uv),edge=min(f,1.-f);
 float nearEdge=1.-smoothstep(.012,.065,min(edge.x,edge.y));
 float mipBias=-6.*nearEdge*(1.-smoothstep(8.,22.,distance));
 return texture2D(img,at,mipBias).rgb;
 #endif
}
float shadowDepth(vec4 t)'''),
 (b"return '#version 300 es\\n'+s;",b"return '#version 300 es\\n#define WC_STREET_GRAD 1\\n'+s;"),
 (b'vec3 realAlbedo=wcPhotoColor(texuv,tile),nr=wcPhotoNormalRough(texuv,tile);',b'vec3 realAlbedo=wcStreetScan?wcStreetPhoto(ivMaterialA,texuv,tile,length(eye-P)):wcPhotoColor(texuv,tile),nr=wcStreetScan?wcStreetPhoto(ivMaterialB,texuv,tile,length(eye-P)):wcPhotoNormalRough(texuv,tile);'),
 (b'bool urbanPaving=(M>.5&&M<1.5)||wcScannedWalk||wcScannedJoint;',b'''bool wcScannedCurbTop=M>=9.546875&&M<=9.578125&&interiorLight<.5;
bool wcScannedCurbFace=M>=9.703125&&M<=9.734375&&interiorLight<.5;
bool wcStreetScan=wcScannedRoad||wcScannedWalk||wcScannedJoint||wcScannedCurbTop||wcScannedCurbFace;
bool urbanPaving=(M>.5&&M<1.5)||wcScannedWalk||wcScannedJoint||wcScannedCurbTop||wcScannedCurbFace;'''),
 (b'vec2 texuv=uv/(urbanRoad?3.0:urbanBrick?2.45:1.75);',b'vec2 texuv=uv/(wcScannedRoad?1.85:wcScannedCurbTop||wcScannedCurbFace?.85:wcScannedWalk||wcScannedJoint?1.30:urbanRoad?3.0:urbanBrick?2.45:1.75);'),
 (b''' }else if(wcScannedRoad||wcScannedWalk||wcScannedJoint){
 // Actual source scan grain, normalized toward the cool neutral paving of the
 // approved street. Physical slab cuts/curbs still come from geometry.
 float sourceL=dot(realAlbedo,vec3(.2126,.7152,.0722));
 vec3 neutralScan=mix(realAlbedo,vec3(sourceL),wcScannedRoad?.65:.82);
 float scaleL=wcScannedRoad?1.12:wcScannedJoint?.72:1.10;
 float macro= .93+.13*noise2(P.xz*.19);
 col=mix(col,clamp(neutralScan*scaleL*macro,0.,1.),fade*.97);
 wcFaceAlbedo=col;
 }else''',b''' }else if(wcStreetScan){
 // Same authored source atlas samples: preserve aggregate and concrete grain
 // rather than adding procedural cracks. The 2.2m slabs, true joints and curb
 // outlines retain every original vertex and physical shape.
 float sourceL=dot(realAlbedo,vec3(.2126,.7152,.0722));
 float slabL=dot(C,vec3(.2126,.7152,.0722));
 float contrast=wcScannedRoad?1.12:wcScannedJoint?1.35:1.70;
 float baseL=wcScannedRoad?.335:wcScannedJoint?.31:wcScannedCurbTop?.56:wcScannedCurbFace?.40:.53;
 float referenceL=wcScannedRoad?.35:.523;
 float grain=baseL+(sourceL-referenceL)*contrast;
 // Stable source slab tint and broad weathering; no false joints on road.
 float slabTint=wcScannedRoad?1.:clamp(1.+(slabL-.52)*.48,.91,1.08);
 float macro=.93+.13*noise2(P.xz*.19);
 vec3 scan=vec3(grain)+(realAlbedo-vec3(sourceL))*(wcScannedRoad?.18:.26);
 col=mix(col,clamp(scan*slabTint*macro,0.,1.),fade*.97);
 wcFaceAlbedo=col;
 }else'''),
 (b'*(wcScannedRoad||wcScannedWalk?.74:.46));',b'*(wcScannedRoad?.82:wcScannedWalk?.74:wcScannedCurbTop||wcScannedCurbFace?.52:wcScannedJoint?.38:.46));'),
 (b'roughness=mix(roughness,urbanRoad?.24:.42,film);',b'''if(wcStreetScan&&ivMaterialsOn>1.5){col*=1.-film*(wcScannedRoad?.10:.08);roughness=mix(roughness,max(wcScannedRoad?.30:.40,roughness*.48),film);}
 else roughness=mix(roughness,urbanRoad?.24:.42,film);'''),
 (b'if(M>9.5&&M<10.&&!wcScannedWalk&&!wcScannedJoint){',b'if(M>9.5&&M<10.&&!wcScannedWalk&&!wcScannedJoint&&!wcScannedCurbTop&&!wcScannedCurbFace){'),
 (b'[.59,.57,.53],33.55,from,to);',b'[.59,.57,.53],9.5625,from,to);'),
 (b'[.48,.47,.44],33.5);',b'[.48,.47,.44],wcLocalNewCityActive()?9.71875:33.5);'),
 (b'[.44,.43,.40],33.5);',b'[.44,.43,.40],wcLocalNewCityActive()?9.71875:33.5);'),
]
# Preserve the approved New City night module when it already extended
# the existing normal response anchor. All other material anchors remain exact.
NIGHT_NORMAL_OLD=b'*(wcScannedRoad||wcScannedWalk?.74:mix(.46,.79,wcTestQuarter*wcStreetNight)));'
NIGHT_NORMAL_NEW=b'*(wcScannedRoad?.82:wcScannedWalk?.74:wcScannedCurbTop||wcScannedCurbFace?.52:wcScannedJoint?.38:mix(.46,.79,wcTestQuarter*wcStreetNight)));'
def edits_for_source(source):
    night=b'wcTestQuarter' in source
    return [(NIGHT_NORMAL_OLD,NIGHT_NORMAL_NEW) if night and a==b'*(wcScannedRoad||wcScannedWalk?.74:.46));' else (a,b) for a,b in EDITS]
# Source-baked distant facade bays use repeating UVs across actual building
# walls. Correct mip gradients at their atlas wrap too; same two texture reads,
# identical UV coordinates, glass coverage and physical geometry.
FACADE_ATLAS_OLD=b'vec3 nr=wcPhotoNormalRough(C.xy,11.+bi);tex=wcPhotoColor(C.xy,11.+bi);'
FACADE_ATLAS_NEW=b'vec3 nr=wcStreetPhoto(ivMaterialB,C.xy,11.+bi,distance);tex=wcStreetPhoto(ivMaterialA,C.xy,11.+bi,distance);'
# Require exact anchors; never alter general facade material tags.
def apply(source):
    for a,b in edits_for_source(source):
        if source.count(a)!=1:raise RuntimeError('source street material anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    if source.count(FACADE_ATLAS_OLD)!=1:raise RuntimeError('source facade atlas sampling anchor')
    from wc_far_street_detail import apply as far_street_detail
    return far_street_detail(source.replace(FACADE_ATLAS_OLD,FACADE_ATLAS_NEW,1))
