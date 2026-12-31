bool wcSourceFace=M<-40.5&&M>-47.5;
vec3 wcFaceAlbedo=C;
if(wcSourceFace){
 float sourceIndex=clamp(floor(-M+.5)-41.,0.,6.);
 float distance=length(eye-P),fade=1.-smoothstep(20.,100.,distance);
 // Safe fallback is a coherent solid architectural material, never raw encoded UV colors.
 vec3 neutral=sourceIndex<.5?vec3(.69,.66,.59):sourceIndex<1.5?vec3(.38,.39,.39):sourceIndex<2.5?vec3(.52,.30,.23):vec3(.40,.42,.42);
 float rough=sourceIndex<.5?.78:sourceIndex<1.5?.50:sourceIndex<2.5?.85:.46;
 vec3 tex=neutral;
 if(ivMaterialsOn>3.5||(ivMaterialsOn>2.5&&sourceIndex<3.5)){
  float tile=4.+sourceIndex;
  tex=wcPhotoColor(C.xy,tile);
  vec3 nr=wcPhotoNormalRough(C.xy,tile);
  rough=mix(rough,nr.b,.90);
  n=wcPhotoPerturb(n,nr.rg,(1.-smoothstep(12.,55.,distance))*.50);
 }else if(ivMaterialsOn>1.5&&sourceIndex>=3.5){
  vec2 uv=vec2(dot(P.xz,normalize(vec2(-n.z,n.x)+vec2(.000001,0.))),P.y);
  tex=wcPhotoColor(uv,1.);
 }else if(ivMaterialsOn>1.5&&(sourceIndex<.5||(sourceIndex>1.5&&sourceIndex<2.5))){
  vec2 uv=vec2(dot(P.xz,normalize(vec2(-n.z,n.x)+vec2(.000001,0.))),P.y)/(sourceIndex<.5?1.75:2.45);
  float tile=sourceIndex<.5?1.:2.;tex=wcPhotoColor(uv,tile);
 }
 wcFaceAlbedo=mix(neutral,tex,mix(.68,1.,fade));
 float tintAmount=sourceIndex<.5?.52:(sourceIndex>1.5&&sourceIndex<2.5?.23:0.);
 wcFaceAlbedo*=mix(vec3(1.),clamp(wcSurfaceTint,vec3(.30),vec3(1.)),tintAmount);
 float filmWet=clamp(wet,0.,1.)*.22;
 rough=mix(rough,.32,filmWet);
 col=wcUrbanBRDF(wcFaceAlbedo,n,normalize(eye-P),normalize(sunDirection),rough,filmWet,.96,sunVisibility(P,normalize(N)));
}
