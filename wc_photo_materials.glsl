// Photo-scanned CC0 material atlas. Tile order: asphalt, concrete, brick, grass.
vec2 wcPhotoUV(vec2 uv,float tile){
 if(ivMaterialsOn>3.5){vec2 cell=vec2(mod(tile,4.),floor(tile*.25));return (cell+vec2(.01171875)+fract(uv)*.9765625)*.25;}
 vec2 cell=vec2(mod(tile,2.),floor(tile*.5));
 return (cell+vec2(.01171875)+fract(uv)*.9765625)*vec2(.5,ivMaterialsOn>2.5?.25:.5);
}
vec3 wcPhotoColor(vec2 uv,float tile){return texture2D(ivMaterialA,wcPhotoUV(uv,tile)).rgb;}
vec3 wcPhotoNormalRough(vec2 uv,float tile){return texture2D(ivMaterialB,wcPhotoUV(uv,tile)).rgb;}
vec3 wcPhotoPerturb(vec3 n,vec2 xy,float amt){
 vec3 t=abs(n.y)>.85?vec3(1.,0.,0.):normalize(vec3(-n.z,0.,n.x));
 t=normalize(t-n*dot(n,t));vec3 b=normalize(cross(n,t));if(b.y<0.)b=-b;
 return normalize(n+(t*(xy.x*2.-1.)-b*(xy.y*2.-1.))*amt);
}
// 16x16 emergency raster mask derived from actual original glTF z-buffer bake.
vec4 wcBakedMaskRow(float tile,float y){
 if(tile<0.5){
  if(y<0.5)return vec4(0.,0.,0.,0.);
  if(y<1.5)return vec4(0.,0.,0.,0.);
  if(y<2.5)return vec4(0.,0.,0.,0.);
  if(y<3.5)return vec4(0.,0.,0.,0.);
  if(y<4.5)return vec4(0.,0.,248.,31.);
  if(y<5.5)return vec4(112.,14.,136.,17.);
  if(y<6.5)return vec4(112.,14.,136.,17.);
  if(y<7.5)return vec4(112.,14.,136.,17.);
  if(y<8.5)return vec4(112.,14.,136.,17.);
  if(y<9.5)return vec4(112.,14.,136.,17.);
  if(y<10.5)return vec4(112.,14.,136.,17.);
  if(y<11.5)return vec4(112.,14.,136.,17.);
  if(y<12.5)return vec4(112.,14.,136.,17.);
  if(y<13.5)return vec4(0.,0.,248.,31.);
  if(y<14.5)return vec4(0.,0.,248.,31.);
  if(y<15.5)return vec4(0.,0.,248.,31.);
 }
 else if(tile<1.5){
  if(y<0.5)return vec4(0.,0.,0.,0.);
  if(y<1.5)return vec4(0.,0.,0.,0.);
  if(y<2.5)return vec4(0.,0.,0.,0.);
  if(y<3.5)return vec4(0.,0.,0.,0.);
  if(y<4.5)return vec4(0.,0.,248.,31.);
  if(y<5.5)return vec4(112.,14.,136.,17.);
  if(y<6.5)return vec4(112.,14.,136.,17.);
  if(y<7.5)return vec4(112.,14.,136.,17.);
  if(y<8.5)return vec4(112.,14.,136.,17.);
  if(y<9.5)return vec4(112.,14.,136.,17.);
  if(y<10.5)return vec4(112.,14.,136.,17.);
  if(y<11.5)return vec4(112.,14.,136.,17.);
  if(y<12.5)return vec4(112.,14.,136.,17.);
  if(y<13.5)return vec4(0.,0.,248.,31.);
  if(y<14.5)return vec4(0.,0.,0.,0.);
  if(y<15.5)return vec4(0.,0.,0.,0.);
 }
 else if(tile<2.5){
  if(y<0.5)return vec4(0.,0.,0.,0.);
  if(y<1.5)return vec4(0.,0.,0.,0.);
  if(y<2.5)return vec4(0.,0.,0.,0.);
  if(y<3.5)return vec4(0.,0.,0.,0.);
  if(y<4.5)return vec4(248.,31.,0.,0.);
  if(y<5.5)return vec4(248.,31.,0.,0.);
  if(y<6.5)return vec4(248.,31.,0.,0.);
  if(y<7.5)return vec4(248.,31.,0.,0.);
  if(y<8.5)return vec4(248.,31.,0.,0.);
  if(y<9.5)return vec4(248.,31.,0.,0.);
  if(y<10.5)return vec4(248.,31.,0.,0.);
  if(y<11.5)return vec4(248.,31.,0.,0.);
  if(y<12.5)return vec4(0.,0.,248.,31.);
  if(y<13.5)return vec4(0.,0.,0.,0.);
  if(y<14.5)return vec4(0.,0.,0.,0.);
  if(y<15.5)return vec4(0.,0.,0.,0.);
 }
 else if(tile<3.5){
  if(y<0.5)return vec4(0.,0.,0.,0.);
  if(y<1.5)return vec4(0.,0.,0.,0.);
  if(y<2.5)return vec4(0.,0.,0.,0.);
  if(y<3.5)return vec4(0.,0.,0.,0.);
  if(y<4.5)return vec4(0.,0.,0.,0.);
  if(y<5.5)return vec4(240.,15.,0.,0.);
  if(y<6.5)return vec4(248.,31.,0.,0.);
  if(y<7.5)return vec4(248.,31.,0.,0.);
  if(y<8.5)return vec4(248.,31.,0.,0.);
  if(y<9.5)return vec4(248.,31.,0.,0.);
  if(y<10.5)return vec4(248.,31.,0.,0.);
  if(y<11.5)return vec4(248.,31.,0.,0.);
  if(y<12.5)return vec4(16.,8.,232.,23.);
  if(y<13.5)return vec4(0.,0.,0.,0.);
  if(y<14.5)return vec4(0.,0.,0.,0.);
  if(y<15.5)return vec4(0.,0.,0.,0.);
 }
 return vec4(0.);
}
vec2 wcBakedFallbackMask(float tile,vec2 uv){float y=min(15.,floor(clamp(fract(uv.y),0.,.9999)*16.));float x=min(15.,floor(clamp(fract(uv.x),0.,.9999)*16.));vec4 row=wcBakedMaskRow(tile,y);float divisor=exp2(mod(x,8.));return vec2(mod(floor((x<8.?row.x:row.y)/divisor),2.),mod(floor((x<8.?row.z:row.w)/divisor),2.));}
vec3 wcBakedFallbackColor(float tile,bool frame){
 if(tile<0.5)return frame?vec3(0.2196,0.2157,0.2078):vec3(0.5882,0.4157,0.3137);
 if(tile<1.5)return frame?vec3(0.2196,0.2157,0.2078):vec3(0.5882,0.4157,0.3137);
 if(tile<2.5)return frame?vec3(0.4196,0.3961,0.3765):vec3(0.4863,0.3373,0.2588);
 if(tile<3.5)return frame?vec3(0.4588,0.4392,0.4235):vec3(0.4863,0.3373,0.2588);
 return vec3(.45,.39,.33);
}
