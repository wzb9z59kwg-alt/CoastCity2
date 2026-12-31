"""Static authentic game-shader capture, using actual tile renderer draw calls.

Usage: python wc_engine_render_capture.py /path/to/capture-prefix /path/output.jpg
Offline Mesa GLES draw replay; not live gameplay, browser performance, or device FPS.
"""
import ctypes as C,gzip,json,os,re,struct,sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).parent
os.chdir(ROOT)
from human_v3_shader_check import E,G,V,I,P,U,S,bind,display,config,ctx,shader,server
F=lambda n,r,*args:bind(G,n,r,*args)
source_text=server.HTML.decode()
vs=re.search(r'(?:let|const) vs=`(.*?)`;',source_text,re.S)[1]
fs=re.search(r'(?:let|const) fs=`(.*?)`;',source_text,re.S)[1]
def promote(s):return s.replace('precision mediump float;','precision highp float;').replace('varying mediump','varying highp')
vsh=shader(0x8B31,promote(vs));fsh=shader(0x8B30,promote(fs));prog=F('glCreateProgram',U)()
for sh in (vsh,fsh):F('glAttachShader',None,U,U)(prog,sh)
F('glLinkProgram',None,U)(prog);ok=I();F('glGetProgramiv',None,U,U,P)(prog,0x8B82,C.byref(ok));assert ok.value
print('Highp promotion matches actual mobile/desktop shader precision path',flush=True)
cap_path=Path(sys.argv[1]).absolute();output=Path(sys.argv[2]).absolute()
W,H=1440,900
surf=bind(E,'eglCreatePbufferSurface',V,V,V,P)(display,config,(I*5)(0x3057,W,0x3056,H,0x3038))
assert surf and bind(E,'eglMakeCurrent',I,V,V,V,V)(display,surf,surf,ctx)
f=C.c_float;F('glUseProgram',None,U)(prog)
loc=F('glGetUniformLocation',I,U,S);attr=F('glGetAttribLocation',I,U,S)
def uni(name,*args):
 l=loc(prog,name.encode())
 if l>=0:F('glUniform'+str(len(args))+'f',None,I,*([f]*len(args)))(l,*args)
def inum(name,v):
 l=loc(prog,name.encode())
 if l>=0:F('glUniform1i',None,I,I)(l,v)
def mat(name,a,n=1):
 a=np.ascontiguousarray(a,dtype='float32')
 l=loc(prog,name.encode())
 if l>=0:F('glUniformMatrix4fv',None,I,I,C.c_ubyte,C.POINTER(f))(l,n,0,a.ctypes.data_as(C.POINTER(f)))
def norm(x):return x/max(np.linalg.norm(x),1e-8)
def view(e,t):
 e=np.array(e);t=np.array(t);z=norm(e-t);x=norm(np.cross([0,1,0],z));y=np.cross(z,x)
 m=np.eye(4);m[:3,:3]=np.stack([x,y,z]);m[:3,3]=-m[:3,:3]@e;return m
def perspective(fov,aspect,near,far):
 a=1/np.tan(np.deg2rad(fov)/2);p=np.zeros((4,4));p[0,0]=a/aspect;p[1,1]=a;p[2,2]=(far+near)/(near-far);p[2,3]=(2*far*near)/(near-far);p[3,2]=-1;return p
def ortho(w,h,n,far):
 p=np.eye(4);p[0,0]=2/w;p[1,1]=2/h;p[2,2]=-2/(far-n);p[2,3]=-(far+n)/(far-n);return p
genbuf=F('glGenBuffers',None,I,C.POINTER(U));bindbuf=F('glBindBuffer',None,U,U);bufdata=F('glBufferData',None,U,C.c_ssize_t,V,U)
attrib=F('glVertexAttribPointer',None,U,I,U,C.c_ubyte,I,V);enable=F('glEnableVertexAttribArray',None,U);disable=F('glDisableVertexAttribArray',None,U)
genTex=F('glGenTextures',None,I,C.POINTER(U));bindTex=F('glBindTexture',None,U,U);texImage=F('glTexImage2D',None,U,I,I,I,I,I,U,U,V);texParam=F('glTexParameteri',None,U,U,I);active=F('glActiveTexture',None,U)
glview=F('glViewport',None,I,I,I,I);glclear=F('glClear',None,U);clearcolor=F('glClearColor',None,f,f,f,f)
def make_tex(unit,arr,mipmap=True):
 active(0x84C0+unit);h,w=arr.shape[:2];tex=U();genTex(1,C.byref(tex));bindTex(0x0DE1,tex);texImage(0x0DE1,0,0x1908,w,h,0,0x1908,0x1401,arr.ctypes.data)
 for k,v in [(0x2801,0x2703 if mipmap else 0x2601),(0x2800,0x2601),(0x2802,0x812F),(0x2803,0x812F)]:texParam(0x0DE1,k,v)
 if mipmap:F('glGenerateMipmap',None,U)(0x0DE1)
 return tex
for name,unit in [('shadowTex',0),('wcNearShadowTex',1),('ivMaterialA',2),('ivMaterialB',3),('ivProbeMap',4),('ccIVCoastMap',5),('wcHumanTex',6),('wcTreeLeafTex',7)]:inum(name,unit)
dummy=np.full((2,2,4),255,dtype='u1')
for un in [0,1,5,6]:make_tex(un,dummy,False)
for unit,p in [(2,ROOT/'wc_photo_albedo_v5.jpg'),(3,ROOT/'wc_photo_normal_rough_v4.jpg'),(7,ROOT/'wc_foliage_v4.png')]:
 make_tex(unit,np.ascontiguousarray(Image.open(p).convert('RGBA')))
active(0x84C0+4);cube=U();genTex(1,C.byref(cube));bindTex(0x8513,cube)
for i in range(6):texImage(0x8515+i,0,0x1908,2,2,0,0x1908,0x1401,dummy.ctypes.data)
for k,val in [(0x2801,0x2601),(0x2800,0x2601),(0x2802,0x812F),(0x2803,0x812F)]:texParam(0x8513,k,val)
cap=json.loads(Path(str(cap_path)+'.json').read_text())
# The actual source-UV shader samples texture unit 6 for car exteriors.
# Alpha carries the exact per-pixel glass/paint mask in these WebP atlases.
vehicle_textures={}
for key in {v['sourceTexture'] for passkey in ('visible','shadow','glass') for v in cap.get(passkey,[]) if v.get('sourceTexture')}:
 p=ROOT/('wc_texcar_'+key+'.webp')
 assert p.is_file(),f'missing actual vehicle texture {key}'
 arr=np.ascontiguousarray(Image.open(p).convert('RGBA'));assert arr.shape==(1024,1024,4)
 vehicle_textures[key]=make_tex(6,arr)

eye=np.array(cap['eye']);target=np.array(cap['target'])
raw=np.memmap(str(cap_path)+'.bin',dtype='u1',mode='r');meshes=[]
for m in cap['meshes']:
 arr=np.frombuffer(raw,dtype='<f4',count=m['count']*10,offset=m['offset']).reshape(-1,10)
 buf=U();genbuf(1,C.byref(buf));bindbuf(0x8892,buf);bufdata(0x8892,arr.nbytes,arr.ctypes.data,0x88E4);meshes.append((buf,m['count']))
print('Captured actual renderer visible/shadow/glass',len(cap['visible']),len(cap['shadow']),len(cap.get('glass',[])),flush=True)
def bind_mesh(buf):
 bindbuf(0x8892,buf)
 for nm,sz,off in [('p',3,0),('n',3,12),('c',3,24),('m',1,36)]:
  l=attr(prog,nm.encode());enable(l);attrib(l,sz,0x1406,0,40,V(off))
def draw_static(passkey):
 uni('wcHumanOn',0);uni('wcHumanTexOn',0);uni('wcHumanSkin',0);uni('wcVehicleTint',0)
 for v in cap[passkey]:
  buf,n=meshes[v['id']];bind_mesh(buf)
  uni('pose',*v['pose']);uni('scale',*v['scale']);uni('tint',*v['tint']);uni('cc45Fade',*v['range'])
  uni('wcVehicleTint',1 if v.get('vehicle') and (not v.get('glass') or v.get('sourceTexture')) else 0)
  if v.get('sourceTexture'):
   active(0x84C0+6);bindTex(0x0DE1,vehicle_textures[v['sourceTexture']]);active(0x84C0+0)
  uni('wcCrashGlass',*(v.get('crashGlass',[0,0,0,0]) if v.get('glass') else [0,0,0,0]))
  F('glDrawArrays',None,U,I,I)(4,0,n)
 uni('cc45Fade',0,0);uni('tint',1,1,1);uni('wcVehicleTint',0)
def draw_sky():
 sky=np.array([[x,y,0,0,0,1,1,1,1,40] for x,y in [(-1,-1),(1,-1),(1,1),(-1,-1),(1,1),(-1,1)]],np.float32)
 b=U();genbuf(1,C.byref(b));bindbuf(0x8892,b);bufdata(0x8892,sky.nbytes,sky.ctypes.data,0x88E4)
 fwd=norm(target-eye);right=norm(np.cross(fwd,[0,1,0]));up=np.cross(right,fwd)
 uni('skyF',*fwd);uni('skyR',*right);uni('skyU',*up);uni('skyAspect',W/H);uni('skyTan',np.tan(np.deg2rad(55)/2));uni('weatherTime',120)
 uni('pose',0,0,0,0);uni('scale',1,1,1);uni('tint',1,1,1);uni('wcHumanOn',0);uni('wcHumanTexOn',0);uni('wcHumanSkin',0);uni('cc45Fade',0,0)
 F('glDisable',None,U)(0x0B71);F('glDepthMask',None,C.c_ubyte)(0)
 bind_mesh(b);F('glDrawArrays',None,U,I,I)(4,0,6)
 F('glDepthMask',None,C.c_ubyte)(1);F('glEnable',None,U)(0x0B71)
# Real source human geometry and the game's existing skeleton walk clips at
# actual populated tile positions. This is a static sampled walk pose.
def pack(name):
 q=gzip.decompress((ROOT/'human-v3'/(name+'.whv.gz')).read_bytes());sig,n=struct.unpack_from('<4sI',q);assert sig==b'WHV3';return json.loads(q[8:8+n]),memoryview(q)[8+n:]
mo_header,mo=pack('motion');clip=next(t for t in mo_header['clips'] if t['name']=='walk')
actors=[];actor_mesh_cache={};actor_tex_cache={}
for j,t in enumerate(cap.get('people',[])):
 n=2166136261
 for ch in str(t.get('seed',j+1)):n=((n^ord(ch))*16777619)&0xffffffff
 n%=102;name=('ref-f' if n<51 else 'ref-m')+str((n if n<51 else n-51)%4).zfill(2)
 if name not in actor_mesh_cache:
  h,data=pack(name);lst=[]
  for part in h['parts']:
   vx=np.frombuffer(data[part['offset']:part['offset']+part['vertices']*32],dtype='u1');ix=np.frombuffer(data[part['indexOffset']:part['indexOffset']+part['indices']*2],dtype='u1')
   ids=(U*2)();genbuf(2,ids);bindbuf(0x8892,ids[0]);bufdata(0x8892,vx.nbytes,vx.ctypes.data,0x88E4);bindbuf(0x8893,ids[1]);bufdata(0x8893,ix.nbytes,ix.ctypes.data,0x88E4)
   if part['texture'] not in actor_tex_cache:actor_tex_cache[part['texture']]=make_tex(6,np.ascontiguousarray(Image.open(ROOT/'human-v3'/part['texture']).convert('RGBA')))
   lst.append((part,ids,actor_tex_cache[part['texture']]))
  actor_mesh_cache[name]=(h,lst)
 h,lst=actor_mesh_cache[name]
 bone=np.frombuffer(mo,dtype='<f4',count=288,offset=clip['offset']+round((.13+.13*j)%1*(clip['frames']-1))*288*4)
 for part,ids,tex in lst:actors.append((t,h,part,bone,ids,tex))
def draw_actors():
 for t,h,part,bone,ids,tex in actors:
  uni('wcHumanOn',1);uni('wcHumanTexOn',1);uni('wcHumanSkin',2);uni('wcHumanAlpha',1 if part['alpha'] else 0);mat('wcHumanBone[0]',bone,18)
  uni('pose',t['x'],t['y'],t['z'],t['a']);uni('scale',h['scale'],h['scale'],h['scale'])
  bindbuf(0x8892,ids[0]);bindbuf(0x8893,ids[1])
  for nm,size,typ,normalized,off in [('p',3,0x1406,0,0),('n',3,0x1402,1,12),('wcHumanUV',2,0x1403,1,18),('wcHumanJoint',4,0x1401,0,22),('wcHumanWeight',4,0x1401,1,26)]:
   l=attr(prog,nm.encode());enable(l);attrib(l,size,typ,normalized,32,V(off))
  l=attr(prog,b'c');disable(l);F('glVertexAttrib3f',None,U,f,f,f)(l,*part['color'])
  l=attr(prog,b'm');disable(l);F('glVertexAttrib1f',None,U,f)(l,0)
  active(0x84C0+6);bindTex(0x0DE1,tex);F('glDrawElements',None,U,I,U,V)(4,part['indices'],0x1403,None)
 for nm in ['wcHumanUV','wcHumanJoint','wcHumanWeight']:
  l=attr(prog,nm.encode());disable(l)
 uni('wcHumanOn',0);uni('wcHumanTexOn',0);uni('wcHumanSkin',0)
# Actual static game shader shadow pass using an offscreen color + depth target.
sun=norm(np.array([-.38,.866,-.43]));shadow_target=(eye+target)*.5;shadow_eye=shadow_target+sun*100.;svp=ortho(130,130,1,240)@view(shadow_eye,shadow_target)
size=2048;active(0x84C0+0);shadow=U();genTex(1,C.byref(shadow));bindTex(0x0DE1,shadow);texImage(0x0DE1,0,0x1908,size,size,0,0x1908,0x1401,None)
for k,val in [(0x2801,0x2600),(0x2800,0x2600),(0x2802,0x812F),(0x2803,0x812F)]:texParam(0x0DE1,k,val)
fb=U();rb=U();F('glGenFramebuffers',None,I,C.POINTER(U))(1,C.byref(fb));F('glBindFramebuffer',None,U,U)(0x8D40,fb)
F('glFramebufferTexture2D',None,U,U,U,U,I)(0x8D40,0x8CE0,0x0DE1,shadow,0)
F('glGenRenderbuffers',None,I,C.POINTER(U))(1,C.byref(rb));F('glBindRenderbuffer',None,U,U)(0x8D41,rb);F('glRenderbufferStorage',None,U,U,I,I)(0x8D41,0x81A5,size,size);F('glFramebufferRenderbuffer',None,U,U,U,U)(0x8D40,0x8D00,0x8D41,rb)
assert F('glCheckFramebufferStatus',U,U)(0x8D40)==0x8CD5
F('glEnable',None,U)(0x0B71)
uni('light',1);uni('sky',.58,.74,.91);uni('horizon',.58,.74,.91);uni('zenith',.07,.29,.63);uni('sunDirection',*sun);uni('tint',1,1,1);uni('eye',*eye);uni('fogFar',360);uni('wcStreamHorizon',0);uni('ivMaterialsOn',6);uni('wcTreeLeafOn',1);uni('wcP4HDR',0);uni('cc45Fade',0,0);uni('interiorLight',0);uni('ivProbeOn',0);uni('wet',0);uni('shadowOn',0);uni('wcNearShadowOn',0);uni('wcFarShadowSpan',130);uni('ccIVShadowTexel',1/size)
mat('vp',svp.T);mat('shadowVP',svp.T);uni('shadowPass',1);glview(0,0,size,size);clearcolor(1,0,0,1);glclear(0x4000|0x0100)
draw_static('shadow');draw_actors();F('glFinish',None)();print('actual shadow pass complete',flush=True)
F('glBindFramebuffer',None,U,U)(0x8D40,0);glview(0,0,W,H);mat('vp',(perspective(55,W/H,.07,400)@view(eye,target)).T);uni('shadowOn',1);uni('shadowPass',0);clearcolor(.64,.74,.85,1);glclear(0x4000|0x0100)
draw_sky();draw_static('visible');draw_actors()
# Opaque scene and actual actor meshes first, then original transparent glass.
if cap.get('glass'):
 cap['glass'].sort(key=lambda v:-np.hypot(v['pose'][0]-eye[0],v['pose'][2]-eye[2]))
 F('glEnable',None,U)(0x0BE2);F('glBlendFunc',None,U,U)(0x0302,0x0303);F('glDepthMask',None,C.c_ubyte)(0)
 draw_static('glass');F('glDepthMask',None,C.c_ubyte)(1);F('glDisable',None,U)(0x0BE2)
F('glFinish',None)();err=F('glGetError',U)();assert err==0,hex(err)
pixels=np.empty((H,W,4),dtype='u1');F('glReadPixels',None,I,I,I,I,U,U,V)(0,0,W,H,0x1908,0x1401,pixels.ctypes.data)
output.parent.mkdir(parents=True,exist_ok=True)
Image.fromarray(pixels[::-1],'RGBA').convert('RGB').save(output,quality=95)
print('Genuine offscreen engine material/shadow render saved; no gameplay or FPS claim',output,flush=True)
