"""A/B render actual assembled shaders for the grass direct-lamp overwrite.
Probe synthetic scan and blade texture fixtures; no gameplay or FPS claim.
"""
import ctypes as C,re
from human_v3_shader_check import E,G,V,I,P,U,S,bind,shader,server,display,config,ctx
from wc_grass_street_lighting import PAIRS
F=C.c_float;B=C.c_ubyte
def g(n,r,*a):return bind(G,n,r,*a)
surf=bind(E,'eglCreatePbufferSurface',V,V,V,P)(display,config,(I*5)(0x3057,16,0x3056,16,0x3038))
assert surf and bind(E,'eglMakeCurrent',I,V,V,V,V)(display,surf,surf,ctx)
grass=(6.,6.12,6.30,6.40,6.43)
controls=(32.05,7.12,4.35,3.,5.26)
materials=grass+controls
vertices=[(-1,-1),(1,-1),(1,1),(-1,-1),(1,1),(-1,1)]
atlas_dark=(25,32,48);atlas_bright=(185,193,201)
color_inputs=(atlas_dark,atlas_bright)
modes=('day','off','on','outside','soft','both','indoor','fallback-off','fallback-on','legacy-off','legacy-on')
def probe(vs,fs):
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
 for name,v in {'pose':(0,0,0,0),'scale':(1,1,1),'sky':(.17,.22,.35),'horizon':(.17,.22,.35),'zenith':(.06,.10,.21),'tint':(1,1,1),'eye':(0,3,-5),'fogFar':(180,),'shadowOn':(0,),'wcNearShadowOn':(0,),'ivMaterialsOn':(2,),'interiorLight':(0,),'wet':(0,)}.items():uni(name,*v)
 g('glUniform1i',None,I,I)(loc('ivProbeMap'),1)
 # Uniform atlas blobs sample the same color at any UV so the effect cannot
 # depend on fixture texture geometry. Original BRDF, scene shader and blend
 # all execute normally; normals point up, neutral normal XY/roughness texture.
 textures=(U*3)();g('glGenTextures',None,I,C.POINTER(U))(3,textures)
 def bindtex(i,rgb):
  g('glActiveTexture',None,U)(0x84C0+2+i);g('glBindTexture',None,U,U)(0x0DE1,textures[i])
  g('glTexParameteri',None,U,U,I)(0x0DE1,0x2801,0x2601)
  g('glTexParameteri',None,U,U,I)(0x0DE1,0x2800,0x2601)
  g('glUniform1i',None,I,I)(loc(('ivMaterialA','ivMaterialB','wcTreeLeafTex')[i]),2+i)
  px=(B*4)(*rgb,255)
  g('glTexImage2D',None,U,I,I,I,I,I,U,U,V)(0x0DE1,0,0x1908,1,1,0,0x1908,0x1401,px)
 bindtex(1,(128,128,200));uni('wcTreeLeafOn',1)
 g('glViewport',None,I,I,I,I)(0,0,16,16)
 buf=U();g('glGenBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glBindBuffer',None,U,U)(0x8892,buf.value)
 for name,dim,off in [(b'p',3,0),(b'n',3,12),(b'c',3,24),(b'm',1,36)]:
  ai=g('glGetAttribLocation',I,U,S)(pr,name);assert ai>=0
  g('glEnableVertexAttribArray',None,U)(ai);g('glVertexAttribPointer',None,U,I,U,B,I,V)(ai,dim,0x1406,0,40,V(off))
 def sample(material,mode):
  day=mode=='day';indoor=mode=='indoor'
  primary=1 if mode in ('on','outside','both','indoor','fallback-on','legacy-on') else 0
  soft=1 if mode in ('soft','both','indoor') else 0
  uni('interiorLight',1 if indoor else 0)
  uni('ivMaterialsOn',0 if mode.startswith('fallback') else 1 if mode.startswith('legacy') else 2)
  uni('light',1. if day else .12);uni('sunDirection',0,1 if day else -1,0);uni('wcStreetNight',0 if day else 1)
  loclamp=loc('wcLamp[0]');assert loclamp>=0
  gluniform=g('glUniform4fv',None,I,I,V)
  gluniform(loclamp,8,(F*32)(12 if mode=='outside' else 0,4.08,0,primary,*([0.]*28)))
  gluniform(loc('ivSceneLights[0]'),4,(F*16)(0,5.10,0,soft,*([0.]*12)))
  data=[]
  for x,z in vertices:data.extend([x,0,z,0,.707,-.707,.31,.52,.23,material] if material in (6.30,6.40,6.43) else [x,0,z,0,1,0,.31,.52,.23,material])
  vdata=(F*len(data))(*data);g('glBufferData',None,U,C.c_ssize_t,V,U)(0x8892,C.sizeof(vdata),vdata,0x88E8)
  g('glClearColor',None,F,F,F,F)(0,0,0,0);g('glClear',None,U)(0x4000);g('glDrawArrays',None,U,I,I)(4,0,6)
  err=g('glGetError',U)();assert err==0,hex(err)
  px=(B*4)();g('glReadPixels',None,I,I,I,I,U,U,V)(8,8,1,1,0x1908,0x1401,px)
  return tuple(px[:3])
 result={}
 for color in color_inputs:
  bindtex(0,color)
  bindtex(2,(26,120,20) if color==atlas_dark else (150,96,23))
  for m in materials:
   for mode in modes:
    result[m,color,mode]=sample(m,mode)
 for n in (b'p',b'n',b'c',b'm'):
  ai=g('glGetAttribLocation',I,U,S)(pr,n);g('glDisableVertexAttribArray',None,U)(ai)
 g('glDeleteBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glDeleteTextures',None,I,C.POINTER(U))(2,textures)
 g('glDeleteProgram',None,U)(pr)
 return result
for label,doc in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
 text=doc.decode();vs=re.search(r'(?:let|const) vs=`(.*?)`;',text,re.S).group(1);fs=re.search(r'(?:let|const) fs=`(.*?)`;',text,re.S).group(1)
 # Undo only the exact guarded patch anchors, in reverse order. Every other
 # part of the production shader remains byte-for-byte identical.
 oldfs=fs.encode()
 for a,b in reversed(PAIRS):
  assert oldfs.count(b)==1,('missing or duplicated grass illumination anchor',label,b[:100])
  oldfs=oldfs.replace(b,a,1)
 old=probe(vs,oldfs.decode());new=probe(vs,fs)
 for m in materials:
  print(label,m,{mode:(old[m,atlas_dark,mode],new[m,atlas_dark,mode],old[m,atlas_bright,mode],new[m,atlas_bright,mode]) for mode in ('off','on','soft','both','outside')},flush=True)
 for color in color_inputs:
  for m in controls:
   for mode in modes:
    assert new[m,color,mode]==old[m,color,mode],('adjacent material changed',label,m,color,mode)
  for m in grass:
   for mode in ('day','off','outside','soft','indoor','fallback-off','legacy-off'):
    assert new[m,color,mode]==old[m,color,mode],('no primary lamp regression',label,m,color,mode)
   for on,off in (('on','off'),('fallback-on','fallback-off'),('legacy-on','legacy-off')):
    assert old[m,color,on]==old[m,color,off],('old shader did not reproduce light overwrite',label,m,color,on)
    assert sum(new[m,color,on])>sum(new[m,color,off])+12,('grass still fails to receive direct lamp',label,m,color,on)
   # Soft fill and near-pole list can refer to the same lamp. They combine
   # by channel-wise max, not a second additive copy of direct illumination.
   on=new[m,color,'on'];soft=new[m,color,'soft'];both=new[m,color,'both']
   assert all(b<=max(a,c)+2 for a,b,c in zip(on,both,soft)),('duplicate local light',label,m,color,on,soft,both)
 print(label,'all grass light/adjacent material assertions passed',flush=True)
print('Both actual shader variants retain direct grass lighting without duplicate lamps, cone leakage, or no-light regressions.')
