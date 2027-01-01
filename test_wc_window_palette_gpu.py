"""Actual main/peace window palette A/B with authored source RGB and baked bays.
Only the window palette patch anchors are undone, not unrelated scene shaders.
Synthetic pixel fixtures, no gameplay or device FPS claim.
"""
import ctypes as C,re
from human_v3_shader_check import E,G,V,I,P,U,S,bind,shader,server,display,config,ctx
from wc_window_palette import PAIRS
F=C.c_float;B=C.c_ubyte
def g(n,r,*a):return bind(G,n,r,*a)
surf=bind(E,'eglCreatePbufferSurface',V,V,V,P)(display,config,(I*5)(0x3057,16,0x3056,16,0x3038))
assert surf and bind(E,'eglMakeCurrent',I,V,V,V,V)(display,surf,surf,ctx)
colors=((1,.48,.12),(.42,.70,1),(1,.85,.53),(.76,.49,1),(.55,1,.75),(.12,.16,.19))
vertices=[(-1,-1),(1,-1),(1,1),(-1,-1),(1,1),(-1,1)]
origin=(0,0,0)
cases={}
for i,c in enumerate(colors):
 for tag,group in ((4.35,'regular'),(4.375,'near')):
  cases[group,i]=(tag,c,origin,0,0)
# Actual source fallback uses C.xy top-origin bay UV and C.b stable seed;
# .34375,.34375 samples a real window polygon in the 16x16 fallback mask.
for j in range(8):
 cases['baked',j]=(-48,(j+.34375,-1+.34375,.5),origin,0,0)
 cases['bakedOpaque',j]=(-48,(j+.03125,-1+.03125,.5),origin,0,0)
 # Ready source atlas uses real normal-roughness B as a pane mask. Probe
 # both glass B=0 and opaque B=200 without replacing shader material logic.
 cases['bakedAtlas',j]=(-48,(j+.34375,-1+.34375,.5),origin,0,0,5,0)
 cases['bakedAtlasOpaque',j]=(-48,(j+.03125,-1+.03125,.5),origin,0,0,5,200)
 # Classic window shader selects panes by world bay/floor. Keep sample away
 # from the mullion and exact cell edges.
 cases['classic',j]=(2.,(.6,.5,.4),(-(j+.30)*2.5,1.5,0),0,0)
 cases['classicOpaque',j]=(2.,(.6,.5,.4),(-(j+.02)*2.5,.15,0),0,0)
cases['control',0]=(4.03,(.32,.42,.52),origin,1,0)
cases['control',1]=(4.375,colors[0],origin,1,0)
cases['control',2]=(4.375,colors[0],origin,0,1)
cases['control',3]=(4.405,colors[1],origin,0,0)
cases['control',4]=(-41,(.34375,.34375,.5),origin,0,0)
cases['control',5]=(32.05,(.34,.35,.36),origin,0,0)
def probe(vs,fs):
 
 pr=g('glCreateProgram',U)()
 for kind,src in ((0x8B31,vs),(0x8B30,fs)):g('glAttachShader',None,U,U)(pr,shader(kind,src))
 g('glLinkProgram',None,U)(pr);ok=I();g('glGetProgramiv',None,U,U,P)(pr,0x8B82,C.byref(ok));assert ok.value
 g('glUseProgram',None,U)(pr)
 loc=lambda n:g('glGetUniformLocation',I,U,S)(pr,n.encode())
 def uni(n,*v):
  l=loc(n)
  if l>=0:g('glUniform'+str(len(v))+'f',None,I,*([F]*len(v)))(l,*v)
 matrix=(F*16)(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1)
 g('glUniformMatrix4fv',None,I,I,B,V)(loc('vp'),1,0,matrix)
 for name,v in {'pose':(0,0,0,0),'scale':(1,1,1),'sky':(.17,.22,.35),'horizon':(.17,.22,.35),'zenith':(.06,.10,.21),'tint':(1,1,1),'eye':(0,0,5),'fogFar':(180,),'shadowOn':(0,),'wcNearShadowOn':(0,),'ivMaterialsOn':(0,),'wet':(0,)}.items():uni(name,*v)
 g('glUniform1i',None,I,I)(loc('ivProbeMap'),1)
 textures=(U*2)();g('glGenTextures',None,I,C.POINTER(U))(2,textures)
 def tex(i,rgb):
  g('glActiveTexture',None,U)(0x84C0+2+i);g('glBindTexture',None,U,U)(0x0DE1,textures[i]);g('glTexParameteri',None,U,U,I)(0x0DE1,0x2801,0x2601);g('glTexParameteri',None,U,U,I)(0x0DE1,0x2800,0x2601)
  g('glUniform1i',None,I,I)(loc(('ivMaterialA','ivMaterialB')[i]),2+i)
  px=(B*4)(*rgb,255);g('glTexImage2D',None,U,I,I,I,I,I,U,U,V)(0x0DE1,0,0x1908,1,1,0,0x1908,0x1401,px)
 tex(0,(142,108,76));tex(1,(128,128,200))
 g('glViewport',None,I,I,I,I)(0,0,16,16)
 buf=U();g('glGenBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glBindBuffer',None,U,U)(0x8892,buf.value)
 for name,dim,off in [(b'p',3,0),(b'n',3,12),(b'c',3,24),(b'm',1,36)]:
  ai=g('glGetAttribLocation',I,U,S)(pr,name);assert ai>=0
  g('glEnableVertexAttribArray',None,U)(ai);g('glVertexAttribPointer',None,U,I,U,B,I,V)(ai,dim,0x1406,0,40,V(off))
 def sample(tag,rgb,time,pose,vehicle=0,interior=0,photo=0,roughness=200):
  uni('ivMaterialsOn',photo)
  if photo>4.5:tex(1,(128,128,roughness))
  x,y,z=pose;uni('pose',x,y,z,0);uni('eye',x,y,z+5)
  matrix=(F*16)(1,0,0,0,0,1,0,0,0,0,1,0,-x,-y,-z,1)
  g('glUniformMatrix4fv',None,I,I,B,V)(loc('vp'),1,0,matrix)
  day={'day':1.,'dusk':.36,'night':.10}[time];night={'day':0.,'dusk':.5,'night':1.}[time]
  uni('light',day);uni('wcStreetNight',night);uni('sunDirection',0,.707 if time=='day' else -.707,.707)
  uni('wcVehicleTint',vehicle);uni('interiorLight',interior)
  data=[]
  for px,py in vertices:data.extend([px,py,0,0,0,1,*rgb,tag])
  vdata=(F*len(data))(*data);g('glBufferData',None,U,C.c_ssize_t,V,U)(0x8892,C.sizeof(vdata),vdata,0x88E8)
  g('glClearColor',None,F,F,F,F)(0,0,0,0);g('glClear',None,U)(0x4000);g('glDrawArrays',None,U,I,I)(4,0,6)
  err=g('glGetError',U)();assert err==0,hex(err)
  px=(B*4)();g('glReadPixels',None,I,I,I,I,U,U,V)(8,8,1,1,0x1908,0x1401,px)
  return tuple(px[:3])
 results={}
 for k,args in cases.items():
  for time in ('day','dusk','night'):
   results[k,time]=sample(args[0],args[1],time,*args[2:])
 for n in (b'p',b'n',b'c',b'm'):
  ai=g('glGetAttribLocation',I,U,S)(pr,n);g('glDisableVertexAttribArray',None,U)(ai)
 g('glDeleteBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glDeleteTextures',None,I,C.POINTER(U))(2,textures);g('glDeleteProgram',None,U)(pr)
 return results
for label,doc in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
 text=doc.decode();vs=re.search(r'(?:let|const) vs=`(.*?)`;',text,re.S).group(1);fs=re.search(r'(?:let|const) fs=`(.*?)`;',text,re.S).group(1)
 oldfs=fs.encode()
 for a,b in reversed(PAIRS):
  assert oldfs.count(b)==1,('missing palette anchor',label,b[:100])
  oldfs=oldfs.replace(b,a,1)
 assert re.search(r'float hash2\(vec2 v\)\{.*?\}',oldfs.decode()).group(0)==re.search(r'float hash2\(vec2 v\)\{.*?\}',fs).group(0)
 old=probe(vs,oldfs.decode());new=probe(vs,fs)
 for k in cases:
  assert old[k,'day']==new[k,'day'],('day regression',label,k,old[k,'day'],new[k,'day'])
  print(label,k,'old night',old[k,'night'],'new night',new[k,'night'],'day',new[k,'day'],flush=True)
  if k[0] in ('control','bakedOpaque','bakedAtlasOpaque','classicOpaque'):
   for time in ('dusk','night'):assert old[k,time]==new[k,time],('non-pane emission changed',label,k,time,old[k,time],new[k,time])
  else:
   assert sum(new[k,'day'])<sum(new[k,'dusk'])<sum(new[k,'night']),('window transition not monotonic',label,k,new[k,'day'],new[k,'dusk'],new[k,'night'])
   assert sum(new[k,'night'])>sum(new[k,'day'])+80,('actual pane failed to light',label,k,new[k,'day'],new[k,'night'])
 for i in range(len(colors)):
  for time in ('day','dusk','night'):
   assert new[('regular',i),time]==new[('near',i),time],('source/ordinary palette mismatch',label,i,time)
 explicit=[new[('regular',i),'night'] for i in range(len(colors))]
 assert len(set(explicit[:5]))==5,(label,'authored palette collapsed',explicit)
 warm,blue,yellow,purple,green,subdued=explicit
 assert warm[0]>warm[1]>warm[2] and blue[2]>blue[0]+20 and yellow[0]>yellow[2]+20 and purple[0]>purple[1] and purple[2]>purple[1] and green[1]>green[0]+20,(label,'authored hues not preserved',explicit)
 for group in ('baked','bakedAtlas','classic'):
  pool=[new[(group,j),'night'] for j in range(8)]
  assert len(set(pool))>=4,(label,group,'bay palette collapsed',pool)
 print(label,'distinct authored/baked/atlas/classic palettes',len(set(explicit)),len(set(new[('baked',j),'night'] for j in range(8))),len(set(new[('bakedAtlas',j),'night'] for j in range(8))),len(set(new[('classic',j),'night'] for j in range(8))),flush=True)
print('Both actual shader variants retain authored near colors and stable varied baked/classic window night palettes with exact daytime/opaque controls.')
