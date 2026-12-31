bool wcBakedFacade=M<-47.5&&M>-51.5;
bool wcSourceFace=(M<-40.5&&M>-47.5)||wcBakedFacade;
vec3 wcFaceAlbedo=C;
if(wcBakedFacade){
 // Baked source geometry LOD: four real 3x3m Poly Haven source bays.
 float bi=clamp(floor(-M+.5)-48.,0.,3.);float distance=length(eye-P);
 float pane=0.,frame=0.,rough=.80;vec3 tex=vec3(.52,.46,.39);
 if(ivMaterialsOn>4.5){
  vec3 nr=wcPhotoNormalRough(C.xy,11.+bi);tex=wcPhotoColor(C.xy,11.+bi);
  // B=0 is the actual z-buffer-visible source glazing; opaque roughness starts
  // at .20. Mip filtering yields partial coverage at true source pane edges.
  pane=1.-smoothstep(.055,.185,nr.b);
  rough=clamp(nr.b,.20,1.);
  // Baked normals use positive module X/Y; the shared wall helper uses
  // the opposite tangent and subtracts bitangent, so invert both here only.
  n=wcPhotoPerturb(n,vec2(1.)-nr.rg,(1.-smoothstep(80.,160.,distance))*.58);
 }else{
  // Graceful missing/allocation-failed atlas fallback: tiny raster masks
  // computed from actual source window geometry, no invented window grid.
  vec2 low=wcBakedFallbackMask(bi,C.xy);pane=low.x;frame=low.y;
  tex=wcBakedFallbackColor(bi,frame>.5);
  if(ivMaterialsOn>1.5&&frame<.5&&pane<.5){
   float tile=ivMaterialsOn>2.5?(bi<1.5?4.:6.):(bi<1.5?1.:2.);
   tex=mix(tex,wcPhotoColor(C.xy,tile),.60);
  }
  rough=frame>.5?.50:.80;
 }
 // C.b is a real building's stable palette/occupancy seed, not a window mask.
 float shade=.86+.19*fract(C.b*5.73);
 wcFaceAlbedo=tex*shade*mix(vec3(1.),clamp(wcSurfaceTint,vec3(.30),vec3(1.)),bi<1.5?.24:.12);
 float filmWet=clamp(wet,0.,1.)*.22;rough=mix(rough,.32,filmWet);
 vec3 opaque=wcUrbanBRDF(wcFaceAlbedo,n,normalize(eye-P),normalize(sunDirection),rough,filmWet,.96,sunVisibility(P,normalize(N)));
 float night=1.-smoothstep(.08,.42,light);
 // Same dark daylight architectural glass and colored night rooms as near
 // meshes, but emission is restricted to the exact source-baked glass mask.
 vec3 v=normalize(eye-P);float reflectAmt=.03+.10*pow(1.-abs(dot(v,n)),4.);
 vec3 dayGlass=vec3(.010,.016,.023)+atmosphere(reflect(-v,n))*reflectAmt*.16;
 float seed=hash2(floor(C.xy)+vec2(C.b*73.1,C.b*151.7));
 vec3 nightColor=seed<.18?vec3(1.,.49,.16):seed<.36?vec3(.24,.75,1.):seed<.54?vec3(.62,.31,1.):seed<.72?vec3(.35,1.,.62):vec3(1.,.85,.39);
 float occupied=step(.36,hash2(floor(C.xy)+vec2(C.b*17.1+31.,C.b*41.7+23.)));
 vec3 litGlass=mix(vec3(.021,.027,.039),nightColor*.78+vec3(.035),occupied);
 col=mix(opaque,mix(dayGlass,litGlass,night),pane);
}else if(wcSourceFace){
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
