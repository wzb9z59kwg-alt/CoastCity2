"""A/B actual assembled GLSL and repository Poly Haven source atlas, no game FPS claim."""
import ctypes as C,re
from pathlib import Path
from PIL import Image
from human_v3_shader_check import E,G,V,I,P,U,S,bind,shader,server,display,config,ctx
F=C.c_float;B=C.c_ubyte
def g(n,r,*a):return bind(G,n,r,*a)
W=96;H=96
surf=bind(E,'eglCreatePbufferSurface',V,V,V,P)(display,config,(I*5)(0x3057,W,0x3056,H,0x3038))
assert surf and bind(E,'eglMakeCurrent',I,V,V,V,V)(display,surf,surf,ctx)
# Two source atlas variants as actually served by game (mobile 2048x2048).
textures=(U*2)();g('glGenTextures',None,I,C.POINTER(U))(2,textures)
for i,path in enumerate(('wc_photo_albedo_v5m.jpg','wc_photo_normal_rough_v4m.jpg')):
 im=Image.open(path).convert('RGBA');raw=C.create_string_buffer(im.tobytes());g('glActiveTexture',None,U)(0x84C0+2+i);g('glBindTexture',None,U,U)(0x0DE1,textures[i]);g('glTexParameteri',None,U,U,I)(0x0DE1,0x2801,0x2601);g('glTexParameteri',None,U,U,I)(0x0DE1,0x2800,0x2601);g('glTexParameteri',None,U,U,I)(0x0DE1,0x2802,0x812F);g('glTexParameteri',None,U,U,I)(0x0DE1,0x2803,0x812F);g('glTexImage2D',None,U,I,I,I,I,I,U,U,V)(0x0DE1,0,0x1908,*im.size,0,0x1908,0x1401,raw)
def probe(vs,fs):
 pr=g('glCreateProgram',U)()
 for kind,src in ((0x8B31,vs),(0x8B30,fs)):g('glAttachShader',None,U,U)(pr,shader(kind,src))
 g('glLinkProgram',None,U)(pr);ok=I();g('glGetProgramiv',None,U,U,P)(pr,0x8B82,C.byref(ok));assert ok.value
 g('glUseProgram',None,U)(pr);loc=lambda n:g('glGetUniformLocation',I,U,S)(pr,n.encode())
 def uni(n,*v):
  l=loc(n)
  if l>=0:g('glUniform'+str(len(v))+'f',None,I,*([F]*len(v)))(l,*v)
 for i,n in enumerate(('ivMaterialA','ivMaterialB')):g('glUniform1i',None,I,I)(loc(n),2+i)
 g('glUniform1i',None,I,I)(loc('ivProbeMap'),1)
 mat=(F*16)(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1)
 for n,v in {'pose':(0,0,0,0),'scale':(1,1,1),'sky':(.17,.22,.35),'horizon':(.17,.22,.35),'zenith':(.06,.10,.21),'tint':(1,1,1),'eye':(0,2,5),'fogFar':(180,),'shadowOn':(0,),'wcNearShadowOn':(0,),'ivMaterialsOn':(6,),'ivProbeOn':(0,),'interiorLight':(0,),'wcVehicleTint':(0,),'wet':(0,)}.items():uni(n,*v)
 g('glViewport',None,I,I,I,I)(0,0,W,H)
 buf=U();g('glGenBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glBindBuffer',None,U,U)(0x8892,buf.value)
 for n,k,off in [(b'p',3,0),(b'n',3,12),(b'c',3,24),(b'm',1,36)]:
  a=g('glGetAttribLocation',I,U,S)(pr,n);g('glEnableVertexAttribArray',None,U)(a);g('glVertexAttribPointer',None,U,I,U,B,I,V)(a,k,0x1406,0,40,V(off))
 def sample(tag,night,yoff):
  uni('light',.10 if night else 1.);uni('wcStreetNight',1 if night else 0);uni('sunDirection',0,-.707 if night else .707,.707)
  # World-space Y offset (same camera framing), identical UV geometry.
  mat[13]=-yoff;g('glUniformMatrix4fv',None,I,I,B,V)(loc('vp'),1,0,mat)
  data=[]
  for x,y in [(-1,-1),(1,-1),(1,1),(-1,-1),(1,1),(-1,1)]:data.extend([x,y+yoff,0,0,0,1,(x+1)*.5,(1-y)*.5,.4,tag])
  a=(F*len(data))(*data);g('glBufferData',None,U,C.c_ssize_t,V,U)(0x8892,C.sizeof(a),a,0x88E8)
  g('glClear',None,U)(0x4000);g('glDrawArrays',None,U,I,I)(4,0,6);err=g('glGetError',U)();assert not err,hex(err)
  px=(B*(W*H*4))();g('glReadPixels',None,I,I,I,I,U,U,V)(0,0,W,H,0x1908,0x1401,px)
  return Image.frombytes('RGBA',(W,H),bytes(px)).transpose(Image.Transpose.FLIP_TOP_BOTTOM).convert('RGB')
 out={(tag,night,y):sample(tag,night,y) for tag in (-116.,-123.,4.375) for night in (False,True) for y in (1.,3.)}
 for n in (b'p',b'n',b'c',b'm'):g('glDisableVertexAttribArray',None,U)(g('glGetAttribLocation',I,U,S)(pr,n))
 g('glDeleteBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glDeleteProgram',None,U)(pr)
 return out
for name,doc in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
 t=doc.decode();vs=re.search(r'(?:let|const) vs=`(.*?)`;',t,re.S).group(1);fs=re.search(r'(?:let|const) fs=`(.*?)`;',t,re.S).group(1)
 # Actual assembled shader has post-injection replacements so restore only exact changed chunks.
 pairs=[('vec3 painted=tex*mix(vec3(1.),wcArchTint,.42);','float grey=dot(tex,vec3(.2126,.7152,.0722));\n  vec3 painted=wcArchTint*(.30+.88*grey);'),('faceTex=bi<1.5?mix(tex,painted,masonry*.74):tex*mix(vec3(1.),wcArchTint,masonry*.44);','faceTex=bi<1.5?mix(tex,painted,masonry*.80):tex*mix(vec3(1.),wcArchTint,masonry*.52);'),('wcFaceAlbedo=faceTex*shade*footing*reveal;','wcFaceAlbedo=faceTex*shade;'),('vec3 painted=wcFaceAlbedo*mix(vec3(1.),wcArchTint,.42);','float grey=dot(wcFaceAlbedo,vec3(.2126,.7152,.0722));\n   vec3 painted=wcArchTint*(.30+.88*grey);'),('mix(wcFaceAlbedo,painted,.74):wcFaceAlbedo*mix(vec3(1.),wcArchTint,.44);','mix(wcFaceAlbedo,painted,.80):wcFaceAlbedo*mix(vec3(1.),wcArchTint,.52);'),('wcFaceAlbedo*=mix(.76,1.,smoothstep(.0,.68,P.y));','')]
 prev=fs
 for a,b in pairs:assert prev.count(a)==1;prev=prev.replace(a,b,1)
 A,after=probe(vs,prev),probe(vs,fs)
 for time in (False,True):
  for y in (1.,3.):assert A[4.375,time,y].tobytes()==after[4.375,time,y].tobytes(),'actual geometric glazing changed'
 for tag in (-116.,-123.):
  for night in (False,True):
   a,b=A[tag,night,3.],after[tag,night,3.];assert a.tobytes()!=b.tobytes(),(name,tag,night)
   mean=lambda im:sum(sum(p) for p in im.getdata())/(W*H*3)
   print(name,tag,'night' if night else 'day','upper mean before/after',round(mean(a),2),round(mean(b),2),flush=True)
   # Isolate lower wall stripe: effect must add contact darkness rather than a global opaque overlay.
   low=after[tag,night,1.].crop((0,int(H*.82),W,H));upper=after[tag,night,3.].crop((0,int(H*.82),W,H));assert sum(sum(p) for p in low.getdata())<sum(sum(p) for p in upper.getdata()),(name,tag,night)
 if name=='main':
  canvas=Image.new('RGB',(4*W,2*H))
  for row,night in enumerate((False,True)):
   for col,(obj,tag) in enumerate(((A,-116.),(after,-116.),(A,-123.),(after,-123.))):canvas.paste(obj[tag,night,1.],(col*W,row*H))
  canvas.save('/tmp/wc_facade_contact_ab.png')
print('PASS: actual game main/peace source scan shader A/B; exact glass unchanged; contact shading local.')
