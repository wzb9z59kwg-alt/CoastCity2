"""V49 remaster: bounded procedural microfacet pass; original shader fallback."""
import json

ANCHOR = 'col*=mix(vec3(.60,.69,.79),vec3(1.),vis);'
MATERIAL_PASS = r'''
// CC50: procedural roughness, micro-normal and GGX/Schlick direct reflection.
if(dist<65. && light>.10 && interiorLight<.5 && vis>.08){
 float rough=-1.,metal=0.,bump=0.;
 if(M>.5&&M<1.5){rough=.78;bump=.095;}
 else if(M>2.5&&M<3.5){rough=.29;bump=.012;}
 else if(M>8.5&&M<9.5){rough=.69;bump=.075;}
 else if(M>31.5&&M<32.5){rough=.86;bump=.14;}
 else if(M>33.2&&M<33.4){rough=.84;bump=.12;}
 else if(M>=33.4&&M<33.6){rough=.72;bump=.08;}
 else if(M>=33.6&&M<33.8){rough=.37;metal=.65;bump=.035;}
 if(rough>0.){
  float fade=1.-smoothstep(18.,65.,dist);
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
  rough=clamp(mix(rough,max(.24,rough*.48),wet*.78),.24,.96);
  vec3 v=(eye-P)/max(.001,dist),l=sunDirection;
  vec3 hs=v+l;vec3 hv=hs/max(.001,length(hs));
  float nv=max(.02,dot(mn,v)),nl=max(0.,dot(mn,l)),nh=max(0.,dot(mn,hv));
  float vh=clamp(dot(v,hv),0.,1.);
  float a=rough*rough,a2=a*a,den=nh*nh*(a2-1.)+1.;
  float distribution=a2/max(.003,3.14159*den*den);
  float k=(rough+1.)*(rough+1.)*.125;
  float geometry=(nv/(nv*(1.-k)+k))*(nl/(nl*(1.-k)+k));
  vec3 f0=mix(vec3(.04),clamp(C*tint,0.,1.),metal);
  vec3 fresnel=f0+(1.-f0)*pow(1.-vh,5.);
  vec3 spec=min(vec3(.65),distribution*geometry*fresnel/max(.08,4.*nv*max(nl,.02)));
  col+=spec*nl*light*vis*fade*vec3(1.,.96,.89)*.65;
 }
}
'''

def apply(html: bytes) -> bytes:
    """Apply only to compatible V49 shader; safe no-op for unexpected anchors."""
    anchors = [b'const fs=`', b'function cc44ShaderSource(',
               b'if(!gl.getShaderParameter(a,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(a));return a}',
               ANCHOR.encode()]
    if any(html.count(a) != 1 for a in anchors):
        print('CC50 materials disabled: incompatible shader anchors', flush=True)
        return html
    hook = ('const cc50BaseFS=fs;\n'
            'if(new URLSearchParams(location.search).get("materials")!=="legacy")'
            'fs=fs.replace('+json.dumps(ANCHOR)+','+json.dumps(ANCHOR+'\n'+MATERIAL_PASS)+');\n'
            'window.cc50MaterialRenderer=fs===cc50BaseFS?"legacy":"microfacet";\n')
    fallback = ('if(!gl.getShaderParameter(a,gl.COMPILE_STATUS)&&t===gl.FRAGMENT_SHADER&&fs!==cc50BaseFS){'
                'console.warn("CC50 materials fallback:",gl.getShaderInfoLog(a));fs=cc50BaseFS;'
                'window.cc50MaterialRenderer="legacy";gl.shaderSource(a,cc44ShaderSource(fs,true,cc44Backend.modern,'
                '!!(preciseFragments&&preciseFragments.precision>0)));gl.compileShader(a);}'
                'if(!gl.getShaderParameter(a,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(a));return a}')
    return (html.replace(anchors[0], b'let fs=`',1)
            .replace(anchors[1],hook.encode()+anchors[1],1)
            .replace(anchors[2],fallback.encode(),1))
