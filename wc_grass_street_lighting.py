"""Preserve local street illumination on scanned and procedural grass."""
# Grass shades are assigned after the ordinary street-lamp loop. Retain the
# existing direct light attenuation until the unlit grass albedo is known.
# The separate general-light list may contain the same poles: use max instead
# of summing the duplicate direct and soft pools for grass.
PAIRS = (
    (b'if(interiorLight<.5&&M<39.5){for(int li=0;li<8;li++){',
        b'bool wcGrassMaterial=M>5.5&&M<6.5;float wcGrassLamp=0.;vec3 wcGrassLampBase=wcFaceAlbedo;if(interiorLight<.5&&M<39.5){for(int li=0;li<8;li++){'),
    (b'col+=wcFaceAlbedo*vec3(1.,.72,.38)*wcLamp[li].w*cone*max(0.,dot(n,L))*16./(1.+len*len);',
        b'if(wcGrassMaterial){wcGrassLamp+=wcLamp[li].w*cone*max(0.,dot(n,L))*16./(1.+len*len);}else col+=wcFaceAlbedo*vec3(1.,.72,.38)*wcLamp[li].w*cone*max(0.,dot(n,L))*16./(1.+len*len);'),
    (b'if(wcFacGrass){col=C*(.88+.20*tuft)*light;}',
        b'if(wcFacGrass){wcGrassLampBase=C*(.88+.20*tuft);col=wcGrassLampBase*light;}'),
    (b'col=mix(live,dead,decay)*(.82+.31*mix(.5,fine,nearGrass))*light;',
        b'wcGrassLampBase=mix(live,dead,decay)*(.82+.31*mix(.5,fine,nearGrass));col=wcGrassLampBase*light;'),
    (b'col=wcGrassCard?wcLeafBase*vec3(1.10,1.17,1.06)*(.81+.22*tuft)*light:C*wcSurfaceTint*(.81+.22*tuft)*light;',
        b'wcGrassLampBase=wcGrassCard?wcLeafBase*vec3(1.10,1.17,1.06)*(.81+.22*tuft):C*wcSurfaceTint*(.81+.22*tuft);col=wcGrassLampBase*light;'),
    (b'col=mix(col,C*clamp(wcGrassL/.515,.66,1.32)*light,fade*.63);',
        b'vec3 wcGrassScan=C*clamp(wcGrassL/.515,.66,1.32);col=mix(col,wcGrassScan*light,fade*.63);if(wcGrassMaterial)wcGrassLampBase=mix(wcGrassLampBase,wcGrassScan,fade*.63);'),
    (b'vec3 sourceGrass=grassBase*clamp(gL/.52,.60,1.42)*light;\n col=mix(col,sourceGrass,fade*.84);',
        b'vec3 wcGrassScan=grassBase*clamp(gL/.52,.60,1.42);vec3 sourceGrass=wcGrassScan*light;\n col=mix(col,sourceGrass,fade*.84);if(wcGrassMaterial)wcGrassLampBase=mix(wcGrassLampBase,wcGrassScan,fade*.84);'),
    (b'col*=1.+(ivTexValue-.5)*ivTexStrength*ivTextureFade;',
        b'col*=1.+(ivTexValue-.5)*ivTexStrength*ivTextureFade;if(wcGrassMaterial)wcGrassLampBase*=1.+(ivTexValue-.5)*ivTexStrength*ivTextureFade;'),
    # The optional ivSceneLights pool can contain the same poles as wcLamp.
    # Combine the two grass contributions with a max, never add them twice.
    (b'col+=clamp(wcFaceAlbedo*wcSurfaceTint,0.,1.)*min(ivLightSum,vec3(.55))*(1.-smoothstep(35.,55.,dist));\n}',
        b'if(wcGrassMaterial){col+=max(wcGrassLampBase*vec3(1.,.72,.38)*wcGrassLamp,clamp(wcFaceAlbedo*wcSurfaceTint,0.,1.)*min(ivLightSum,vec3(.55))*(1.-smoothstep(35.,55.,dist)));}else col+=clamp(wcFaceAlbedo*wcSurfaceTint,0.,1.)*min(ivLightSum,vec3(.55))*(1.-smoothstep(35.,55.,dist));\n}else if(wcGrassMaterial&&wcGrassLamp>0.)col+=wcGrassLampBase*vec3(1.,.72,.38)*wcGrassLamp;'),
)

def apply(source):
    for old,new in PAIRS:
        if source.count(old)!=1:
            raise RuntimeError('grass street lamp anchor '+repr(old[:100])+': '+str(source.count(old)))
        source=source.replace(old,new,1)
    return source
