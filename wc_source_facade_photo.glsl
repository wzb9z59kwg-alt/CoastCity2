// Exact integer style IDs preserve source texture/glass classification
// on WebGL1 mediump, in nearby models and the distant batched copy.
bool wcStyledFace=M<-99.5&&M>-580.;
float wcStylePacked=max(0.,floor(-M+.5)-100.);
float wcStyleCode=floor(wcStylePacked/16.);
float wcBaseMaterial=wcStyledFace?-(41.+mod(wcStylePacked,16.)):M;
float wcFamily=floor(wcStyleCode/3.),wcPaint=mod(wcStyleCode,3.);
vec3 wcArchTint=vec3(1.);
if(wcStyledFace){
 if(wcFamily<.5)wcArchTint=vec3(.99,.88,.66);
 else if(wcFamily<1.5)wcArchTint=vec3(.84,.59,.46);
 else if(wcFamily<2.5)wcArchTint=vec3(.91,.96,.93);
 else if(wcFamily<3.5)wcArchTint=vec3(.69,.76,.80);
 else if(wcFamily<4.5)wcArchTint=vec3(.83,.78,.65);
 else if(wcFamily<5.5)wcArchTint=vec3(.73,.83,.89);
 else if(wcFamily<6.5)wcArchTint=vec3(.70,.65,.56);
 else if(wcFamily<7.5)wcArchTint=vec3(.82,.83,.79);
 else if(wcFamily<8.5)wcArchTint=vec3(.73,.88,.90);
 else wcArchTint=vec3(.90,.88,.80);
 if(wcPaint<.5)wcArchTint*=.84;
 else if(wcPaint>1.5)wcArchTint=mix(wcArchTint,vec3(1.),.43);
}
bool wcBakedFacade=wcBaseMaterial<-47.5&&wcBaseMaterial>-51.5;
bool wcSourceFace=(wcBaseMaterial<-40.5&&wcBaseMaterial>-47.5)||wcBakedFacade;
vec3 wcFaceAlbedo=C;
if(wcBakedFacade){
 // Baked source geometry LOD: four real 3x3m Poly Haven source bays.
 float bi=clamp(floor(-wcBaseMaterial+.5)-48.,0.,3.);float distance=length(eye-P);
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
 if(wcStyledFace&&ivMaterialsOn>4.5){
  // Office/warehouse walls use the real scanned concrete surface, while
  // the exact source frame/glass projection is retained.
  if((wcFamily>4.5&&wcFamily<5.5)||(wcFamily>6.5&&wcFamily<7.5)){
   float masonry=smoothstep(.62,.85,rough)*(1.-pane);
   tex=mix(tex,wcPhotoColor(C.xy,1.)*.88,masonry*.80);
  }
 }
 vec3 faceTex=tex;
 if(wcStyledFace){
  float masonry=smoothstep(.57,.82,rough)*(1.-pane);
  vec3 painted=tex*mix(vec3(1.),wcArchTint,.42);
  faceTex=bi<1.5?mix(tex,painted,masonry*.74):tex*mix(vec3(1.),wcArchTint,masonry*.44);
  if(wcFamily>4.5&&wcFamily<5.5)faceTex=mix(faceTex,painted,masonry*.62);
 }else faceTex*=mix(vec3(1.),clamp(wcSurfaceTint,vec3(.30),vec3(1.)),bi<1.5?.24:.12);
 // Source wall-foot contact and recessed glazing border (the aperture
 // mask derives from the source bake, not an invented procedural window).
 float footing=mix(.76,1.,smoothstep(.0,.68,P.y));
 float reveal=1.-.14*clamp(4.*pane*(1.-pane),0.,1.);
 wcFaceAlbedo=faceTex*shade*footing*reveal;
 float filmWet=clamp(wet,0.,1.)*.22;rough=mix(rough,.32,filmWet);
 vec3 opaque=wcUrbanBRDF(wcFaceAlbedo,n,normalize(eye-P),normalize(sunDirection),rough,filmWet,.96,sunVisibility(P,normalize(N)));
 // The genuine baked source-glass coverage is the only luminous mask.
 // Defer emission to the final material pass so shadows never turn rooms off.
 vec3 v=normalize(eye-P);float reflectAmt=.03+.10*pow(1.-abs(dot(v,n)),4.);
 wcWindowDay=vec3(.010,.016,.023)+atmosphere(reflect(-v,n))*reflectAmt*.16;
 float stableSeed=floor(clamp(C.b,0.,1.)*128.+.5);
 float seed=hash2(floor(C.xy)+vec2(stableSeed*73.,stableSeed*151.));
 wcWindowMask=pane*(1.-step(.5,interiorLight));wcWindowRadiance=wcArchitecturalGlow(seed);
 col=opaque;
}else if(wcSourceFace){
 float sourceIndex=clamp(floor(-wcBaseMaterial+.5)-41.,0.,6.);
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
 if(wcStyledFace){
  if(ivMaterialsOn>1.5&&tintAmount>.1&&((wcFamily>4.5&&wcFamily<5.5)||(wcFamily>6.5&&wcFamily<7.5)))wcFaceAlbedo=mix(wcFaceAlbedo,wcPhotoColor(C.xy,1.)*.88,.80);
  if(tintAmount>.1){
   vec3 painted=wcFaceAlbedo*mix(vec3(1.),wcArchTint,.42);
   wcFaceAlbedo=sourceIndex<.5||(wcFamily>4.5&&wcFamily<5.5)?mix(wcFaceAlbedo,painted,.74):wcFaceAlbedo*mix(vec3(1.),wcArchTint,.44);
  }
 }else wcFaceAlbedo*=mix(vec3(1.),clamp(wcSurfaceTint,vec3(.30),vec3(1.)),tintAmount);
 // Match contact shading of the flat source-baked LOD at the wall foot.
 wcFaceAlbedo*=mix(.76,1.,smoothstep(.0,.68,P.y));
 float filmWet=clamp(wet,0.,1.)*.22;
 rough=mix(rough,.32,filmWet);
 col=wcUrbanBRDF(wcFaceAlbedo,n,normalize(eye-P),normalize(sunDirection),rough,filmWet,.96,sunVisibility(P,normalize(N)));
}
