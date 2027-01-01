"""Bounded genuine resident geographic reflection; no source model or world geometry edits."""
from pathlib import Path
JS=Path(__file__).with_suffix('.js').read_bytes()
def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('geo reflection anchor '+repr(a)+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b'if(M>2.5&&M<3.5)ivRw=.32;',b'''if(ivProbeOn>1.5){
     // UV source paint only; preserve untouched tires, lamps and body trim.
     if(wcTexCar&&wcTexCarPane)ivRw=.49;
     else if(wcTexCar)ivRw=.45*clamp((.50-wcTexCarSample.a)/.375,0.,1.);
     else if(M>2.5&&M<3.5)ivRw=.32;
    }else if(M>2.5&&M<3.5)ivRw=.32;''')
    one(b'render=function(){if(!activated||roomAt){geoY=0;return oldRender();}',JS+b'\nrender=function(){if(!activated||roomAt){wcGeoCarProbeSuspend();geoY=0;return oldRender();}')
    one(b'ivBindLandscapeWind();geoY=0;const wcGeoShadow=prepareShadows',b'ivBindLandscapeWind();geoY=0;wcGeoCarProbe(c,p,light);const wcGeoShadow=prepareShadows')
    return source
