"""Actual game vertex/fragment GPU probe for lamp direct light and day/off.
Uses headless GLES and the same shader, not a stand-in material. No device FPS claim."""
import ctypes as C,re
from human_v3_shader_check import E,G,V,I,P,U,S,bind,shader,server,display,config,ctx
F=C.c_float;B=C.c_ubyte
surf=bind(E,'eglCreatePbufferSurface',V,V,V,P)(display,config,(I*5)(0x3057,64,0x3056,64,0x3038))
assert surf and bind(E,'eglMakeCurrent',I,V,V,V,V)(display,surf,surf,ctx)
def g(n,r,*a):return bind(G,n,r,*a)
for label,doc in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
 text=doc.decode();vs=re.search(r'(?:let|const) vs=`(.*?)`;',text,re.S).group(1);fs=re.search(r'(?:let|const) fs=`(.*?)`;',text,re.S).group(1)
 pr=g('glCreateProgram',U)()
 for kind,src in ((0x8B31,vs),(0x8B30,fs)):g('glAttachShader',None,U,U)(pr,shader(kind,src))
 g('glLinkProgram',None,U)(pr);ok=I();g('glGetProgramiv',None,U,U,P)(pr,0x8B82,C.byref(ok));assert ok.value
 g('glUseProgram',None,U)(pr)
 loc=lambda n:g('glGetUniformLocation',I,U,S)(pr,n.encode())
 def uni(n,*v):
  l=loc(n)
  if l>=0:g('glUniform'+str(len(v))+'f',None,I,*([F]*len(v)))(l,*v)
 def vecs(n,values):
  l=loc(n);assert l>=0
  g('glUniform4fv',None,I,I,V)(l,len(values)//4,(F*len(values))(*values))
 # World horizontal x,z -> screen x,y. Normals point physically upward.
 matrix=(F*16)(1,0,0,0,0,0,1,0,0,1,0,0,0,0,0,1)
 g('glUniformMatrix4fv',None,I,I,B,V)(loc('vp'),1,0,matrix)
 for name,v in {'pose':(0,0,0,0),'scale':(1,1,1),'light':(.26,),'sky':(.17,.22,.35),'horizon':(.17,.22,.35),'zenith':(.06,.10,.21),'sunDirection':(0,-1,0),'tint':(1,1,1),'eye':(0,3,-5),'fogFar':(180,),'shadowOn':(0,),'wcNearShadowOn':(0,),'ivMaterialsOn':(0,),'interiorLight':(0,),'wcStreetNight':(1,),'wet':(0,)}.items():uni(name,*v)
 g('glUniform1i',None,I,I)(loc('ivProbeMap'),1)
 g('glViewport',None,I,I,I,I)(0,0,64,64)
 buf=U();g('glGenBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glBindBuffer',None,U,U)(0x8892,buf.value)
 for name,dim,off in [(b'p',3,0),(b'n',3,12),(b'c',3,24),(b'm',1,36)]:
  ai=g('glGetAttribLocation',I,U,S)(pr,name);assert ai>=0
  g('glEnableVertexAttribArray',None,U)(ai);g('glVertexAttribPointer',None,U,I,U,B,I,V)(ai,dim,0x1406,0,40,V(off))
 def pixel(material,light_pos,night):
  uni('wcStreetNight',night)
  vecs('wcLamp[0]',list(light_pos)+[0.]*28)
  data=[]
  for x,z in [(-1,-1),(1,-1),(1,1),(-1,-1),(1,1),(-1,1)]:data.extend([x,0,z,0,1,0,.52,.52,.52,material])
  vdata=(F*len(data))(*data);g('glBufferData',None,U,C.c_ssize_t,V,U)(0x8892,C.sizeof(vdata),vdata,0x88E8)
  g('glClearColor',None,F,F,F,F)(0,0,0,0);g('glClear',None,U)(0x4000)
  g('glDrawArrays',None,U,I,I)(4,0,6);err=g('glGetError',U)();assert err==0,hex(err);img=(B*(4*64*64))();g('glReadPixels',None,I,I,I,I,U,U,V)(0,0,64,64,0x1908,0x1401,img)
  i=(32*64+32)*4;return tuple(img[i:i+3])
 off=pixel(32,(0,4.08,0,0),1);on=pixel(32,(0,4.08,0,1),1);outside=pixel(32,(12,4.08,0,1),1)
 bulb_day=pixel(5.26,(0,4.08,0,0),0);bulb_night=pixel(5.26,(0,4.08,0,0),1)
 assert sum(on)>sum(off)+50,(label,off,on)
 assert sum(outside)<=sum(off)+9,(label,off,outside)
 assert sum(bulb_night)>sum(bulb_day)+100,(label,bulb_day,bulb_night)
 # A green human texture must stay green under a yellow lamp and night fill,
 # instead of being replaced by the white skin-mesh vertex albedo.
 tex=U();g('glGenTextures',None,I,C.POINTER(U))(1,C.byref(tex))
 g('glActiveTexture',None,U)(0x84C0+6);g('glBindTexture',None,U,U)(0x0DE1,tex)
 g('glTexParameteri',None,U,U,I)(0x0DE1,0x2801,0x2601)
 g('glTexParameteri',None,U,U,I)(0x0DE1,0x2800,0x2601)
 g('glUniform1i',None,I,I)(loc('wcHumanTex'),6)
 uni('wcHumanTexOn',1);uni('wcHumanSkin',2)
 def tex_color(rgb):
  px=(B*4)(*rgb,255)
  g('glTexImage2D',None,U,I,I,I,I,I,U,U,V)(0x0DE1,0,0x1908,1,1,0,0x1908,0x1401,px)
  return pixel(0,(0,4.08,0,1),1)
 green=tex_color((18,200,30));red=tex_color((200,18,30))
 assert green[1]>green[0]+25 and red[0]>red[1]+35,(label,green,red)
 uni('wcHumanTexOn',0);uni('wcHumanSkin',0);uni('wcVehicleTint',1)
 uni('tint',.14,.17,.22);dark_car=pixel(3,(0,4.08,0,1),1)
 uni('tint',.90,.90,.90);light_car=pixel(3,(0,4.08,0,1),1)
 assert sum(light_car)>sum(dark_car)+25,(label,dark_car,light_car)
 print(label,'actual asphalt RGB off/on/outside',off,on,outside,'lamp bulb day/night',bulb_day,bulb_night,'lit green/red source texture',green,red,'dark/light car',dark_car,light_car)
