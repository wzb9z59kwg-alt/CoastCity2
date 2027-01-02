"""Actual emitted game GLSL A/B with original repository Poly Haven PBR atlas."""
import ctypes as C,re,os
from pathlib import Path
import numpy as np
from PIL import Image
from human_v3_shader_check import E,G,V,I,P,U,S,bind,shader,server,display,config,ctx
from wc_real_street_surface import edits_for_source
F=C.c_float;B=C.c_ubyte
def g(n,r,*a):return bind(G,n,r,*a)
N=96
surf=bind(E,'eglCreatePbufferSurface',V,V,V,P)(display,config,(I*5)(0x3057,N,0x3056,N,0x3038))
assert surf and bind(E,'eglMakeCurrent',I,V,V,V,V)(display,surf,surf,ctx)
materials=(32.05,9.65,9.67,9.5625,9.71875,32.2,33.5,33.55,3.,4.35,5.26)
beforeTag={9.5625:33.55,9.71875:33.5}
# Compare full original and candidate shader, source geometry tags only.
paths=[Path(__file__).with_name('wc_photo_albedo_v5.jpg'),Path(__file__).with_name('wc_photo_normal_rough_v4.jpg')]
atlas=[np.ascontiguousarray(Image.open(p).convert('RGBA')) for p in paths]
verts=[(-1,-1),(1,-1),(1,1),(-1,-1),(1,1),(-1,1)]
def modernize(s,fragment):
 s=s.replace('precision mediump float;','precision highp float;').replace('varying mediump','varying highp')
 s=re.sub(r'\battribute\b','in',s);s=re.sub(r'\bvarying\b','in' if fragment else 'out',s);s=re.sub(r'\b(?:texture2D|textureCube)\b','texture',s)
 if fragment:s=re.sub(r'\bgl_FragColor\b','cc44FragColor',s);s=re.sub(r'precision (?:highp|mediump) float;',lambda m:m.group(0)+'\nout highp vec4 cc44FragColor;',s,1)
 return '#version 300 es\n#define WC_STREET_GRAD 1\n'+s
def probe(vs,fs,baseline):
 if os.environ.get('WC_STREET_TEST_WEBGL2','1')=='1':vs,fs=modernize(vs,False),modernize(fs,True)
 pr=g('glCreateProgram',U)()
 for kind,src in ((0x8B31,vs),(0x8B30,fs)):g('glAttachShader',None,U,U)(pr,shader(kind,src))
 g('glLinkProgram',None,U)(pr);ok=I();g('glGetProgramiv',None,U,U,P)(pr,0x8B82,C.byref(ok));assert ok.value
 g('glUseProgram',None,U)(pr)
 loc=lambda n:g('glGetUniformLocation',I,U,S)(pr,n.encode())
 def uni(n,*v):
  l=loc(n)
  if l>=0:g('glUniform'+str(len(v))+'f',None,I,*([F]*len(v)))(l,*v)
 matrix=(F*16)(1,0,0,0,0,0,1,0,0,1,0,0,0,0,0,1)
 g('glUniformMatrix4fv',None,I,I,B,V)(loc('vp'),1,0,matrix)
 for name,v in {'pose':(0,0,0,0),'scale':(1,1,1),'sky':(.17,.22,.35),'horizon':(.17,.22,.35),'zenith':(.06,.10,.21),'tint':(1,1,1),'eye':(0,3,-5),'fogFar':(180,),'shadowOn':(0,),'wcNearShadowOn':(0,),'ivMaterialsOn':(6,),'interiorLight':(0,),'wet':(0,)}.items():uni(name,*v)
 g('glUniform1i',None,I,I)(loc('ivProbeMap'),1)
 textures=(U*2)();g('glGenTextures',None,I,C.POINTER(U))(2,textures)
 for i,data in enumerate(atlas):
  h,w=data.shape[:2];g('glActiveTexture',None,U)(0x84C0+2+i);g('glBindTexture',None,U,U)(0x0DE1,textures[i])
  for k,v in [(0x2801,0x2703),(0x2800,0x2601),(0x2802,0x812F),(0x2803,0x812F)]:g('glTexParameteri',None,U,U,I)(0x0DE1,k,v)
  g('glUniform1i',None,I,I)(loc('ivMaterial'+('A' if i==0 else 'B')),2+i)
  g('glTexImage2D',None,U,I,I,I,I,I,U,U,V)(0x0DE1,0,0x1908,w,h,0,0x1908,0x1401,data.ctypes.data)
  g('glGenerateMipmap',None,U)(0x0DE1)
 g('glViewport',None,I,I,I,I)(0,0,N,N)
 buf=U();g('glGenBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glBindBuffer',None,U,U)(0x8892,buf.value)
 for name,dim,off in [(b'p',3,0),(b'n',3,12),(b'c',3,24),(b'm',1,36)]:
  ai=g('glGetAttribLocation',I,U,S)(pr,name);assert ai>=0
  g('glEnableVertexAttribArray',None,U)(ai);g('glVertexAttribPointer',None,U,I,U,B,I,V)(ai,dim,0x1406,0,40,V(off))
 def sample(material,day,wet,lamp):
  uni('light',1. if day else .12);uni('wet',wet);uni('sunDirection',.25,1 if day else -1,.35);uni('wcStreetNight',0 if day else 1)
  loclamp=loc('wcLamp[0]');assert loclamp>=0
  g('glUniform4fv',None,I,I,V)(loclamp,8,(F*32)(0,4.08,0,lamp,*([0.]*28)))
  color=(.34,.35,.36) if material==32.05 else (.42,.42,.39) if material==9.67 else (.59,.57,.53) if material==9.5625 else (.48,.47,.44) if material==9.71875 else (.54,.53,.49)
  m=beforeTag.get(material,material) if baseline else material
  data=[]
  for x,z in verts:data.extend([x,0,z,0,1,0,*color,m])
  vdata=(F*len(data))(*data);g('glBufferData',None,U,C.c_ssize_t,V,U)(0x8892,C.sizeof(vdata),vdata,0x88E8)
  g('glClearColor',None,F,F,F,F)(0,0,0,0);g('glClear',None,U)(0x4000);g('glDrawArrays',None,U,I,I)(4,0,6)
  assert g('glGetError',U)()==0
  px=(B*(N*N*4))();g('glReadPixels',None,I,I,I,I,U,U,V)(0,0,N,N,0x1908,0x1401,px)
  return np.frombuffer(px,dtype='u1').reshape(N,N,4)[::-1,:,:3].copy()
 result={}
 for m in materials:
  for mode,day,wet,lamp in [('dry',1,0,0),('wet',1,1,0),('night',0,0,1)]:
   result[m,mode]=sample(m,day,wet,lamp)
 for nm in (b'p',b'n',b'c',b'm'):
  ai=g('glGetAttribLocation',I,U,S)(pr,nm);g('glDisableVertexAttribArray',None,U)(ai)
 g('glDeleteBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glDeleteTextures',None,I,C.POINTER(U))(2,textures);g('glDeleteProgram',None,U)(pr)
 return result
for name,doc in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
 text=doc.decode();vs=re.search(r'(?:let|const) vs=`(.*?)`;',text,re.S).group(1);fs=re.search(r'(?:let|const) fs=`(.*?)`;',text,re.S).group(1)
 old=[(a.decode(),b.decode()) for a,b in edits_for_source(fs.encode()) if b'wcLocalNewCityActive' not in b and not b.startswith(b'[.59') and not b.startswith(b"return '#version")]
 baseline=fs
 for a,b in reversed(old):
  assert baseline.count(b)==1,repr(b[:100]);baseline=baseline.replace(b,a,1)
 A=probe(vs,baseline,True);Z=probe(vs,fs,False)
 for m in materials:
  for mode in ('dry','wet','night'):
   a,z=A[m,mode],Z[m,mode];delta=np.abs(a.astype('int16')-z).mean()
   print(name,m,mode,round(float(delta),3), 'mean',tuple(np.mean(z,axis=(0,1)).round(2)),flush=True)
   if m in (32.2,33.5,33.55,3.,4.35,5.26):assert np.array_equal(a,z),(name,m,mode,delta)
  if m in (32.05,9.65,9.67,9.5625,9.71875):assert np.abs(A[m,'dry'].astype('int16')-Z[m,'dry']).mean()>1,(name,m)
 assert np.abs(Z[32.05,'dry'].astype('int16')-Z[32.05,'wet']).mean()>1
 if name=='main' and os.environ.get('WC_STREET_TEST_IMAGE'):
  rows=[]
  for m in materials[:5]:
   rows.append(np.concatenate([A[m,k] for k in ('dry','wet','night')]+[Z[m,k] for k in ('dry','wet','night')],axis=1))
  Image.fromarray(np.concatenate(rows,axis=0)).save(os.environ['WC_STREET_TEST_IMAGE'])
 print(name,'actual shader and original atlas A/B pass',flush=True)
