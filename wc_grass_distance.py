"""Smooth distance-only alpha on the added far grass ring; no other material."""
PAIRS = (
    (b'draw(key,x,z,ground,tier=2,marks=null){', b'draw(key,x,z,ground,tier=2,marks=null,cam=null){'),
    (b'wcGrassClassic.draw(regionWorld,p.x,p.z,regionWorld.wcGround,quality,wcTireRuntime)', b'wcGrassClassic.draw(regionWorld,p.x,p.z,regionWorld.wcGround,quality,wcTireRuntime,c)'),
    (b'return t?.wcGround?t.wcGround(x,z):null;},quality);', b'return t?.wcGround?t.wcGround(x,z):null;},quality,null,c);'),
    (b'uniform vec2 cc45Fade;', b'uniform vec2 cc45Fade;uniform vec4 wcGrassFade;'),
    (b"'cc45Fade','scuff'", b"'cc45Fade','wcGrassFade','scuff'"),
    (b'gl_FragColor=vec4(wcP4HDR>.5?wcP4Linear(outc):ccIVGrade(outc),(wcP3Capture>.5&&M>6.5&&M<7.5)?.25:1.);}',
     b'''float wcGrassAlpha=(wcP3Capture>.5&&M>6.5&&M<7.5)?.25:1.;
    if(wcGrassFade.w>0.&&M>6.25&&M<6.46){wcGrassAlpha*=1.-smoothstep(wcGrassFade.z,wcGrassFade.w,length(P.xz-wcGrassFade.xy));if(wcGrassAlpha<=.001)discard;}
    gl_FragColor=vec4(wcP4HDR>.5?wcP4Linear(outc):ccIVGrade(outc),wcGrassAlpha);}'''),
)

def apply(source):
    for old,new in PAIRS:
        if source.count(old)!=1:
            raise RuntimeError('grass fade shader anchor '+repr(old[:100])+': '+str(source.count(old)))
        source=source.replace(old,new,1)
    return source
