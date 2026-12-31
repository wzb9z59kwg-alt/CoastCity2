// Two orthographic cascades, stable world-sized penumbra, circular Poisson filter.
// Receiver-plane depth correction preserves close contact without staircase acne.
uniform sampler2D wcNearShadowTex;
uniform mat4 wcNearShadowVP;
uniform float wcNearShadowTexel,wcNearShadowOn,wcFarShadowSpan;
float wcShadowDiskTap(sampler2D tex,vec3 uv,vec2 grad,float bias,vec2 off){
 float d=shadowDepth(texture2D(tex,uv.xy+off));
 return step(uv.z+dot(grad,off)-bias,d);
}
vec2 wcShadowPoisson(int i){
 if(i==0)return vec2(-.326,-.406);
 if(i==1)return vec2(-.840,-.074);
 if(i==2)return vec2(-.696,.457);
 if(i==3)return vec2(-.203,.621);
 if(i==4)return vec2(.962,-.195);
 if(i==5)return vec2(.473,-.480);
 if(i==6)return vec2(.519,.767);
 if(i==7)return vec2(.185,-.893);
 if(i==8)return vec2(.507,.064);
 if(i==9)return vec2(.896,.412);
 if(i==10)return vec2(-.322,-.933);
 if(i==11)return vec2(-.792,-.598);
 if(i==12)return vec2(.074,.224);
 if(i==13)return vec2(-.052,-.212);
 if(i==14)return vec2(-.524,.093);
 return vec2(.072,.935);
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
 // Search a small physical disc around the receiver. Thin details retain sharper contact.
 float search=clamp(.17/(max(1.,span)*texel),1.5,8.)*texel;
 for(int k=0;k<8;k++){vec2 off=wcShadowPoisson(k)*search;float d=shadowDepth(texture2D(tex,uv.xy+off))-dot(grad,off);float b=1.-step(uv.z-bias,d);block+=d*b;cnt+=b;}
 float separation=max(0.,uv.z-block/max(1.,cnt))*step(.5,cnt)*234.;
 float radius=clamp((.032+separation*.038)/(max(1.,span)*texel),1.15,12.)*texel;
 float sum=wcShadowDiskTap(tex,uv,grad,bias,vec2(0.))*2.;
 for(int i=0;i<16;i++)sum+=wcShadowDiskTap(tex,uv,grad,bias,wcShadowPoisson(i)*radius);
 return sum/18.;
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
