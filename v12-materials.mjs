// World-space tiled material assets; original base geometry and vertex colors are retained.
export const materialNames=['grass','asphalt','pavers','plaster','brick','roof','concrete','glass'];
export const materialLayers=Object.freeze({raw:0,terrain:1,paving:2,building:3,foundation:4});
export function materialKind(layer,color,normal){
 if(layer===1)return 0;if(layer===2)return color[0]<.2?1:color[0]>.49?2:6;if(layer===4)return 6;if(layer!==3)return -1;
 const [r,g,b]=color,y=Math.abs(normal[1]);if(b>r*1.17&&b>g*1.015&&y<.75)return 7;if(y>.38&&r>b*1.12)return 5;if(y<.6&&r>b*1.35&&r<.62)return 4;if(y>.62)return 6;return 3;
}
export async function loadMaterialTextures(gl,base,{size=512}={}){
 if(!Number.isInteger(size)||size<64||size>1024||(size&(size-1)))throw Error('Material texture size must be a power of two');
 const textures=[],canvas=document.createElement('canvas');canvas.width=canvas.height=size;const ctx=canvas.getContext('2d',{willReadFrequently:true});if(!ctx)throw Error('No material texture canvas');
 try{for(let k=0;k<2;k++){
  const tex=gl.createTexture();if(!tex)throw Error('Cannot allocate material array');textures.push(tex);gl.bindTexture(gl.TEXTURE_2D_ARRAY,tex);gl.texStorage3D(gl.TEXTURE_2D_ARRAY,Math.log2(size)+1,gl.RGBA8,size,size,materialNames.length);
  for(let i=0;i<materialNames.length;i++){const name=materialNames[i];ctx.clearRect(0,0,size,size);if(k&&name==='grass'){ctx.fillStyle='rgb(128,128,255)';ctx.fillRect(0,0,size,size);}else{const response=await fetch(new URL(name+(k?'-normal':'')+'.png',base));if(!response.ok)throw Error('Missing material '+name);const bmp=await createImageBitmap(await response.blob());ctx.drawImage(bmp,0,0,size,size);bmp.close();}gl.texSubImage3D(gl.TEXTURE_2D_ARRAY,0,0,0,i,size,size,1,gl.RGBA,gl.UNSIGNED_BYTE,ctx.getImageData(0,0,size,size).data);}
  gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_WRAP_S,gl.REPEAT);gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_WRAP_T,gl.REPEAT);gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.generateMipmap(gl.TEXTURE_2D_ARRAY);
 }return {bind(program){for(let i=0;i<2;i++){gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D_ARRAY,textures[i]);gl.uniform1i(gl.getUniformLocation(program,i?'materialNormal':'materialColor'),i);}},dispose(){for(const t of textures)gl.deleteTexture(t);textures.length=0;}};}catch(e){for(const t of textures)gl.deleteTexture(t);throw e;}
}
export const materialFragment=`#version 300 es
precision highp float;precision highp sampler2DArray;
in vec3 col;in vec3 norm;in vec3 pos;uniform vec3 eye;uniform vec3 worldOffset;uniform int surfaceLayer;uniform sampler2DArray materialColor;uniform sampler2DArray materialNormal;out vec4 frag;
int classify(vec3 c,vec3 n){if(surfaceLayer==1)return 0;if(surfaceLayer==2)return c.r<.2?1:c.r>.49?2:6;if(surfaceLayer==4)return 6;if(surfaceLayer!=3)return -1;float y=abs(n.y);if(c.b>c.r*1.17&&c.b>c.g*1.015&&y<.75)return 7;if(y>.38&&c.r>c.b*1.12)return 5;if(y<.6&&c.r>c.b*1.35&&c.r<.62)return 4;if(y>.62)return 6;return 3;}
float scaleOf(int k){if(k==0)return 10.;if(k==1)return 1.8;if(k==2)return 3.2;if(k==3)return 2.8;if(k==4)return 2.1;if(k==5)return 3.4;if(k==6)return 2.6;return 4.;}
float hash21(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float noise2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash21(i),hash21(i+vec2(1,0)),f.x),mix(hash21(i+vec2(0,1)),hash21(i+vec2(1,1)),f.x),f.y);}
vec3 variedTexture(vec2 uv,int k){vec2 p=uv*.25,i=floor(p),f=smoothstep(vec2(0),vec2(1),fract(p));vec2 a=vec2(hash21(i),hash21(i+17.))*7.;vec2 j=i+vec2(1,0),l=i+vec2(0,1),m=i+1.;return mix(mix(texture(materialColor,vec3(uv+a,float(k))).rgb,texture(materialColor,vec3(uv+vec2(hash21(j),hash21(j+17.))*7.,float(k))).rgb,f.x),mix(texture(materialColor,vec3(uv+vec2(hash21(l),hash21(l+17.))*7.,float(k))).rgb,texture(materialColor,vec3(uv+vec2(hash21(m),hash21(m+17.))*7.,float(k))).rgb,f.x),f.y);}
void main(){vec3 normal=normalize(norm),world=pos+worldOffset;int k=classify(col,normal);vec3 rgb=pow(max(col,vec3(0.)),vec3(.78));if(k>=0){vec3 a=abs(normal);vec2 uv=a.x>a.y&&a.x>a.z?world.zy:a.y>a.z?world.xz:world.xy;uv/=scaleOf(k);vec3 tex=texture(materialColor,vec3(uv,float(k))).rgb;if(k==0){tex=variedTexture(uv,k);float variation=noise2(world.xz*.035);rgb=tex*mix(vec3(.78,.76,.58),vec3(1.,.96,.79),variation);}else{if(surfaceLayer==2)rgb=k==1?vec3(.32,.33,.34):k==2?vec3(.71,.69,.65):vec3(.59,.58,.55);rgb*=tex;if(k==3||k==4||k==6){float stain=noise2(world.xz*.6+world.y*.08)*noise2(vec2(world.x+world.z,world.y)*.19);rgb*=1.-.19*stain;}if(k==1){float patch=smoothstep(.72,.85,noise2(world.xz*.4));rgb*=1.-.13*patch;}}
vec3 tn=texture(materialNormal,vec3(uv,float(k))).xyz*2.-1.;vec3 dx=dFdx(world),dy=dFdy(world);vec2 ux=dFdx(uv),uy=dFdy(uv);vec3 t=dx*uy.y-dy*ux.y;vec3 b=-dx*uy.x+dy*ux.x;if(length(t)>1e-5&&length(b)>1e-5&&k!=0&&k!=7){float signDet=sign(ux.x*uy.y-ux.y*uy.x);t=normalize(t)*signDet;b=normalize(b)*signDet;normal=normalize(normal+.24*(t*tn.x+b*tn.y));}}
vec3 sun=normalize(vec3(-.5,.85,.35));vec3 view=normalize(eye-pos),halfv=normalize(sun+view);
float nl=max(dot(normal,sun),0.),nv=max(dot(normal,view),.001),nh=max(dot(normal,halfv),0.),vh=max(dot(view,halfv),0.);
float rough=k==7?.13:k==1?.88:k==2?.76:k==4?.83:k==6?.79:.67;
rough=clamp(rough+(noise2(world.xz*2.7+world.y*.31)-.5)*.12,.08,.98);
float alpha=rough*rough,a2=alpha*alpha,den=nh*nh*(a2-1.)+1.;
float D=a2/(3.14159265*den*den);
float G=.5/max(nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2),.0001);
vec3 F=vec3(.04)+vec3(.96)*pow(1.-vh,5.);
vec3 base=pow(clamp(rgb,0.,1.),vec3(2.2));
vec3 direct=((1.-F)*base/3.14159265+D*G*F)*nl*2.7;
vec3 ambient=base*mix(vec3(.19,.17,.14),vec3(.34,.39,.46),normal.y*.5+.5);
rgb=pow(max(direct+ambient,vec3(0.)),vec3(1./2.2));if(k==7){vec3 reflected=reflect(-view,normal);vec3 sky=mix(vec3(.43,.48,.51),vec3(.39,.62,.83),smoothstep(-.1,.7,reflected.y));float fresnel=.12+.65*pow(1.-max(0.,dot(normal,view)),5.);rgb=mix(rgb,sky,fresnel);}float fog=1.-exp(-distance(pos,eye)*.00085);frag=vec4(mix(clamp(rgb,0.,1.),vec3(.70,.79,.85),fog),1.);}`;
