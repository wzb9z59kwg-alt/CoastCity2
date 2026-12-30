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
  const aniso=gl.getExtension("EXT_texture_filter_anisotropic");if(aniso){const limit=gl.getParameter(aniso.MAX_TEXTURE_MAX_ANISOTROPY_EXT);if(Number.isFinite(limit)&&limit>1)gl.texParameterf(gl.TEXTURE_2D_ARRAY,aniso.TEXTURE_MAX_ANISOTROPY_EXT,Math.min(8,limit));}
 }return {bind(program){for(let i=0;i<2;i++){gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D_ARRAY,textures[i]);gl.uniform1i(gl.getUniformLocation(program,i?'materialNormal':'materialColor'),i);}},dispose(){for(const t of textures)gl.deleteTexture(t);textures.length=0;}};}catch(e){for(const t of textures)gl.deleteTexture(t);throw e;}
}
export const materialFragment=`#version 300 es
precision highp float;precision highp sampler2DArray;
in vec3 col;in vec3 norm;in vec3 pos;uniform vec3 eye;uniform vec3 worldOffset;uniform int surfaceLayer;uniform sampler2DArray materialColor;uniform sampler2DArray materialNormal;out vec4 frag;
int classify(vec3 c,vec3 n){if(surfaceLayer==1)return 0;if(surfaceLayer==2)return c.r<.2?1:c.r>.49?2:6;if(surfaceLayer==4)return 6;if(surfaceLayer!=3)return -1;float y=abs(n.y);if(c.b>c.r*1.17&&c.b>c.g*1.015&&y<.75)return 7;if(y>.38&&c.r>c.b*1.12)return 5;if(y<.6&&c.r>c.b*1.35&&c.r<.62)return 4;if(y>.62)return 6;return 3;}
float scaleOf(int k){if(k==0)return 10.;if(k==1)return 1.8;if(k==2)return 3.2;if(k==3)return 2.8;if(k==4)return 2.1;if(k==5)return 3.4;if(k==6)return 2.6;return 4.;}
float hash21(vec2 p){return fract(sin(dot(mod(p,4096.),vec2(127.1,311.7)))*43758.5453);}
float noise2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash21(i),hash21(i+vec2(1,0)),f.x),mix(hash21(i+vec2(0,1)),hash21(i+vec2(1,1)),f.x),f.y);}
vec3 sampleLayer(sampler2DArray tex,vec2 uv,int k,vec2 dx,vec2 dy){return textureGrad(tex,vec3(uv,float(k)),dx,dy).rgb;}
vec3 varied(vec2 uv,int k,vec2 dx,vec2 dy){vec2 i=floor(uv*.25),f=smoothstep(vec2(0),vec2(1),fract(uv*.25));vec2 j=i+vec2(1,0),l=i+vec2(0,1),m=i+1.;return mix(mix(sampleLayer(materialColor,uv+vec2(hash21(i),hash21(i+17.))*7.,k,dx,dy),sampleLayer(materialColor,uv+vec2(hash21(j),hash21(j+17.))*7.,k,dx,dy),f.x),mix(sampleLayer(materialColor,uv+vec2(hash21(l),hash21(l+17.))*7.,k,dx,dy),sampleLayer(materialColor,uv+vec2(hash21(m),hash21(m+17.))*7.,k,dx,dy),f.x),f.y);}
vec3 perturb(vec3 n,vec3 dx,vec3 dy,vec2 ux,vec2 uy,vec2 slope){float d=ux.x*uy.y-ux.y*uy.x;vec3 t=dx*uy.y-dy*ux.y,b=-dx*uy.x+dy*ux.x;if(abs(d)<1e-10||length(t)<1e-8||length(b)<1e-8)return n;return normalize(n+sign(d)*(normalize(t)*slope.x+normalize(b)*slope.y));}
// IEC 61966-2-1 transfer curves; lighting stays in linear space.
vec3 srgbToLinear(vec3 c){c=clamp(c,0.,1.);return mix(c/12.92,pow((c+.055)/1.055,vec3(2.4)),step(vec3(.04045),c));}
vec3 linearToSrgb(vec3 c){c=max(c,vec3(0.));return mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(vec3(.0031308),c));}
vec3 surfaceNormal(vec3 n,vec3 dx,vec3 dy,vec2 uv,vec2 ux,vec2 uy,int k,float fade,out float variance){
 vec3 tn=sampleLayer(materialNormal,uv,k,ux,uy)*2.-1.;
 vec3 detail=sampleLayer(materialNormal,uv*5.31+vec2(.17,.43),k,ux*5.31,uy*5.31)*2.-1.;
 // Filtered normal length estimates subpixel normal variance (Toksvig-style).
 variance=clamp(1.-length(tn),0.,.35)*.22+clamp(1.-length(detail),0.,.35)*.05*fade;
 return perturb(n,dx,dy,ux,uy,tn.xy*.42+detail.xy*.13*fade);
}
float cracks(vec2 p,float width){vec2 q=p+vec2(noise2(p*3.1),noise2(p*3.1+19.))*.32;vec2 cell=floor(q),f=fract(q);float a=1e6,b=1e6;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=vec2(float(x),float(y)),h=cell+g;vec2 v=g+vec2(hash21(h),hash21(h+31.7))-f;float d=dot(v,v);if(d<a){b=a;a=d;}else b=min(b,d);}float e=sqrt(b)-sqrt(a);return (1.-smoothstep(.009,.009+max(width,.012),e))*smoothstep(.52,.8,noise2(p*.39+12.));}
void main(){vec3 normal=normalize(norm),world=pos+worldOffset,dx=dFdx(world),dy=dFdy(world);int k=classify(col,normal);vec3 rgb=pow(max(col,vec3(0.)),vec3(.78));float dist=distance(pos,eye),nearFade=1.-smoothstep(12.,42.,dist),oil=0.,damage=0.,normalMapVariance=0.;float rough=k==7?.13:k==1?.88:k==2?.76:k==4?.83:k==6?.79:.67;
if(k>=0){vec3 a=abs(normal);float s=scaleOf(k);vec3 p=world/s,px=dx/s,py=dy/s;vec2 uv,ux,uy;if(a.x>a.y&&a.x>a.z){uv=p.zy;ux=px.zy;uy=py.zy;}else if(a.y>a.z){uv=p.xz;ux=px.xz;uy=py.xz;}else{uv=p.xy;ux=px.xy;uy=py.xy;}vec3 tex=sampleLayer(materialColor,uv,k,ux,uy);if(k==0||k==1)tex=varied(uv,k,ux,uy);if(k==3||k==6){vec3 w=pow(a,vec3(6.));w/=max(dot(w,vec3(1.)),.001);tex=sampleLayer(materialColor,p.zy,k,px.zy,py.zy)*w.x+sampleLayer(materialColor,p.xz,k,px.xz,py.xz)*w.y+sampleLayer(materialColor,p.xy,k,px.xy,py.xy)*w.z;}
if(k==0){rgb=tex*mix(vec3(.78,.76,.58),vec3(1.,.96,.79),noise2(world.xz*.035));}else{if(surfaceLayer==2)rgb=k==1?vec3(.32,.33,.34):k==2?vec3(.71,.69,.65):vec3(.59,.58,.55);rgb*=tex;}
float grain=noise2(uv*83.);float detailFade=1.-smoothstep(.012,.045,max(length(ux),length(uy)));grain=mix(.5,grain,detailFade);if(k==1){float repairMask=smoothstep(.72,.85,noise2(world.xz*.4));oil=smoothstep(.83,.94,noise2(world.xz*1.4))*nearFade;damage=cracks(world.xz*1.35,max(length(dx.xz),length(dy.xz))*1.35)*nearFade;rgb*=1.-.13*repairMask-.34*damage-.28*oil;rough-=oil*.33;rgb*=mix(.91,1.09,grain);}if(k==3||k==4||k==6){float stain=noise2(world.xz*.6+world.y*.08)*noise2(vec2(world.x+world.z,world.y)*.19);float streak=pow(noise2(vec2(uv.x*28.,uv.y*.8)),4.)*nearFade;rgb*=1.-.22*stain-.12*streak;rgb*=mix(.92,1.08,grain);rough+=stain*.10;}
if(k!=0&&k!=7){
 if(k==3||k==6){vec3 w=pow(a,vec3(6.));w/=max(dot(w,vec3(1.)),.001);float vx,vy,vz;
 vec3 nx=surfaceNormal(normal,dx,dy,p.zy,px.zy,py.zy,k,nearFade,vx);
 vec3 ny=surfaceNormal(normal,dx,dy,p.xz,px.xz,py.xz,k,nearFade,vy);
 vec3 nz=surfaceNormal(normal,dx,dy,p.xy,px.xy,py.xy,k,nearFade,vz);
 normal=normalize(nx*w.x+ny*w.y+nz*w.z);normalMapVariance=dot(w,vec3(vx,vy,vz));
 }else normal=surfaceNormal(normal,dx,dy,uv,ux,uy,k,nearFade,normalMapVariance);
}
rough+= (grain-.5)*.11;}
rough=clamp(rough,.08,.98);vec3 sun=normalize(vec3(-.5,.85,.35));vec3 view=normalize(eye-pos),halfv=normalize(sun+view);float nl=max(dot(normal,sun),0.),nv=max(dot(normal,view),.001),nh=max(dot(normal,halfv),0.),vh=max(dot(view,halfv),0.);float variance=min(.15,max(dot(dFdx(normal),dFdx(normal)),dot(dFdy(normal),dFdy(normal))));float alpha=clamp(sqrt(rough*rough*rough*rough+variance+normalMapVariance),.0064,1.),a2=alpha*alpha,den=nh*nh*(a2-1.)+1.;float D=a2/(3.14159265*den*den);float G=.5/max(nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2),.0001);vec3 F=vec3(.04)+vec3(.96)*pow(1.-vh,5.);vec3 base=srgbToLinear(rgb);vec3 direct=((1.-F)*base/3.14159265+D*G*F)*nl*2.7;vec3 ambient=base*mix(vec3(.19,.17,.14),vec3(.34,.39,.46),normal.y*.5+.5);rgb=linearToSrgb(direct+ambient);if(k==7){vec3 reflected=reflect(-view,normal);vec3 sky=mix(vec3(.43,.48,.51),vec3(.39,.62,.83),smoothstep(-.1,.7,reflected.y));float fresnel=.04+.96*pow(1.-max(0.,dot(normal,view)),5.);rgb=mix(rgb,sky,fresnel);}float fog=1.-exp(-dist*.00085);frag=vec4(mix(clamp(rgb,0.,1.),vec3(.70,.79,.85),fog),1.);}
`;
