// Extended-range transfer: do not clamp above display white before the FP16 target.
uniform float wcP4HDR;
vec3 wcP4Linear(vec3 c){
 c=max(c,vec3(0.));
 return mix(c/12.92,pow((c+.055)/1.055,vec3(2.4)),step(vec3(.04045),c));
}
vec3 wcP4Output(vec3 c){return wcP4HDR>.5?wcP4Linear(c):c;}
// Layered metallic paint with bounded GGX clearcoat, microflake variation and sky/ground reflection.
vec3 wcP4Paint(vec3 base,vec3 n,vec3 v,vec3 local,float wetness){
 vec3 l=normalize(sunDirection),h=normalize(v+l+vec3(.00001)),r=reflect(-v,n);
 float nv=max(.02,dot(n,v)),nl=max(0.,dot(n,l)),nh=max(0.,dot(n,h)),vh=max(0.,dot(v,h));
 float fade=1.-smoothstep(3.,16.,length(eye-P));
 float flake=noise2(vec2(local.x+local.z*.73,local.y)*95.);
 float rough=clamp(mix(.29,.17,wetness)+(flake-.5)*.045*fade,.13,.36);
 float a=rough*rough,a2=a*a,den=nh*nh*(a2-1.)+1.;
 float distribution=a2/max(.001,3.14159265*den*den);
 float k=(rough+1.)*(rough+1.)*.125;
 float G=nv/(nv*(1.-k)+k)*nl/(nl*(1.-k)+k);
 float F=.04+.96*pow(1.-vh,5.);
 float fres=.04+.96*pow(1.-nv,5.);
 vec3 albedo=wcP4Linear(base)*(1.+(flake-.5)*fade*.045);
 vec3 env=wcP4Linear(atmosphere(normalize(mix(r,n,rough*.17))));
 env=mix(vec3(.035,.043,.052),env,smoothstep(-.30,.16,r.y));
 // The pigmented base and glossy transparent finish have different roughness.
 // A second narrow dielectric lobe retains a clean bright sun reflection instead
 // of smearing it across the door. Share the existing half vector, Fresnel and
 // geometric visibility term; no additional texture fetch or reflection pass.
 float coatRough=mix(.19,.13,wetness),coatA2=coatRough*coatRough*coatRough*coatRough;
 float coatDen=nh*nh*(coatA2-1.)+1.;
 float coatDistribution=coatA2/max(.00010,3.14159265*coatDen*coatDen);
 float coatMask=.23*(1.-.20*(flake-.5)*fade);
 float combinedDistribution=mix(distribution,coatDistribution,coatMask);
 float direct=min(2.4,combinedDistribution*G*F/max(.08,4.*nv*max(nl,.01)))*nl*light;
 vec3 diffuse=albedo*(.46+.39*nl+.15*max(n.y,0.))*(1.-fres*.68);
 vec3 color=diffuse+env*(.10+.78*fres)+vec3(1.,.96,.89)*direct;
 float dirt=(1.-smoothstep(.26,.65,local.y))*noise2(local.xz*6.7)*fade;
 color=mix(color,color*.77+vec3(.025,.020,.013),dirt*.22);
 return wcSRGB(max(color,vec3(0.)));
}
