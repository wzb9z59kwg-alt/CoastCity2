"""Actual assembled shader, source-baked Poly Haven atlas and repeating outer-wall UVs.
A/B uses identical geometry, lighting, texture and material IDs, only atlas derivatives differ.
"""
import ctypes as C,re,os
from pathlib import Path
from PIL import Image
import numpy as np
from human_v3_shader_check import E,G,V,I,P,U,S,bind,shader,server,display,config,ctx
F=C.c_float;B=C.c_ubyte
def g(n,r,*a):return bind(G,n,r,*a)
N=96
surf=bind(E,'eglCreatePbufferSurface',V,V,V,P)(display,config,(I*5)(0x3057,N,0x3056,N,0x3038))
assert surf and bind(E,'eglMakeCurrent',I,V,V,V,V)(display,surf,surf,ctx)
OLD='vec3 nr=wcPhotoNormalRough(C.xy,11.+bi);tex=wcPhotoColor(C.xy,11.+bi);'
NEW='vec3 nr=wcStreetPhoto(ivMaterialB,C.xy,11.+bi,distance);tex=wcStreetPhoto(ivMaterialA,C.xy,11.+bi,distance);'
def modernize(s,fragment):
 s=s.replace('precision mediump float;','precision highp float;').replace('varying mediump','varying highp')
 s=re.sub(r'\battribute\b','in',s);s=re.sub(r'\bvarying\b','in' if fragment else 'out',s);s=re.sub(r'\b(?:texture2D|textureCube)\b','texture',s)
 if fragment:s=re.sub(r'\bgl_FragColor\b','cc44FragColor',s);s=re.sub(r'precision (?:highp|mediump) float;',lambda m:m.group(0)+'\nout highp vec4 cc44FragColor;',s,1)
 return '#version 300 es\n#define WC_STREET_GRAD 1\n'+s
textures=(U*2)();g('glGenTextures',None,I,C.POINTER(U))(2,textures)
for i,path in enumerate(('wc_photo_albedo_v5m.jpg','wc_photo_normal_rough_v4m.jpg')):
 im=Image.open(path).convert('RGBA');raw=C.create_string_buffer(im.tobytes());g('glActiveTexture',None,U)(0x84C0+2+i);g('glBindTexture',None,U,U)(0x0DE1,textures[i]);g('glTexParameteri',None,U,U,I)(0x0DE1,0x2801,0x2703);g('glTexParameteri',None,U,U,I)(0x0DE1,0x2800,0x2601);g('glTexParameteri',None,U,U,I)(0x0DE1,0x2802,0x812F);g('glTexParameteri',None,U,U,I)(0x0DE1,0x2803,0x812F);g('glTexImage2D',None,U,I,I,I,I,I,U,U,V)(0x0DE1,0,0x1908,*im.size,0,0x1908,0x1401,raw);g('glGenerateMipmap',None,U)(0x0DE1)
def probe(vs,fs):
 vs,fs=modernize(vs,False),modernize(fs,True);pr=g('glCreateProgram',U)()
 for kind,src in ((0x8B31,vs),(0x8B30,fs)):g('glAttachShader',None,U,U)(pr,shader(kind,src))
 g('glLinkProgram',None,U)(pr);ok=I();g('glGetProgramiv',None,U,U,P)(pr,0x8B82,C.byref(ok));assert ok.value
 g('glUseProgram',None,U)(pr);loc=lambda n:g('glGetUniformLocation',I,U,S)(pr,n.encode())
 def uni(n,*v):
  l=loc(n)
  if l>=0:g('glUniform'+str(len(v))+'f',None,I,*([F]*len(v)))(l,*v)
 for i,n in enumerate(('ivMaterialA','ivMaterialB')):g('glUniform1i',None,I,I)(loc(n),2+i)
 g('glUniform1i',None,I,I)(loc('ivProbeMap'),1)
 mat=(F*16)(1,0,0,0,0,1,0,0,0,0,1,0,0,-3,0,1);g('glUniformMatrix4fv',None,I,I,B,V)(loc('vp'),1,0,mat)
 for n,v in {'pose':(0,0,0,0),'scale':(1,1,1),'sky':(.17,.22,.35),'horizon':(.17,.22,.35),'zenith':(.06,.10,.21),'tint':(1,1,1),'eye':(0,3,7),'fogFar':(180,),'shadowOn':(0,),'wcNearShadowOn':(0,),'ivMaterialsOn':(6,),'ivProbeOn':(0,),'interiorLight':(0,),'wcVehicleTint':(0,),'wet':(0,),'wcTestQuarter':(1,)}.items():uni(n,*v)
 g('glViewport',None,I,I,I,I)(0,0,N,N)
 buf=U();g('glGenBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glBindBuffer',None,U,U)(0x8892,buf.value)
 for n,k,off in [(b'p',3,0),(b'n',3,12),(b'c',3,24),(b'm',1,36)]:
  a=g('glGetAttribLocation',I,U,S)(pr,n);g('glEnableVertexAttribArray',None,U)(a);g('glVertexAttribPointer',None,U,I,U,B,I,V)(a,k,0x1406,0,40,V(off))
 def sample(tag,night,repeat):
  uni('light',.10 if night else 1.);uni('wcStreetNight',1 if night else 0);uni('sunDirection',0,-.707 if night else .707,.707)
  data=[]
  for x,y in [(-1,-1),(1,-1),(1,1),(-1,-1),(1,1),(-1,1)]:data.extend([x,y+3,0,0,0,1,(x+1)*.5*repeat+.035,(1-y)*.5*repeat+.035,.4,tag])
  a=(F*len(data))(*data);g('glBufferData',None,U,C.c_ssize_t,V,U)(0x8892,C.sizeof(a),a,0x88E8)
  g('glClear',None,U)(0x4000);g('glDrawArrays',None,U,I,I)(4,0,6);err=g('glGetError',U)();assert not err,hex(err)
  px=(B*(N*N*4))();g('glReadPixels',None,I,I,I,I,U,U,V)(0,0,N,N,0x1908,0x1401,px)
  return np.frombuffer(px,dtype='u1').reshape(N,N,4)[::-1,:,:3].copy()
 out={(tag,night,r):sample(tag,night,r) for tag,r in ((-123.,4.),(-123.,1.),(4.375,4.),(9.65,4.)) for night in (False,True)}
 for n in (b'p',b'n',b'c',b'm'):g('glDisableVertexAttribArray',None,U)(g('glGetAttribLocation',I,U,S)(pr,n))
 g('glDeleteBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glDeleteProgram',None,U)(pr)
 return out
# World-space derivative changes should concentrate on atlas repeat seams,
# not globally change color, glass emission, or other materials.
ix=(np.arange(N)+.5)/N*4+.035;close=np.abs(ix-np.round(ix))<.055
seams=close[:,None]|close[None,:]
for name,doc in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
 t=doc.decode();vs=re.search(r'(?:let|const) vs=`(.*?)`;',t,re.S).group(1);fs=re.search(r'(?:let|const) fs=`(.*?)`;',t,re.S).group(1)
 if fs.count(OLD)==1:previous=fs;after=fs.replace(OLD,NEW,1)
 else:assert fs.count(NEW)==1;after=fs;previous=fs.replace(NEW,OLD,1)
 A,Z=probe(vs,previous),probe(vs,after)
 for n in (False,True):
  for tag in (4.375,9.65):assert np.array_equal(A[tag,n,4.],Z[tag,n,4.]),(name,'unrelated material',tag,n)
  d=np.abs(A[-123.,n,4.].astype('int16')-Z[-123.,n,4.].astype('int16')).mean(2);print(name,'night' if n else 'day','repeat seam delta',float(d[seams].mean()),'away',float(d[~seams].mean()),flush=True)
  assert d[seams].mean()>1.0 and d[seams].mean()>d[~seams].mean()*2,(name,n,'not localized/visible',d[seams].mean(),d[~seams].mean())
  # The unwrapped interior of single bays remains unchanged (tiny derivative noise allowed).
  one=np.abs(A[-123.,n,1.].astype('int16')-Z[-123.,n,1.].astype('int16')).mean(2);assert one[3:-3,3:-3].mean()<1.0,(name,n,one[3:-3,3:-3].mean())
 if name=='main' and os.environ.get('WC_FACADE_GRAD_IMAGE'):
  Image.fromarray(np.concatenate([np.concatenate([A[-123.,n,4.],Z[-123.,n,4.]],axis=1) for n in (False,True)],axis=0)).save(os.environ['WC_FACADE_GRAD_IMAGE'])
print('PASS: actual baked source atlas wrap seams localized; single bays, geometric glass and streets preserved.')
