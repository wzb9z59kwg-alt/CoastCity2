// Two orthographic cascades, stable world-sized penumbra, circular Poisson filter.
// Receiver-plane depth correction preserves close contact without staircase acne.
uniform sampler2D wcNearShadowTex;
uniform mat4 wcNearShadowVP;
uniform float wcNearShadowTexel,wcNearShadowOn,wcFarShadowSpan;
// Filter binary depth *comparisons*, never interpolate packed depth values.
// A 2x2 subtexel PCF footprint follows the receiver continuously across the map grid.
float wcShadowCompare(sampler2D tex,vec3 uv,vec2 grad,float bias,vec2 sampleUV){
 float d=shadowDepth(texture2D(tex,sampleUV));
 return step(uv.z+dot(grad,sampleUV-uv.xy)-bias,d);
}
float wcShadowBilinear(sampler2D tex,vec3 uv,vec2 grad,float bias,vec2 off,float texel){
 vec2 st=(uv.xy+off)/texel-.5;
 vec2 f=fract(st),a=(floor(st)+.5)*texel;
 float p00=wcShadowCompare(tex,uv,grad,bias,a);
 float p10=wcShadowCompare(tex,uv,grad,bias,a+vec2(texel,0.));
 float p01=wcShadowCompare(tex,uv,grad,bias,a+vec2(0.,texel));
 float p11=wcShadowCompare(tex,uv,grad,bias,a+vec2(texel));
 return mix(mix(p00,p10,f.x),mix(p01,p11,f.x),f.y);
}
vec2 wcShadowAxis(int i){
 // Regular, symmetric disc, rotated 22.5 degrees to avoid world/grid alignment.
 if(i==0)return vec2(.92388,.38268);
 if(i==1)return vec2(-.38268,.92388);
 if(i==2)return vec2(-.92388,-.38268);
 return vec2(.38268,-.92388);
}
float wcCascadeVisibility(sampler2D tex,mat4 mat,float texel,float span,vec3 p,vec3 n,out float edge){
 vec4 q=mat*vec4(p+n*mix(.012,.036,1.-clamp(dot(n,sunDirection),0.,1.)),1.);
 vec3 uv=q.xyz/q.w*.5+.5;
 edge=min(min(uv.x,1.-uv.x),min(uv.y,1.-uv.y));
 if(edge<.013||uv.z<0.||uv.z>1.){edge=0.;return 1.;}
 float inc=clamp(dot(n,sunDirection),0.,1.);
 float bias=.00016+.00042*(1.-inc);
 vec3 rowX=vec3(mat[0].x,mat[1].x,mat[2].x),rowY=vec3(mat[0].y,mat[1].y,mat[2].y),rowZ=vec3(mat[0].z,mat[1].z,mat[2].z);
 vec3 plane=vec3(dot(rowX,n)/max(dot(rowX,rowX),1.e-8),dot(rowY,n)/max(dot(rowY,rowY),1.e-8),dot(rowZ,n)/max(dot(rowZ,rowZ),1.e-8));
 vec2 grad=abs(plane.z)>.001?clamp(-plane.xy/plane.z,vec2(-2.),vec2(2.)):vec2(0.);
 float block=0.,cnt=0.;
 // Four bilinearly weighted blockers + five 2x2 PCF footprints = 24 lookups.
 // Weighting the blocker estimate makes the penumbra radius continuous across texels.
 vec2 st=uv.xy/texel-.5,f=fract(st),a=(floor(st)+.5)*texel;
 for(int k=0;k<4;k++){
  vec2 corner=vec2(k==1||k==3?1.:0.,k>=2?1.:0.);
  vec2 at=a+corner*texel;
  vec2 w=mix(1.-f,f,corner);
  float d=shadowDepth(texture2D(tex,at))-dot(grad,at-uv.xy);
  float b=(1.-step(uv.z-bias,d))*w.x*w.y;block+=d*b;cnt+=b;
 }
 float separation=max(0.,uv.z-block/max(.0001,cnt))*234.*cnt;
 // Fixed world-sized disc avoids moving tap footprints as blocker coverage changes.
 // Blocker separation changes the weight instead: close contact stays defined,
 // while elevated occluders blend smoothly into the surrounding penumbra.
 float radius=clamp(.15/(max(1.,span)*texel),1.35,6.)*texel;
 float ring=mix(.32,1.,smoothstep(.08,2.5,separation));
 float sum=wcShadowBilinear(tex,uv,grad,bias,vec2(0.),texel)*2.;
 for(int i=0;i<4;i++)sum+=ring*wcShadowBilinear(tex,uv,grad,bias,wcShadowAxis(i)*radius,texel);
 return sum/(2.+4.*ring);
}
float sunVisibility(vec3 p,vec3 n){
 if(shadowOn<.5)return 1.;
 float e=0.;
 if(wcNearShadowOn>.5){
  float nv=wcCascadeVisibility(wcNearShadowTex,wcNearShadowVP,wcNearShadowTexel,44.,p,n,e);
  if(e>.15)return nv;
  if(e>.018){float farEdge;float fv=wcCascadeVisibility(shadowTex,shadowVP,ccIVShadowTexel,max(100.,wcFarShadowSpan),p,n,farEdge);return mix(mix(1.,fv,smoothstep(.018,.11,farEdge)),nv,smoothstep(.018,.15,e));}
 }
 float fv=wcCascadeVisibility(shadowTex,shadowVP,ccIVShadowTexel,max(100.,wcFarShadowSpan),p,n,e);
 return mix(1.,fv,smoothstep(.018,.105,e));
}
