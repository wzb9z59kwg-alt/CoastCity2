"""Actual assembled game shader + genuine poster atlas pixel tests (Mesa GLES)."""
import ctypes as C,re,hashlib,json
from pathlib import Path
from PIL import Image
from human_v3_shader_check import E,G,V,I,P,U,S,bind,shader,server,display,config,ctx
from wc_city_posters import MANIFEST,ASSET,PATH
F=C.c_float;B=C.c_ubyte
def g(n,r,*a):return bind(G,n,r,*a)
W=128;H=128
surf=bind(E,'eglCreatePbufferSurface',V,V,V,P)(display,config,(I*5)(0x3057,W,0x3056,H,0x3038))
assert surf and bind(E,'eglMakeCurrent',I,V,V,V,V)(display,surf,surf,ctx)
im=Image.open(Path(__file__).with_name(MANIFEST['atlas'])).convert('RGBA');assert im.size==(1024,1024) and hashlib.sha256(ASSET).hexdigest()==MANIFEST['sha256'];assert len(MANIFEST['sources'])==16
tex=U();g('glGenTextures',None,I,C.POINTER(U))(1,C.byref(tex));g('glActiveTexture',None,U)(0x84C0+6);g('glBindTexture',None,U,U)(0x0DE1,tex.value)
for p,val in ((0x2801,0x2601),(0x2800,0x2601),(0x2802,0x812F),(0x2803,0x812F)):g('glTexParameteri',None,U,U,I)(0x0DE1,p,val)
raw=C.create_string_buffer(im.tobytes());g('glTexImage2D',None,U,I,I,I,I,I,U,U,V)(0x0DE1,0,0x1908,1024,1024,0,0x1908,0x1401,raw)
text=server.HTML.decode();assert PATH in text and 'wcPosterDrawTile' in text and 'wcCityPoster=M>-60.5&&M<-59.5' in text;assert 'wcPosterDrawTile' not in server.PEACEFUL_HTML.decode()
vs=re.search(r'(?:let|const) vs=`(.*?)`;',text,re.S).group(1);fs=re.search(r'(?:let|const) fs=`(.*?)`;',text,re.S).group(1)
pr=g('glCreateProgram',U)()
for kind,src in ((0x8B31,vs),(0x8B30,fs)):g('glAttachShader',None,U,U)(pr,shader(kind,src))
g('glLinkProgram',None,U)(pr);ok=I();g('glGetProgramiv',None,U,U,P)(pr,0x8B82,C.byref(ok));assert ok.value
assert g('glGetError',U)()==0
g('glUseProgram',None,U)(pr);loc=lambda n:g('glGetUniformLocation',I,U,S)(pr,n.encode())
def uni(n,*v):
 l=loc(n)
 if l>=0:g('glUniform'+str(len(v))+'f',None,I,*([F]*len(v)))(l,*v)
# Existing sampler binding, same slot as original textured cars.
for n,slot in [('wcHumanTex',6),('ivProbeMap',4),('ivMaterialA',2),('ivMaterialB',3),('shadowTex',0),('wcTreeLeafTex',7),('ccIVCoastMap',1),('wcNearShadowTex',1)]:
 l=loc(n)
 if l>=0:g('glUniform1i',None,I,I)(l,slot)
for n,v in {'pose':(0,0,0,0),'scale':(1,1,1),'sky':(.17,.22,.35),'horizon':(.17,.22,.35),'zenith':(.06,.10,.21),'tint':(1,1,1),'eye':(0,2,5),'fogFar':(180,),'shadowOn':(0,),'wcNearShadowOn':(0,),'ivMaterialsOn':(0,),'ivProbeOn':(0,),'interiorLight':(0,),'wcVehicleTint':(0,),'wet':(0,)}.items():uni(n,*v)
g('glViewport',None,I,I,I,I)(0,0,W,H);g('glClearColor',None,F,F,F,F)(.09,.07,.05,1)
buf=U();g('glGenBuffers',None,I,C.POINTER(U))(1,C.byref(buf));g('glBindBuffer',None,U,U)(0x8892,buf.value)
for n,k,off in [(b'p',3,0),(b'n',3,12),(b'c',3,24),(b'm',1,36)]:
 a=g('glGetAttribLocation',I,U,S)(pr,n);g('glEnableVertexAttribArray',None,U)(a);g('glVertexAttribPointer',None,U,I,U,B,I,V)(a,k,0x1406,0,40,V(off))
vp=(F*16)(1,0,0,0,0,1,0,0,0,0,1,0,0,-1.5,0,1);g('glUniformMatrix4fv',None,I,I,B,V)(loc('vp'),1,0,vp)
def sample(art,night):
 uni('light',.15 if night else 1);uni('wcStreetNight',1 if night else 0);uni('sunDirection',0,-.707 if night else .707,.707)
 u0,v0,u1,v1=art['uv'];data=[]
 for x,y,u,v in [(-1,-1,u0,v1),(1,-1,u1,v1),(1,1,u1,v0),(-1,-1,u0,v1),(1,1,u1,v0),(-1,1,u0,v0)]:data.extend([x,y+1.5,0,0,0,1,u,v,0,-60])
 a=(F*len(data))(*data);g('glBufferData',None,U,C.c_ssize_t,V,U)(0x8892,C.sizeof(a),a,0x88E8)
 g('glClear',None,U)(0x4000);g('glDrawArrays',None,U,I,I)(4,0,6);e=g('glGetError',U)();assert e==0,hex(e)
 px=(B*(W*H*4))();g('glReadPixels',None,I,I,I,I,U,U,V)(0,0,W,H,0x1908,0x1401,px)
 return Image.frombytes('RGBA',(W,H),bytes(px)).transpose(Image.Transpose.FLIP_TOP_BOTTOM).convert('RGB')
canvas=Image.new('RGB',(8*W,4*H));unique=set();bg=(23,18,13)
for i,r in enumerate(MANIFEST['sources']):
 d,n=sample(r,False),sample(r,True);assert d.tobytes()!=n.tobytes(),r['title'];h=hashlib.sha256(d.tobytes()).hexdigest();assert h not in unique;unique.add(h)
 count=sum(c!=bg for c in d.getdata());assert count>40,(r['title'],count)
 if r['kind']=='graffiti':assert count<W*H*.50,(r['title'],count) # transparent spray, no opaque wall-sized plate
 canvas.paste(d,((i%8)*W,(i//8)*2*H));canvas.paste(n,((i%8)*W,(i//8)*2*H+H));print(r['title'],r['kind'],count)
canvas.save('/tmp/wc_city_posters_actual_shader.png');print('PASS: actual game main GLSL, all 16 source/fictional designs distinct, alpha cutout, day/night modulation; no new texture unit; peaceful shader untouched.')
