"""Bounded genuine resident geographic reflection; no source model or world geometry edits."""
from pathlib import Path
JS=Path(__file__).with_suffix('.js').read_bytes()
def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('geo reflection anchor '+repr(a)+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    # Vehicle window fragments return before the ordinary local-reflection path.
    # Sample the existing validated probe at that early return; preserve the
    # original sky fallback, pane opacity, fracture and discard behavior.
    one(b'vec3 c=mix(vec3(.16,.27,.32),wcCarEnvironment(reflect(-v,nn)),.25+.60*fr);float alpha=.13+.34*fr;',b'''vec3 c=mix(vec3(.16,.27,.32),wcCarEnvironment(reflect(-v,nn)),.25+.60*fr);float alpha=.13+.34*fr;
 if(ivProbeOn>.5&&interiorLight<.5){
  float ivPaneDist=length(eye-P);
  float ivPaneWeight=.49*(.30+.70*(.04+.96*pow(1.-clamp(abs(dot(nn,v)),0.,1.),5.)))*(1.-smoothstep(8.,30.,length(P-ivProbeCenter)))*(1.-smoothstep(30.,55.,ivPaneDist));
  if(ivPaneWeight>.001){
   vec3 ivPaneDirection=reflect(-v,nn)*24.+P-ivProbeCenter;
   vec3 ivPaneScene=textureCube(ivProbeMap,ivPaneDirection/max(.001,length(ivPaneDirection))).rgb;
   c=mix(c,ivPaneScene,ivPaneWeight);
  }
 }''')
    one(b'if(M>2.5&&M<3.5)ivRw=.32;',b'''if(ivProbeOn>1.5){
     // UV source paint only; preserve untouched tires, lamps and body trim.
     if(wcTexCar&&wcTexCarPane)ivRw=.49;
     else if(wcTexCar)ivRw=.45*clamp((.50-wcTexCarSample.a)/.375,0.,1.);
     else if(M>2.5&&M<3.5)ivRw=.32;
    }else if(M>2.5&&M<3.5)ivRw=.32;''')
    one(b'render=function(){if(!activated||roomAt){geoY=0;return oldRender();}',JS+b'\nrender=function(){if(!activated||roomAt){wcGeoCarProbeSuspend();geoY=0;return oldRender();}')
    one(b'ivBindLandscapeWind();geoY=0;const wcGeoShadow=prepareShadows',b'ivBindLandscapeWind();geoY=0;wcGeoCarProbe(c,p,light);const wcGeoShadow=prepareShadows')
    return source
