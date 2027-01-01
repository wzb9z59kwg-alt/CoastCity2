"""Far street-light pool timing A/B through actual main/peace GLSL.
Uses the actual JavaScript hour schedule and independent ambient weather
levels; reads RGBA pixels from the unchanged radial pool shape.
"""
import ctypes as C,re,json,subprocess
from pathlib import Path
from human_v3_shader_check import E,G,V,I,P,U,S,bind,shader,server,display,config,ctx
F=C.c_float;B=C.c_ubyte
def g(n,r,*a):return bind(G,n,r,*a)
old='a*.48*(1.-smoothstep(.20,.75,light))'
new='a*.48*wcStreetNight'
# Evaluate the actual local hour function and base smoothstep implementation.
js=r"""const fs=require('fs'),vm=require('vm');
const local=fs.readFileSync('wc_local_world.js','utf8'),index=fs.readFileSync('index.html','utf8');
const night=local.match(/function wcLocalStreetNight\(day,hour\)\{[\s\S]*?\n\}/)[0];
const smooth=index.match(/function smoothstepReal\(a,b,v\)\{[^}]*\}/)[0];
const scenarios=[['day-dark-weather',.22,12],['dawn-start',.12,5.5],['dawn-half',.36,6.4],['dawn-end',.65,7.3],['dusk-start',.36,17.5],['dusk-early',.36,17.7],['dusk-half',.36,18.5],['dusk-end',.36,19.5],['night-dark',.12,2],['night-bright-ambient',.62,2]];
console.log(JSON.stringify(vm.runInNewContext('const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));'+smooth+night+';'+JSON.stringify(scenarios)+'.map(([label,day,hour])=>[label,day,hour,wcLocalStreetNight(day,hour)])')));"""
scenarios=json.loads(subprocess.check_output(['node','-e',js],cwd=Path(__file__).resolve().parent,text=True))
darkness={name:dark for name,ambient,hour,dark in scenarios}
assert darkness['day-dark-weather']==darkness['dawn-end']==darkness['dusk-start']==0
assert darkness['dawn-start']==darkness['dusk-end']==darkness['night-dark']==1
assert abs(darkness['dawn-half']-.5)<1e-6 and abs(darkness['dusk-half']-.5)<1e-6
surf=bind(E,'eglCreatePbufferSurface',V,V,V,P)(display,config,(I*5)(0x3057,16,0x3056,16,0x3038))
assert surf and bind(E,'eglMakeCurrent',I,V,V,V,V)(display,surf,surf,ctx)
# The shared pbuffer config can be RGB-only; read from an explicit RGBA
# render target so alpha is the fragment's emitted value instead of 255.
rgba_tex=U();g('glGenTextures',None,I,C.POINTER(U))(1,C.byref(rgba_tex))
g('glActiveTexture',None,U)(0x84C0+7);g('glBindTexture',None,U,U)(0x0DE1,rgba_tex.value)
g('glTexParameteri',None,U,U,I)(0x0DE1,0x2801,0x2600);g('glTexParameteri',None,U,U,I)(0x0DE1,0x2800,0x2600)
g('glTexImage2D',None,U,I,I,I,I,I,U,U,V)(0x0DE1,0,0x1908,16,16,0,0x1908,0x1401,None)
fb=U();g('glGenFramebuffers',None,I,C.POINTER(U))(1,C.byref(fb))
g('glBindFramebuffer',None,U,U)(0x8D40,fb.value)
g('glFramebufferTexture2D',None,U,U,U,U,I)(0x8D40,0x8CE0,0x0DE1,rgba_tex.value,0)
assert g('glCheckFramebufferStatus',U,U)(0x8D40)==0x8CD5
g('glBindTexture',None,U,U)(0x0DE1,0)
materials=(30.2,32.05,5.26,4.375,30.8,31.2,3.)
vertices=[(-1,-1),(1,-1),(1,1),(-1,-1),(1,1),(-1,1)]
pixel_positions=((8,8),(11,8),(14,14))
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
 for name,v in {'pose':(0,0,0,0),'scale':(1,1,1),'sky':(.17,.22,.35),'horizon':(.17,.22,.35),'zenith':(.06,.10,.21),'tint':(1,.8,.55),'eye':(0,3,-5),'fogFar':(180,),'shadowOn':(0,),'wcNearShadowOn':(0,),'ivMaterialsOn':(0,),'interiorLight':(0,),'wet':(.6,)}.items():uni(name,*v)
 g('glUniform1i',None,I,I)(loc('ivProbeMap'),1)
 g('glViewport',None,I,I,I,I)(0,0,16,16)
 buf=U();g('glGenBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glBindBuffer',None,U,U)(0x8892,buf.value)
 for name,dim,off in [(b'p',3,0),(b'n',3,12),(b'c',3,24),(b'm',1,36)]:
  ai=g('glGetAttribLocation',I,U,S)(pr,name);assert ai>=0
  g('glEnableVertexAttribArray',None,U)(ai);g('glVertexAttribPointer',None,U,I,U,B,I,V)(ai,dim,0x1406,0,40,V(off))
 results={}
 for name,ambient,hour,dark in scenarios:
  uni('light',ambient);uni('wcStreetNight',dark);uni('sunDirection',0,1 if ambient>.55 else -1,0)
  g('glUniform4fv',None,I,I,V)(loc('wcLamp[0]'),8,(F*32)(0,4.08,0,dark,*([0.]*28)))
  for material in materials:
   data=[]
   for x,z in vertices:data.extend([x,0,z,0,1,0,.52,.52,.52,material])
   vdata=(F*len(data))(*data);g('glBufferData',None,U,C.c_ssize_t,V,U)(0x8892,C.sizeof(vdata),vdata,0x88E8)
   g('glClearColor',None,F,F,F,F)(0,0,0,0);g('glClear',None,U)(0x4000);g('glDrawArrays',None,U,I,I)(4,0,6)
   err=g('glGetError',U)();assert err==0,hex(err)
   row=[]
   for px,py in pixel_positions:
    rgba=(B*4)();g('glReadPixels',None,I,I,I,I,U,U,V)(px,py,1,1,0x1908,0x1401,rgba);row.append(tuple(rgba))
   results[name,material]=row
 for n in (b'p',b'n',b'c',b'm'):
  ai=g('glGetAttribLocation',I,U,S)(pr,n);g('glDisableVertexAttribArray',None,U)(ai)
 g('glDeleteBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glDeleteProgram',None,U)(pr)
 return results
for label,doc in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
 text=doc.decode();vs=re.search(r'(?:let|const) vs=`(.*?)`;',text,re.S).group(1);fs=re.search(r'(?:let|const) fs=`(.*?)`;',text,re.S).group(1)
 assert fs.count(new)==1 and old not in fs, 'missing or duplicated far pool alpha anchor'
 before=probe(vs,fs.replace(new,old,1));after=probe(vs,fs)
 full=after['night-dark',30.2]
 assert before['night-dark',30.2]==full,('full night radial pool changed',label)
 assert full[0][3]>100 and full[1][3]<full[0][3] and full[2][3]==0,(label,full)
 for name,ambient,hour,dark in scenarios:
  a=before[name,30.2];b=after[name,30.2]
  print(label,name,'ambient',ambient,'dark',round(dark,4),'old alpha',[p[3] for p in a],'new alpha',[p[3] for p in b],flush=True)
  for pix,peak in zip(b,full):
   assert pix[:3]==peak[:3],('pool hue changed',label,name)
   assert abs(pix[3]-peak[3]*dark)<=1.1,('pool alpha diverges from bulb schedule',label,name,pix,peak,dark)
  for tag in materials[1:]:
   assert before[name,tag]==after[name,tag],('adjacent material changed',label,name,tag)
 assert before['day-dark-weather',30.2][0][3]>0 and after['day-dark-weather',30.2][0][3]==0
 assert before['dusk-early',30.2][0][3]>after['dusk-early',30.2][0][3]+50
 assert after['night-dark',30.2]==after['night-bright-ambient',30.2]
print('Both actual shader variants retain radial lamp light and synchronize all distant pool fades to the actual hour schedule.')
