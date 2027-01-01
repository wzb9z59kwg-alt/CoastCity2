"""Original source exact glazing tag: binary16 A/B through actual game GLSL.
This samples the unchanged production shaders, swapping only the material
attribute emitted by original-source glazing geometry. No gameplay/FPS claim.
"""
import ctypes as C,re,struct
from pathlib import Path
from human_v3_shader_check import E,G,V,I,P,U,S,bind,shader,server,display,config,ctx
F=C.c_float;B=C.c_ubyte
def g(n,r,*a):return bind(G,n,r,*a)
runtime=Path(__file__).with_name('wc_facade_runtime.js').read_text()
assert runtime.count('sourceExact&&type===5?4.375:wcFacadeMaterial(type)')==1
assert 'sourceExact&&type===5?4.397' not in runtime
half=lambda v:struct.unpack('e',struct.pack('e',v))[0]
assert half(4.397)==half(4.4) and half(4.375)==4.375<half(4.4)
surf=bind(E,'eglCreatePbufferSurface',V,V,V,P)(display,config,(I*5)(0x3057,16,0x3056,16,0x3038))
assert surf and bind(E,'eglMakeCurrent',I,V,V,V,V)(display,surf,surf,ctx)
colors=((1,.48,.12),(.42,.70,1),(1,.85,.53),(.76,.49,1),(.55,1,.75),(.12,.16,.19))
vertices=[(-1,-1),(1,-1),(1,1),(-1,-1),(1,1),(-1,1)]
for label,doc in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
 text=doc.decode();vs=re.search(r'(?:let|const) vs=`(.*?)`;',text,re.S).group(1);fs=re.search(r'(?:let|const) fs=`(.*?)`;',text,re.S).group(1)
 assert 'wcFacGlass=M>4.1&&M<4.4&&wcVehicleTint<.5&&interiorLight<.5' in fs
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
 g('glViewport',None,I,I,I,I)(0,0,16,16)
 buf=U();g('glGenBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glBindBuffer',None,U,U)(0x8892,buf.value)
 for name,dim,off in [(b'p',3,0),(b'n',3,12),(b'c',3,24),(b'm',1,36)]:
  ai=g('glGetAttribLocation',I,U,S)(pr,name);assert ai>=0
  g('glEnableVertexAttribArray',None,U)(ai);g('glVertexAttribPointer',None,U,I,U,B,I,V)(ai,dim,0x1406,0,40,V(off))
 def sample(tag,rgb,time,vehicle=0,interior=0):
  day={'day':1.,'dusk':.36,'night':.10}[time];night={'day':0.,'dusk':.5,'night':1.}[time]
  uni('light',day);uni('wcStreetNight',night);uni('sunDirection',0,.707 if time=='day' else -.707,.707)
  uni('wcVehicleTint',vehicle);uni('interiorLight',interior)
  data=[]
  for x,y in vertices:data.extend([x,y,0,0,0,1,*rgb,tag])
  vdata=(F*len(data))(*data);g('glBufferData',None,U,C.c_ssize_t,V,U)(0x8892,C.sizeof(vdata),vdata,0x88E8)
  g('glClearColor',None,F,F,F,F)(0,0,0,0);g('glClear',None,U)(0x4000);g('glDrawArrays',None,U,I,I)(4,0,6)
  err=g('glGetError',U)();assert err==0,hex(err)
  px=(B*4)();g('glReadPixels',None,I,I,I,I,U,U,V)(8,8,1,1,0x1908,0x1401,px)
  return tuple(px[:3])
 found_old_failure=False
 for rgb in colors:
  old={time:sample(4.397,rgb,time) for time in ('day','dusk','night')}
  new={time:sample(4.375,rgb,time) for time in ('day','dusk','night')}
  control={time:sample(4.35,rgb,time) for time in ('day','dusk','night')}
  print(label,rgb,'old',old,'new',new,'ordinary',control,flush=True)
  found_old_failure |= old!=control
  assert new==control,('source pane differs from recognized architectural pane',label,rgb,new,control)
  assert max(new['day'])<40 and sum(new['night'])>sum(new['day'])+110,(label,rgb,new)
  assert sum(new['day'])<sum(new['dusk'])<sum(new['night']),(label,rgb,new)
  for time in ('day','night'):
   # Retag only the exterior mesh. Vehicle-tinted geometry does not become an
   # architectural night emitter. Indoor source behavior matches normal glass.
   car_old=sample(4.397,rgb,time,vehicle=1);car_new=sample(4.375,rgb,time,vehicle=1)
   assert car_new==car_old,(label,'vehicle tint guard',rgb,time,car_old,car_new)
   assert sample(4.375,rgb,time,interior=1)==sample(4.35,rgb,time,interior=1),(label,'interior guard',rgb,time)
 # Existing source-baked panel fallback still uses real glaze mask and glows.
 baked_day,baked_night=(sample(-48,(.34375,.34375,.5),time) for time in ('day','night'))
 assert sum(baked_night)>sum(baked_day)+100,(label,'baked pane fallback',baked_day,baked_night)
 precision=I();ranges=(I*2)();g('glGetShaderPrecisionFormat',None,U,U,P,P)(0x8B30,0x8DF1,ranges,C.byref(precision))
 if precision.value<=10:assert found_old_failure,(label,'binary16 old tag collision was not reproduced')
 print(label,'old tag bypass reproduced' if found_old_failure else 'full precision old tag already recognized','new source day/dusk/night matches ordinary; baked fallback',baked_day,baked_night,flush=True)
print('Both actual shader variants retain exact source glazing through mediump quantization.')
