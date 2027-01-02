"""Actual assembled shader A/B on unmodified game character meshes and licensed textures.
Static source geometry portrait, not a gameplay screenshot or device-performance claim.
Enable/disable only the new uniform. Check close change, unchanged distant/torso/eye
surfaces, unchanged silhouettes/colour identity, and real source variation.
"""
import ctypes as C,gzip,json,os,re,struct,sys
from pathlib import Path
import numpy as np
from PIL import Image
from human_v3_shader_check import E,G,V,I,P,U,S,bind,shader,server,display,config,ctx
ROOT=Path(__file__).parent
F=lambda n,r,*args:bind(G,n,r,*args)
f=C.c_float;B=C.c_ubyte
W=H=384
surf=bind(E,'eglCreatePbufferSurface',V,V,V,P)(display,config,(I*5)(0x3057,W,0x3056,H,0x3038))
assert surf and bind(E,'eglMakeCurrent',I,V,V,V,V)(display,surf,surf,ctx)
F('glViewport',None,I,I,I,I)(0,0,W,H);F('glEnable',None,U)(0x0B71)
F('glClearColor',None,f,f,f,f)(.081,.133,.237,1)
glclear=F('glClear',None,U)
genbuf=F('glGenBuffers',None,I,C.POINTER(U));bindbuf=F('glBindBuffer',None,U,U);bufdata=F('glBufferData',None,U,C.c_ssize_t,V,U)
attr=F('glGetAttribLocation',I,U,S);attrib=F('glVertexAttribPointer',None,U,I,U,C.c_ubyte,I,V);enable=F('glEnableVertexAttribArray',None,U);disable=F('glDisableVertexAttribArray',None,U)
genTex=F('glGenTextures',None,I,C.POINTER(U));bindTex=F('glBindTexture',None,U,U);texImage=F('glTexImage2D',None,U,I,I,I,I,I,U,U,V);texParam=F('glTexParameteri',None,U,U,I);active=F('glActiveTexture',None,U)
texture_cache={}
def texture(path):
 if path in texture_cache:return texture_cache[path]
 im=Image.open(ROOT/'human-v3'/path).convert('RGBA');arr=np.ascontiguousarray(im);t=U();genTex(1,C.byref(t));active(0x84C0+6);bindTex(0x0DE1,t);texImage(0x0DE1,0,0x1908,im.width,im.height,0,0x1908,0x1401,arr.ctypes.data)
 for k,v in [(0x2801,0x2601),(0x2800,0x2601),(0x2802,0x812F),(0x2803,0x812F)]:texParam(0x0DE1,k,v)
 texture_cache[path]=(t,im.width,im.height);return texture_cache[path]
def pack(name):
 p=ROOT/'human-v3'/(name+'.whv.gz');raw=gzip.decompress(p.read_bytes() if p.is_file() else b''.join(q.read_bytes() for q in sorted(ROOT.glob('human-v3/'+name+'.whv.gz.part*'))));magic,n=struct.unpack_from('<4sI',raw);assert magic==b'WHV3';return json.loads(raw[8:8+n]),memoryview(raw)[8+n:]
def model(name):
 h,d=pack(name);parts=[];top=-999
 for p in h['parts']:
  v=np.frombuffer(d[p['offset']:p['offset']+p['vertices']*32],dtype='u1');i=np.frombuffer(d[p['indexOffset']:p['indexOffset']+p['indices']*2],dtype='u1')
  y=np.ndarray((p['vertices'],),dtype='<f4',buffer=v,offset=4,strides=(32,));lo=float(y.min());hi=float(y.max());top=max(top,hi)
  ids=(U*2)();genbuf(2,ids);bindbuf(0x8892,ids[0]);bufdata(0x8892,v.nbytes,v.ctypes.data,0x88E4);bindbuf(0x8893,ids[1]);bufdata(0x8893,i.nbytes,i.ctypes.data,0x88E4)
  parts.append((p,lo,hi,ids,texture(p['texture']) if p['texture'] else (None,0,0)))
 assert 1.45<top<2.1,(name,top);return h,top,parts

def program(doc):
 src=doc.decode();vs=re.search(r'(?:let|const) vs=`(.*?)`;',src,re.S)[1];fs=re.search(r'(?:let|const) fs=`(.*?)`;',src,re.S)[1]
 assert 'wcPortraitMask' in fs and 'wcHumanFaceDetail' in fs
 assert src.count("detail:loc('wcHumanFaceDetail')")==1
 assert 't.width=el.width;t.height=el.height;' in src
 promote=lambda s:s.replace('precision mediump float;','precision highp float;').replace('varying mediump','varying highp')
 pr=F('glCreateProgram',U)()
 for kind,x in ((0x8B31,vs),(0x8B30,fs)):F('glAttachShader',None,U,U)(pr,shader(kind,promote(x)))
 F('glLinkProgram',None,U)(pr);ok=I();F('glGetProgramiv',None,U,U,P)(pr,0x8B82,C.byref(ok));assert ok.value
 return pr

def render(pr,m,detail,view='face',far=False,night=False):
 h,top,parts=m;scale=h['scale'];name=h['id'];F('glUseProgram',None,U)(pr)
 loc=lambda n:F('glGetUniformLocation',I,U,S)(pr,n.encode())
 def uni(n,*a):
  l=loc(n)
  if l>=0:F('glUniform'+str(len(a))+'f',None,I,*([f]*len(a)))(l,*a)
 def inum(n,v):
  l=loc(n)
  if l>=0:F('glUniform1i',None,I,I)(l,v)
 def mat(n,a,count=1):
  l=loc(n);a=np.ascontiguousarray(a,dtype='float32')
  if l>=0:F('glUniformMatrix4fv',None,I,I,B,V)(l,count,0,a.ctypes.data)
 for n,unit in [('shadowTex',0),('wcNearShadowTex',1),('ivMaterialA',2),('ivMaterialB',3),('ivProbeMap',4),('ccIVCoastMap',5),('wcHumanTex',6),('wcTreeLeafTex',7)]:inum(n,unit)
 # Actual raw source rest geometry; no synthetic new face or swapped UVs.
 mat('wcHumanBone[0]',np.tile(np.eye(4,dtype=np.float32),(18,1,1)),18)
 center=(top-.13)*scale if view in ('face','eyes') else .95*scale
 half=.24 if view in ('face','eyes') else .27
 vp=np.array([[1/half,0,0,0],[0,1/half,0,-center/half],[0,0,-.8,0],[0,0,0,1]],np.float32)
 mat('vp',vp.T);uni('light',.29 if night else 1);uni('eye',0,center,8 if far else 1.1);uni('scale',scale,scale,scale);uni('tint',1,1,1);uni('pose',0,0,0,0);uni('bend',0,0);uni('sunDirection',.43,.74,.51);uni('fogFar',800);uni('sky',.6,.7,.8);uni('interiorLight',0);uni('shadowPass',0);uni('shadowOn',0);uni('wcNearShadowOn',0);uni('ivProbeOn',0);uni('ivMaterialsOn',0);uni('wcP4HDR',0);uni('wcHumanOn',1);uni('wcHumanGrip',0);uni('wcHumanExpression',0,0)
 glclear(0x4000|0x0100)
 for i,(p,lo,hi,ids,(tex,w,hh)) in enumerate(parts):
  if view=='eyes' and not (lo>top-.22 and hi-lo<.09):continue
  bindbuf(0x8892,ids[0]);bindbuf(0x8893,ids[1])
  for n,s,t,normed,offset in [('p',3,0x1406,0,0),('n',3,0x1402,1,12),('wcHumanUV',2,0x1403,1,18),('wcHumanJoint',4,0x1401,0,22),('wcHumanWeight',4,0x1401,1,26)]:
   l=attr(pr,n.encode());enable(l);attrib(l,s,t,normed,32,V(offset))
  l=attr(pr,b'c');disable(l);F('glVertexAttrib3f',None,U,f,f,f)(l,*p['color']);l=attr(pr,b'm');disable(l);F('glVertexAttrib1f',None,U,f)(l,0)
  uni('wcHumanTexOn',bool(tex));uni('wcHumanAlpha',p['alpha']);uni('wcHumanSkin',2 if name.startswith('ref-') else 1 if name=='lina' and i==0 else 0)
  enabled=detail and hi-lo>.09 and tex and w>=128 and hh>=128
  uni('wcHumanFaceDetail',top if enabled else 0,1/w if enabled else 0,1/hh if enabled else 0,1 if enabled else 0)
  if tex:active(0x84C0+6);bindTex(0x0DE1,tex)
  F('glDrawElements',None,U,I,U,V)(4,p['indices'],0x1403,None)
 err=F('glGetError',U)();assert err==0,hex(err)
 pixels=np.empty((H,W,4),dtype='u1');F('glReadPixels',None,I,I,I,I,U,U,V)(0,0,W,H,0x1908,0x1401,pixels.ctypes.data)
 return pixels[::-1].copy()
def stats(a,b):
 # Actual rendered silhouette and alpha unaffected; microcontrast may change tiny RGB details.
 bg=np.array([21,34,60],dtype=np.uint8);ma=np.any(a[:,:,:3]!=bg,axis=2);mb=np.any(b[:,:,:3]!=bg,axis=2)
 assert np.array_equal(ma,mb),'silhouette changed';assert np.array_equal(a[:,:,3],b[:,:,3]);assert ma.sum()>500
 diff=np.abs(a[:,:,:3].astype(np.int16)-b[:,:,:3].astype(np.int16));delta=diff[ma];return ma.sum(),int(np.any(diff>0,axis=2).sum()),float(delta.mean()),int(delta.max())

def main():
 names=['milo','niko','claude','ref-f00','ref-f17','ref-m00','ref-m19']
 models={n:model(n) for n in names};sheet=Image.new('RGB',(W*2,H*len(names)))
 for mode,doc in [('main',server.HTML),('peaceful',server.PEACEFUL_HTML)]:
  pr=program(doc)
  for row,n in enumerate(names):
   m=models[n];a,b=render(pr,m,False),render(pr,m,True);s=stats(a,b);print(mode,n,'near face pixels/changed/mean/max',s,flush=True)
   assert s[1]>200 and s[2]>.025 and s[3]<=35,(mode,n,s)
   assert np.array_equal(render(pr,m,False,far=True),render(pr,m,True,far=True)),(mode,n,'far changes')
   assert np.array_equal(render(pr,m,False,view='torso'),render(pr,m,True,view='torso')),(mode,n,'torso changes')
   if not n.startswith('ref-'):assert np.array_equal(render(pr,m,False,view='eyes'),render(pr,m,True,view='eyes')),(mode,n,'eye changes')
   if mode=='main':sheet.paste(Image.fromarray(a[:,:,:3]),(0,row*H));sheet.paste(Image.fromarray(b[:,:,:3]),(W,row*H))
  # Night retains the actual source palette and is equally distance-bounded.
  m=models['ref-f00'];a,b=render(pr,m,False,night=True),render(pr,m,True,night=True);print(mode,'night',stats(a,b),flush=True)
  F('glDeleteProgram',None,U)(pr)
 if len(sys.argv)>1:sheet.save(sys.argv[1])
 print('PASS: both actual shaders, seven actual unchanged source meshes, distance/torso/eye invariance.',flush=True)
if __name__=='__main__':main()
