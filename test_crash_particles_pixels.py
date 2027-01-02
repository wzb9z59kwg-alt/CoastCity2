"""Compile the actual generated game shaders with offscreen Mesa GLES2 (no browser mock)."""
import ctypes as C,os,re
os.environ['EGL_PLATFORM']='surfaceless'
os.environ['LIBGL_ALWAYS_SOFTWARE']='1'
from pathlib import Path
E=C.CDLL('libEGL.so.1');G=C.CDLL('libGLESv2.so.2')
def bind(L,name,restype,*argtypes):
 f=getattr(L,name);f.restype=restype;f.argtypes=list(argtypes);return f
V=C.c_void_p;I=C.c_int;P=C.POINTER(I);U=C.c_uint;S=C.c_char_p
display=bind(E,'eglGetDisplay',V,V)(None)
a,b=I(),I();assert bind(E,'eglInitialize',I,V,P,P)(display,C.byref(a),C.byref(b)), 'EGL initialize'
assert bind(E,'eglBindAPI',I,U)(0x30A0)
attrib=(I*15)(0x3033,1,0x3040,4,0x3024,8,0x3023,8,0x3022,8,0x3021,8,0x3025,16,0x3038)
config=V();count=I();assert bind(E,'eglChooseConfig',I,V,P,C.POINTER(V),I,P)(display,attrib,C.byref(config),1,C.byref(count)) and count.value
surf=bind(E,'eglCreatePbufferSurface',V,V,V,P)(display,config,(I*5)(0x3057,64,0x3056,64,0x3038))
ctx=bind(E,'eglCreateContext',V,V,V,V,P)(display,config,None,(I*3)(0x3098,2,0x3038))
assert surf and ctx and bind(E,'eglMakeCurrent',I,V,V,V,V)(display,surf,surf,ctx)
print('GLES',bind(G,'glGetString',S,U)(0x1F02),flush=True)
cs=bind(G,'glCreateShader',U,U);source=bind(G,'glShaderSource',None,U,I,C.POINTER(S),P);compile=bind(G,'glCompileShader',None,U);iv=bind(G,'glGetShaderiv',None,U,U,P);log=bind(G,'glGetShaderInfoLog',None,U,I,P,V)
def shader(kind,s):
 sh=cs(kind);raw=s.encode();p=S(raw);n=I(len(raw));source(sh,1,C.byref(p),C.byref(n));compile(sh);ok=I();iv(sh,0x8B81,C.byref(ok))
 if not ok.value:
  length=I();iv(sh,0x8B84,C.byref(length));buf=C.create_string_buffer(max(1,length.value));log(sh,len(buf),None,buf);raise RuntimeError(buf.value.decode())
 return sh
import server
for name,html in [('main',server.HTML),('peaceful',server.PEACEFUL_HTML)]:
 data=b'\n'.join(re.findall(rb'<script[^>]*>(.*?)</script>',html,re.S))
 text=data.decode();vs=re.search(r'(?:let|const) vs=`(.*?)`;',text,re.S).group(1);fs=re.search(r'(?:let|const) fs=`(.*?)`;',text,re.S).group(1)
 # Original renderer promotes medium precision if available. Use actual template, not a simplified GL shader.
 v=shader(0x8B31,vs);f=shader(0x8B30,fs)
 prog=bind(G,'glCreateProgram',U)();attach=bind(G,'glAttachShader',None,U,U);attach(prog,v);attach(prog,f);bind(G,'glLinkProgram',None,U)(prog)
 ok=I();bind(G,'glGetProgramiv',None,U,U,P)(prog,0x8B82,C.byref(ok))
 if not ok.value:
  buf=C.create_string_buffer(8192);bind(G,'glGetProgramInfoLog',None,U,I,P,V)(prog,len(buf),None,buf);raise RuntimeError(buf.value.decode())
 loc=bind(G,'glGetUniformLocation',I,U,S);assert loc(prog,b'wcHumanOn')>=0 and loc(prog,b'wcHumanBone[0]')>=0 and loc(prog,b'wcHumanTex')>=0
 print(name, 'actual game shaders compile and link with pooled crash VFX',flush=True)

 # Exercise the actual program, not a stand-in fragment shader. Each particle
 # tag must render center alpha and discard all square-corner fragments.
 F=C.c_float;B=C.c_ubyte
 bind(G,'glUseProgram',None,U)(prog)
 loc=bind(G,'glGetUniformLocation',I,U,S);at=bind(G,'glGetAttribLocation',I,U,S)
 identity=(F*16)(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1)
 bind(G,'glUniformMatrix4fv',None,I,I,B,V)(loc(prog,b'vp'),1,0,identity)
 bind(G,'glUniform1f',None,I,F)(loc(prog,b'light'),1)
 bind(G,'glUniform1i',None,I,I)(loc(prog,b'ivProbeMap'),1)
 bind(G,'glViewport',None,I,I,I,I)(0,0,64,64)
 buf=U();bind(G,'glGenBuffers',None,I,C.POINTER(U))(1,C.byref(buf))
 bind(G,'glBindBuffer',None,U,U)(0x8892,buf.value)
 for nm,dim,offset in [(b'p',3,0),(b'n',3,12),(b'c',3,24),(b'm',1,36)]:
  ai=at(prog,nm);assert ai>=0
  bind(G,'glEnableVertexAttribArray',None,U)(ai)
  bind(G,'glVertexAttribPointer',None,U,I,U,B,I,V)(ai,dim,0x1406,0,40,V(offset))
 for material in [39.05,39.15,39.25,39.35,39.45]:
  data=[]
  for x,y in [(-1,-1),(1,-1),(1,1),(-1,-1),(1,1),(-1,1)]:data.extend([x,y,0,x,y,.75,1,.65,.3,material])
  vdata=(F*len(data))(*data);bind(G,'glBufferData',None,U,C.c_ssize_t,V,U)(0x8892,C.sizeof(vdata),vdata,0x88E8)
  bind(G,'glClearColor',None,F,F,F,F)(0,0,0,0);bind(G,'glClear',None,U)(0x4000)
  bind(G,'glDrawArrays',None,U,I,I)(4,0,6)
  img=(B*(64*64*4))();bind(G,'glReadPixels',None,I,I,I,I,U,U,V)(0,0,64,64,0x1908,0x1401,img)
  px=lambda x,y:img[(y*64+x)*4+3]
  center,edge,corner=px(32,32),px(55,32),px(3,3)
  assert center>65 and 0<=edge<center and corner==0,(name,material,center,edge,corner)
  print(name,material,'center/edge/corner alpha',center,edge,corner)
