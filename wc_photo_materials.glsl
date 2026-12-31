// Photo-scanned CC0 material atlas. Tile order: asphalt, concrete, brick, grass.
vec2 wcPhotoUV(vec2 uv,float tile){
 vec2 cell=vec2(mod(tile,2.),floor(tile*.5));
 return (cell+vec2(.01171875)+fract(uv)*.9765625)*.5;
}
vec3 wcPhotoColor(vec2 uv,float tile){return texture2D(ivMaterialA,wcPhotoUV(uv,tile)).rgb;}
vec3 wcPhotoNormalRough(vec2 uv,float tile){return texture2D(ivMaterialB,wcPhotoUV(uv,tile)).rgb;}
vec3 wcPhotoPerturb(vec3 n,vec2 xy,float amt){
 vec3 t=abs(n.y)>.65?vec3(1.,0.,0.):(abs(n.x)>.5?vec3(0.,0.,1.):vec3(1.,0.,0.));
 vec3 b=abs(n.y)>.65?vec3(0.,0.,1.):vec3(0.,1.,0.);
 return normalize(n+(t*(xy.x*2.-1.)-b*(xy.y*2.-1.))*amt);
}
