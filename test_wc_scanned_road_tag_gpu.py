"""Compare actual assembled mediump material tag classification in both shaders.
The baseline is identical except for the old strict decimal scan-road bounds.
Synthetic texture fixtures test shader path, not gameplay or real-device FPS.
"""
import ctypes as C,re
from human_v3_shader_check import E,G,V,I,P,U,S,bind,shader,server,display,config,ctx
F=C.c_float;B=C.c_ubyte
def g(n,r,*a):return bind(G,n,r,*a)
surf=bind(E,'eglCreatePbufferSurface',V,V,V,P)(display,config,(I*5)(0x3057,16,0x3056,16,0x3038))
assert surf and bind(E,'eglMakeCurrent',I,V,V,V,V)(display,surf,surf,ctx)
old_tag="bool wcScannedRoad=M>32.025&&M<32.075;"
new_tag="bool wcScannedRoad=ivMaterialsOn>1.5&&interiorLight<.5&&M>=32.03125&&M<=32.0625; // Exact binary endpoints include 32.05 after mediump rounding."
materials=(32.,32.05,32.0625,32.2,9.65,9.67,3.,4.35,5.26)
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
 g('glViewport',None,I,I,I,I)(0,0,16,16)
 buf=U();g('glGenBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glBindBuffer',None,U,U)(0x8892,buf.value)
 for name,dim,off in [(b'p',3,0),(b'n',3,12),(b'c',3,24),(b'm',1,36)]:
  ai=g('glGetAttribLocation',I,U,S)(pr,name);assert ai>=0
  g('glEnableVertexAttribArray',None,U)(ai);g('glVertexAttribPointer',None,U,I,U,B,I,V)(ai,dim,0x1406,0,40,V(off))
 def sample(material,day,lamp,legacy,indoor):
  uni('interiorLight',indoor)
  uni('ivMaterialsOn',0 if legacy else 2)
  uni('light',1. if day else .12);uni('sunDirection',0,1 if day else -1,0);uni('wcStreetNight',0 if day else 1)
  loclamp=loc('wcLamp[0]');assert loclamp>=0
  g('glUniform4fv',None,I,I,V)(loclamp,8,(F*32)(0,4.08,0,lamp,*([0.]*28)))
  data=[]
  for x,z in vertices:data.extend([x,0,z,0,1,0,.52,.52,.52,material])
  vdata=(F*len(data))(*data);g('glBufferData',None,U,C.c_ssize_t,V,U)(0x8892,C.sizeof(vdata),vdata,0x88E8)
  g('glClearColor',None,F,F,F,F)(0,0,0,0);g('glClear',None,U)(0x4000);g('glDrawArrays',None,U,I,I)(4,0,6)
  err=g('glGetError',U)();assert err==0,hex(err)
  px=(B*4)();g('glReadPixels',None,I,I,I,I,U,U,V)(8,8,1,1,0x1908,0x1401,px)
  return tuple(px[:3])
 result={}
 for color in color_inputs:
  bindtex(0,color)
  for m in materials:
   for label,day,lamp,legacy,indoor in [('day',1,0,0,0),('night',0,0,0,0),('lamp',0,1,0,0),('legacy',0,1,1,0),('indoor',0,1,0,1)]:
    result[m,color,label]=sample(m,day,lamp,legacy,indoor)
 for n in (b'p',b'n',b'c',b'm'):
  ai=g('glGetAttribLocation',I,U,S)(pr,n);g('glDisableVertexAttribArray',None,U)(ai)
 g('glDeleteBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glDeleteTextures',None,I,C.POINTER(U))(2,textures)
 g('glDeleteProgram',None,U)(pr)
 return result
for label,doc in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
 text=doc.decode();vs=re.search(r'(?:let|const) vs=`(.*?)`;',text,re.S).group(1);fs=re.search(r'(?:let|const) fs=`(.*?)`;',text,re.S).group(1)
 assert fs.count(new_tag)==1 and old_tag not in fs, 'missing or duplicated scan-road classification'
 old=probe(vs,fs.replace(new_tag,old_tag,1));new=probe(vs,fs)
 for m in materials:
  print(label,m, {mode:(old[m,atlas_dark,mode],old[m,atlas_bright,mode],new[m,atlas_dark,mode],new[m,atlas_bright,mode]) for mode in ('night','lamp','day')},flush=True)
 for color in color_inputs:
  # Untagged street, facility runway material, existing sidewalk/joints and
  # windows must be pixel-identical under the exact full shader A/B.
  for m in (32.,32.2,9.65,9.67,3.,4.35,5.26):
   for mode in ('day','night','lamp','legacy','indoor'):
    assert new[m,color,mode]==old[m,color,mode],(label,m,color,mode)
  for m in (32.05,32.0625):
   for mode in ('legacy','indoor'):
    assert new[m,color,mode]==new[32.,color,mode],('procedural fallback lost',label,m,color,mode)
   for mode in ('day','night','lamp'):
    a=new[m,color,mode];b=new[32.,color,mode]
    assert sum(abs(x-y) for x,y in zip(a,b))>6,('tag still falling into ordinary road',label,m,color,mode,a,b)
  for mode in ('day','night','lamp'):
   # Shader mediump approximates 32.05 by 32.0625 on binary16 devices.
   a=new[32.05,color,mode];b=new[32.0625,color,mode]
   assert sum(abs(x-y) for x,y in zip(a,b))<=3,('road tag not stable under quantization',label,color,mode,a,b)
print('Both actual shader variants retain the scanned street path at both exact and binary16-rounded tag values, without modifying ordinary roads, runway, sidewalks or windows.')
