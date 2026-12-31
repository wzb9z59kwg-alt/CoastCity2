// Classic urban facades: per-building facade family, masonry, recessed window
// reveals, sill shadows and glass. No additional texture or geometry draw calls.
if(M>1.5&&M<2.5){
 float axis=dot(P.xz,normalize(vec2(-n.z,n.x)+vec2(.000001,0.)));
 float wcFamily=clamp(floor((M-2.)*10.+.5),0.,3.);
 float wcBay=mix(2.5,2.1,step(.5,wcFamily))+step(2.5,wcFamily)*1.15;
 float wcFloor=3.+step(1.5,wcFamily)*.20;
 vec2 uv=vec2(axis/wcBay,P.y/wcFloor);
 vec2 w=fract(uv);
 float wcCityDist=length(eye-P);float wcFacadeFade=1.-smoothstep(42.,105.,wcCityDist);
 float facadeNoise=noise2(vec2(axis*.16,P.y*.22));
 col*=.89+.14*facadeNoise+.022*detailGrain(vec2(axis,P.y)*18.)*wcFacadeFade;
 float wcBrickFade=1.-smoothstep(9.,44.,wcCityDist);
 float brick=seam(vec2(axis*2.7+.5*mod(floor(P.y*6.),2.),P.y*6.),.022);
 float wcJointMix=1.-step(.5,wcFamily)*.57;
 col*=1.-brick*.16*wcBrickFade*wcJointMix;
 // Damp plinth on ground-floor masonry and subtle horizontal cornices.
 float wcPlinth=1.-smoothstep(.15,.55,P.y);
 float wcCornice=1.-smoothstep(.018,.035,abs(w.y-.93));
 col*=1.-.13*wcPlinth-.09*wcCornice*wcFacadeFade;
 float wcLeft=mix(.18,.10,step(1.5,wcFamily));
 float wcBottom=mix(.24,.17,step(2.5,wcFamily));
 float wcTop=mix(.78,.83,step(1.5,wcFamily));
 float edge=min(min(w.x-wcLeft,1.-wcLeft-w.x),min(w.y-wcBottom,wcTop-w.y));
 if(edge>0.&&abs(n.y)<.5){
  vec3 v=normalize(eye-P),rr=reflect(-v,n);
  vec3 refl=atmosphere(rr);
  float glassF=.04+.96*pow(1.-clamp(dot(v,n),0.,1.),5.);
  float room=hash2(floor(uv)+vec2(floor(P.x/17.),floor(P.z/19.)));
  vec2 pane=(w-vec2(wcLeft,wcBottom))/vec2(1.-2.*wcLeft,wcTop-wcBottom);
  vec3 interior=wcRoom(pane,n,v,room);
  float dirt=.025+.055*noise2(vec2(axis*4.,P.y*.7));
  float wcPaneSky=smoothstep(-.18,.24,rr.y);
  vec3 wcPaneEnv=mix(horizon*.24,refl,wcPaneSky);
  col=wcSRGB(mix(wcLinear(interior)*vec3(.83,.94,.96),wcLinear(wcPaneEnv),glassF));
  col=mix(col,vec3(.28,.29,.28),dirt);
  float wcReveal=1.-smoothstep(.009,.050,edge);
  float wcMullion=1.-smoothstep(.009,.024,abs(pane.x-.5));
  float wcTransom=(1.-smoothstep(.008,.025,abs(pane.y-.68)))*step(1.5,wcFamily);
  vec3 wcFrameColor=mix(vec3(.24,.22,.20),vec3(.48,.49,.48),step(.5,wcFamily));
  col=mix(col,wcFrameColor,max(wcMullion*.8,wcTransom)*wcFacadeFade);
  col=mix(col,vec3(.095,.11,.11),wcReveal*.75*wcFacadeFade);
 }else if(abs(n.y)<.5){
  float wcSill=(1.-smoothstep(.007,.023,abs(w.y-(wcBottom-.023))))*step(wcLeft-.04,w.x)*step(w.x,1.-wcLeft+.04);
  col=mix(col,C*.60,wcSill*.62*wcFacadeFade);
 }
}
