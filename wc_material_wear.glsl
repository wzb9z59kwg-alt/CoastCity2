// Stable world/material-space use and weathering marks; no random screen-space grain.
// Preserve full contrast at a distance and leave people/animals/glass untouched.
if(interiorLight<.5&&dist<95.){
 float wearFade=1.-smoothstep(20.,95.,dist);
 vec2 worldXZ=mod(P.xz,vec2(128.0));
 if((wcSourceFace&&(wcBaseMaterial>-41.5||wcBaseMaterial<-42.5&&wcBaseMaterial>-43.5))||M>=33.2&&M<33.60&&abs(n.y)<.65){
  vec2 wall=vec2(dot(P.xz,normalize(vec2(-n.z,n.x)+vec2(.00001,0.))),P.y);
  float lowerDamp=(1.-smoothstep(.15,1.55,P.y))*smoothstep(.22,.74,noise2(wall*vec2(1.7,.8)));
  float runoff=smoothstep(.62,.85,noise2(wall*vec2(3.2,.13)))*(.32+.68*noise2(wall*.36));
  float patches=smoothstep(.60,.88,noise2(wall*.76));
  col*=1.-wearFade*(.18*lowerDamp+.12*runoff+.08*patches);
 }else if(M>=33.6&&M<33.8){
  vec2 rail=vec2(P.x+P.z*.71,P.y);
  float oxide=smoothstep(.79,.92,noise2(rail*vec2(1.7,.32)))*smoothstep(.30,.75,noise2(worldXZ*.8));
  float lower=(1.-smoothstep(.12,1.,P.y));
  // Existing painted metal keeps its original hue; rare weathered patches only.
  col=mix(col,col*vec3(.69,.49,.35),wearFade*oxide*(.12+.32*lower));
  float scuff=smoothstep(.73,.88,noise2(mod(P.xz,128.)*vec2(2.5,16.)+P.y));
  col*=1.-wearFade*.09*scuff;
 }else if(M>-15.5&&M<-14.5){
  // Faded street paint follows world surface rather than screen pixels or a decal cloud.
  float chipped=smoothstep(.58,.88,noise2(worldXZ*5.2));
  float trafficWear=smoothstep(.33,.75,noise2(worldXZ*.48));
  col=mix(col,col*.53+vec3(.018,.021,.025),wearFade*(.16+.30*chipped)*trafficWear);
 }else if(M>9.45&&M<9.75&&n.y>.65){
  float track=smoothstep(.52,.78,noise2(worldXZ*.67));
  float stain=smoothstep(.68,.88,noise2(worldXZ*2.7));
  col*=1.-wearFade*(.09*track+.09*stain);
 }else if(M>35.44&&M<35.50){
  float rubberContact=(1.-smoothstep(.10,.44,localP.y))*noise2(localP.yz*19.);
  col=mix(col,col*.70+vec3(.035,.025,.014),rubberContact*.16*(1.-smoothstep(4.,15.,dist)));
 }
}
