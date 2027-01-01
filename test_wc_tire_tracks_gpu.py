"""Actual emitted tire-decal GLSL alpha and distance fog; native GLES pixels.
The isolated material probe is not a game screenshot or FPS measurement.
"""
import ctypes as C,re,math
from human_v3_shader_check import E,G,V,I,P,U,S,bind,shader,server,display,config,ctx
F=C.c_float;B=C.c_ubyte
def g(n,r,*a):return bind(G,n,r,*a)
surf=bind(E,'eglCreatePbufferSurface',V,V,V,P)(display,config,(I*5)(0x3057,16,0x3056,16,0x3038))
assert surf and bind(E,'eglMakeCurrent',I,V,V,V,V)(display,surf,surf,ctx)
materials=(-8.,-8.15,-8.30,-8.60)
vertices=(-1,-1,1,-1,1,1,-1,-1,1,1,-1,1)
background=(17,29,43)
def probe(vs,fs):
 pr=g('glCreateProgram',U)()
 for kind,src in ((0x8B31,vs),(0x8B30,fs)):g('glAttachShader',None,U,U)(pr,shader(kind,src))
 g('glLinkProgram',None,U)(pr);ok=I();g('glGetProgramiv',None,U,U,P)(pr,0x8B82,C.byref(ok));assert ok.value
 g('glUseProgram',None,U)(pr)
 loc=lambda n:g('glGetUniformLocation',I,U,S)(pr,n.encode())
 def uni(n,*v):
  l=loc(n)
  if l>=0:g('glUniform'+str(len(v))+'f',None,I,*([F]*len(v)))(l,*v)
 assert loc('wcGrassFade')>=0
 for name,v in {'pose':(0,0,0,0),'scale':(1,1,1),'sky':(.17,.22,.35),'horizon':(.17,.22,.35),'zenith':(.06,.10,.21),'tint':(1,1,1),'eye':(0,3,-5),'fogFar':(180,),'shadowOn':(0,),'wcNearShadowOn':(0,),'ivMaterialsOn':(0,),'interiorLight':(0,),'wet':(0,),'light':(.8,),'sunDirection':(0,1,0),'wcTreeLeafOn':(1,)}.items():uni(name,*v)
 # Same alpha-cutout path as original grass, but known texel for numerical proof.
 tex=U();g('glGenTextures',None,I,C.POINTER(U))(1,C.byref(tex));g('glActiveTexture',None,U)(0x84C0+7);g('glBindTexture',None,U,U)(0x0DE1,tex)
 g('glTexParameteri',None,U,U,I)(0x0DE1,0x2801,0x2601);g('glTexParameteri',None,U,U,I)(0x0DE1,0x2800,0x2601)
 px=(B*4)(48,140,31,255);g('glTexImage2D',None,U,I,I,I,I,I,U,U,V)(0x0DE1,0,0x1908,1,1,0,0x1908,0x1401,px);g('glUniform1i',None,I,I)(loc('wcTreeLeafTex'),7)
 g('glUniform1i',None,I,I)(loc('ivProbeMap'),4);g('glActiveTexture',None,U)(0x84C0)
 g('glViewport',None,I,I,I,I)(0,0,16,16);g('glEnable',None,U)(0x0BE2);g('glBlendFuncSeparate',None,U,U,U,U)(0x0302,0x0303,1,0x0303)
 buf=U();g('glGenBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glBindBuffer',None,U,U)(0x8892,buf.value)
 for name,dim,off in [(b'p',3,0),(b'n',3,12),(b'c',3,24),(b'm',1,36)]:
  ai=g('glGetAttribLocation',I,U,S)(pr,name);assert ai>=0
  g('glEnableVertexAttribArray',None,U)(ai);g('glVertexAttribPointer',None,U,I,U,B,I,V)(ai,dim,0x1406,0,40,V(off))
 def sample(m,d,active):
  # Ground quad centred d metres from the fade origin. The exact projection
  # offsets its screen position, not its world P.xz coordinates.
  matrix=(F*16)(1,0,0,0,0,0,1,0,0,1,0,0,-d,0,0,1)
  g('glUniformMatrix4fv',None,I,I,B,V)(loc('vp'),1,0,matrix);uni('pose',d,0,0,0)
  uni('wcGrassFade',0,0,16,24) if active else uni('wcGrassFade',0,0,0,0)
  data=[]
  for x,z in zip(vertices[::2],vertices[1::2]):data.extend([x,0,z,0,1,0,.205,.151,.09,m])
  vv=(F*len(data))(*data);g('glBufferData',None,U,C.c_ssize_t,V,U)(0x8892,C.sizeof(vv),vv,0x88E8)
  g('glClearColor',None,F,F,F,F)(*[v/255 for v in background],1);g('glClear',None,U)(0x4000);g('glDrawArrays',None,U,I,I)(4,0,6)
  err=g('glGetError',U)();assert err==0,hex(err)
  out=(B*4)();g('glReadPixels',None,I,I,I,I,U,U,V)(8,8,1,1,0x1908,0x1401,out)
  return tuple(out[:3])
 results={(m,d):sample(m,d,False) for m in materials for d in (10,30,45,52,60)}
 for d in (10,30,45,52,60):
  assert results[-8.,d]==background,('zero-alpha material',d,results[-8.,d])
  assert results[-8.60,60]==background,('far-distance cutoff',results[-8.60,60])
 # Exact material blending must change visible pixels, with alpha fade.
 base=results[-8.60,10];delta=lambda c:sum(abs(x-y) for x,y in zip(c,background))
 assert delta(base)>10,('decal invisible',base)
 assert delta(results[-8.15,10])<delta(results[-8.30,10])<delta(base)
 assert delta(results[-8.60,52])<delta(results[-8.60,45])<delta(base)
 print('native GLES tire-decal alpha/fog samples',results,flush=True)
 return len(results)
for label,doc in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
 text=doc.decode();vs=re.search(r'(?:let|const) vs=`(.*?)`;',text,re.S).group(1);fs=re.search(r'(?:let|const) fs=`(.*?)`;',text,re.S).group(1)
 print('PASS',label,probe(vs,fs),'actual decal alpha/fog pixel comparisons',flush=True)
