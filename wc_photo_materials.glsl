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
