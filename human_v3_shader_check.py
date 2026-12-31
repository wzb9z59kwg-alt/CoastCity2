"""Compile the actual generated game shaders with offscreen Mesa GLES2 (no browser mock)."""
import ctypes as C,os,re
os.environ['EGL_PLATFORM']='surfaceless'
os.environ['LIBGL_ALWAYS_SOFTWARE']='1'
import server
E=C.CDLL('libEGL.so.1');G=C.CDLL('libGLESv2.so.2')
def bind(L,name,restype,*argtypes):
 f=getattr(L,name);f.restype=restype;f.argtypes=list(argtypes);return f
V=C.c_void_p;I=C.c_int;P=C.POINTER(I);U=C.c_uint;S=C.c_char_p
display=bind(E,'eglGetDisplay',V,V)(None)
a,b=I(),I();assert bind(E,'eglInitialize',I,V,P,P)(display,C.byref(a),C.byref(b)), 'EGL initialize'
assert bind(E,'eglBindAPI',I,U)(0x30A0)
attrib=(I*13)(0x3033,1,0x3040,4,0x3024,8,0x3023,8,0x3022,8,0x3025,16,0x3038)
config=V();count=I();assert bind(E,'eglChooseConfig',I,V,P,C.POINTER(V),I,P)(display,attrib,C.byref(config),1,C.byref(count)) and count.value
surf=bind(E,'eglCreatePbufferSurface',V,V,V,P)(display,config,(I*5)(0x3057,8,0x3056,8,0x3038))
ctx=bind(E,'eglCreateContext',V,V,V,V,P)(display,config,None,(I*3)(0x3098,2,0x3038))
assert surf and ctx and bind(E,'eglMakeCurrent',I,V,V,V,V)(display,surf,surf,ctx)
print('GLES',bind(G,'glGetString',S,U)(0x1F02),flush=True)
cs=bind(G,'glCreateShader',U,U);source=bind(G,'glShaderSource',None,U,I,C.POINTER(S),P);compile=bind(G,'glCompileShader',None,U);iv=bind(G,'glGetShaderiv',None,U,U,P);log=bind(G,'glGetShaderInfoLog',None,U,I,P,V)
def shader(kind,s):
 sh=cs(kind);raw=s.encode();p=S(raw);n=I(len(raw));source(sh,1,C.byref(p),C.byref(n));compile(sh);ok=I();iv(sh,0x8B81,C.byref(ok))
 if not ok.value:
  length=I();iv(sh,0x8B84,C.byref(length));buf=C.create_string_buffer(max(1,length.value));log(sh,len(buf),None,buf);raise RuntimeError(buf.value.decode())
 return sh
for name,data in [('main',server.HTML),('peaceful',server.PEACEFUL_HTML)]:
 text=data.decode();vs=re.search(r'(?:let|const) vs=`(.*?)`;',text,re.S).group(1);fs=re.search(r'(?:let|const) fs=`(.*?)`;',text,re.S).group(1)
 # Original renderer promotes medium precision if available. Use actual template, not a simplified GL shader.
 v=shader(0x8B31,vs);f=shader(0x8B30,fs)
 prog=bind(G,'glCreateProgram',U)();attach=bind(G,'glAttachShader',None,U,U);attach(prog,v);attach(prog,f);bind(G,'glLinkProgram',None,U)(prog)
 ok=I();bind(G,'glGetProgramiv',None,U,U,P)(prog,0x8B82,C.byref(ok))
 if not ok.value:
  buf=C.create_string_buffer(8192);bind(G,'glGetProgramInfoLog',None,U,I,P,V)(prog,len(buf),None,buf);raise RuntimeError(buf.value.decode())
 loc=bind(G,'glGetUniformLocation',I,U,S);assert loc(prog,b'wcHumanOn')>=0 and loc(prog,b'wcHumanBone[0]')>=0 and loc(prog,b'wcHumanTex')>=0
 print(name, 'actual game shaders compile and link with V3 skinning',flush=True)
