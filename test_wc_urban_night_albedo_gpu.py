"""Probe actual assembled main/peace shaders with synthetic scan colors in EGL.
No screenshot or real-device performance claim. Old shader is the same exact
shader with only the new albedo assignment removed for the A/B comparison.
"""
import ctypes as C,re
from human_v3_shader_check import E,G,V,I,P,U,S,bind,shader,server,display,config,ctx
F=C.c_float;B=C.c_ubyte
def g(n,r,*a):return bind(G,n,r,*a)
surf=bind(E,'eglCreatePbufferSurface',V,V,V,P)(display,config,(I*5)(0x3057,32,0x3056,32,0x3038))
assert surf and bind(E,'eglMakeCurrent',I,V,V,V,V)(display,surf,surf,ctx)
patch='if(ivMaterialsOn>1.5&&interiorLight<.5) wcFaceAlbedo=col;'
materials=(32.,1.,33.3,33.45,32.2,33.56,32.05,9.65,4.35)
vertices=[(-1,-1),(1,-1),(1,1),(-1,-1),(1,1),(-1,1)]
atlas_dark=(25,32,48);atlas_bright=(185,193,201)
color_inputs=(atlas_dark,atlas_bright)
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
 textures=(U*2)();g('glGenTextures',None,I,C.POINTER(U))(2,textures)
 def bindtex(i,rgb):
  g('glActiveTexture',None,U)(0x84C0+2+i);g('glBindTexture',None,U,U)(0x0DE1,textures[i])
  g('glTexParameteri',None,U,U,I)(0x0DE1,0x2801,0x2601)
  g('glTexParameteri',None,U,U,I)(0x0DE1,0x2800,0x2601)
  g('glUniform1i',None,I,I)(loc('ivMaterial'+('A' if i==0 else 'B')),2+i)
  px=(B*4)(*rgb,255)
  g('glTexImage2D',None,U,I,I,I,I,I,U,U,V)(0x0DE1,0,0x1908,1,1,0,0x1908,0x1401,px)
 bindtex(1,(128,128,200))
 g('glViewport',None,I,I,I,I)(0,0,32,32)
 buf=U();g('glGenBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glBindBuffer',None,U,U)(0x8892,buf.value)
 for name,dim,off in [(b'p',3,0),(b'n',3,12),(b'c',3,24),(b'm',1,36)]:
  ai=g('glGetAttribLocation',I,U,S)(pr,name);assert ai>=0
  g('glEnableVertexAttribArray',None,U)(ai);g('glVertexAttribPointer',None,U,I,U,B,I,V)(ai,dim,0x1406,0,40,V(off))
 def sample(material,day,lamp,legacy):
  uni('ivMaterialsOn',0 if legacy else 2)
  uni('light',1. if day else .12);uni('sunDirection',0,1 if day else -1,0);uni('wcStreetNight',0 if day else 1)
  loclamp=loc('wcLamp[0]');assert loclamp>=0
  g('glUniform4fv',None,I,I,V)(loclamp,8,(F*32)(0,4.08,0,lamp,*([0.]*28)))
  data=[]
  for x,z in vertices:data.extend([x,0,z,0,1,0,.52,.52,.52,material])
  vdata=(F*len(data))(*data);g('glBufferData',None,U,C.c_ssize_t,V,U)(0x8892,C.sizeof(vdata),vdata,0x88E8)
  g('glClearColor',None,F,F,F,F)(0,0,0,0);g('glClear',None,U)(0x4000);g('glDrawArrays',None,U,I,I)(4,0,6)
  err=g('glGetError',U)();assert err==0,hex(err)
  px=(B*4)();g('glReadPixels',None,I,I,I,I,U,U,V)(16,16,1,1,0x1908,0x1401,px)
  return tuple(px[:3])
 result={}
 for color in color_inputs:
  bindtex(0,color)
  for m in materials:
   for label,day,lamp,legacy in [('day',1,0,0),('night',0,0,0),('lamp',0,1,0),('legacy',0,1,1)]:
    result[m,color,label]=sample(m,day,lamp,legacy)
 for n in (b'p',b'n',b'c',b'm'):
  ai=g('glGetAttribLocation',I,U,S)(pr,n);g('glDisableVertexAttribArray',None,U)(ai)
 g('glDeleteBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glDeleteTextures',None,I,C.POINTER(U))(2,textures)
 g('glDeleteProgram',None,U)(pr)
 return result
for label,doc in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
 text=doc.decode();vs=re.search(r'(?:let|const) vs=`(.*?)`;',text,re.S).group(1);fs=re.search(r'(?:let|const) fs=`(.*?)`;',text,re.S).group(1)
 assert fs.count(patch)==1, 'missing or duplicated urban albedo assignment'
 old=probe(vs,fs.replace(patch,'',1));new=probe(vs,fs)
 for m in materials:
  print(label,m, {mode:(old[m,atlas_dark,mode],old[m,atlas_bright,mode],new[m,atlas_dark,mode],new[m,atlas_bright,mode]) for mode in ('night','lamp','day')},flush=True)
  for color in color_inputs:
   for mode in ('day','legacy'):
    assert new[m,color,mode]==old[m,color,mode],(label,m,color,mode)
 for m in (9.65,4.35):
  for color in color_inputs:
   for mode in ('night','lamp'):
    assert new[m,color,mode]==old[m,color,mode],('existing scanned / window path must remain unchanged',label,m,color,mode)
 for m in (32.,1.,33.3,33.45,32.2,33.56):
  for mode in ('night','lamp'):
   old_contrast=sum(old[m,atlas_bright,mode])-sum(old[m,atlas_dark,mode])
   new_contrast=sum(new[m,atlas_bright,mode])-sum(new[m,atlas_dark,mode])
   assert new_contrast>old_contrast+5,('scan texture contrast washed out',label,m,mode,old_contrast,new_contrast)
print('Both actual game shader variants preserve scanned urban night/lamp contrast without day, glass or legacy regressions.')
