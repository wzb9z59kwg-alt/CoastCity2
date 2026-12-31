"""Offscreen actual game shader render of V3 assets, no browser or game simulation."""
import ctypes as C, gzip, json, struct, os
import numpy as np
from PIL import Image
from pathlib import Path
# Reuse actual game shader compiler and EGL context setup.
from human_v3_shader_check import *
ROOT=Path(__file__).parent
# Replace tiny compile surface with 512×512 PBuffer.
surf=bind(E,'eglCreatePbufferSurface',V,V,V,P)(display,config,(I*5)(0x3057,512,0x3056,512,0x3038))
assert surf and bind(E,'eglMakeCurrent',I,V,V,V,V)(display,surf,surf,ctx)
def F(n,r,*args):return bind(G,n,r,*args)
def pack(name):
 path=ROOT/'human-v3'/(name+'.whv.gz');raw=path.read_bytes() if path.is_file() else b''.join(path.with_name(path.name+f'.part{i:02d}').read_bytes() for i in range(8));q=gzip.decompress(raw);_,n=struct.unpack_from('<4sI',q);return json.loads(q[8:8+n]),memoryview(q)[8+n:]
meta,mo=pack('motion')
clips={x['name']:x for x in meta['clips']}
f=C.c_float;gluse=F('glUseProgram',None,U);gluse(prog)
loc=F('glGetUniformLocation',I,U,S);attr=F('glGetAttribLocation',I,U,S)
def uni(name,*args):
 l=loc(prog,name.encode())
 if l<0:return
 F('glUniform'+str(len(args))+'f',None,I,*([f]*len(args)))(l,*args)
def inum(name,v):
 l=loc(prog,name.encode());F('glUniform1i',None,I,I)(l,v)
def mat(name,a,n=1):
 matrix=np.ascontiguousarray(a,dtype='float32');ptr=matrix.ctypes.data_as(C.POINTER(f));F('glUniformMatrix4fv',None,I,I,C.c_ubyte,C.POINTER(f))(loc(prog,name.encode()),n,0,ptr)
def norm(x):return x/np.linalg.norm(x)
def vp(eye,target):
 e=np.array(eye);t=np.array(target);z=norm(e-t);x=norm(np.cross([0,1,0],z));y=np.cross(z,x)
 view=np.eye(4);view[:3,:3]=np.stack([x,y,z]);view[:3,3]=-view[:3,:3]@e
 proj=np.diag([1/1.1,1/1.1,-.04,1]);return (proj@view).T
F('glViewport',None,I,I,I,I)(0,0,512,512);F('glEnable',None,U)(0x0B71)
glclear=F('glClear',None,U);F('glClearColor',None,f,f,f,f)(.11,.15,.21,1)
genbuf=F('glGenBuffers',None,I,C.POINTER(U));bindbuf=F('glBindBuffer',None,U,U);bufdata=F('glBufferData',None,U,C.c_ssize_t,V,U)
attrib=F('glVertexAttribPointer',None,U,I,U,C.c_ubyte,I,V);enable=F('glEnableVertexAttribArray',None,U);disable=F('glDisableVertexAttribArray',None,U)
genTex=F('glGenTextures',None,I,C.POINTER(U));bindTex=F('glBindTexture',None,U,U);texImage=F('glTexImage2D',None,U,I,I,I,I,I,U,U,V);texParam=F('glTexParameteri',None,U,U,I)
texCache={}
def texture(path):
 if path in texCache:return texCache[path]
 im=Image.open(ROOT/'human-v3'/path).convert('RGBA');arr=np.array(im);t=U();genTex(1,C.byref(t));bindTex(0x0DE1,t);texImage(0x0DE1,0,0x1908,im.width,im.height,0,0x1908,0x1401,arr.ctypes.data)
 for k,v in [(0x2801,0x2601),(0x2800,0x2601),(0x2802,0x812F),(0x2803,0x812F)]:texParam(0x0DE1,k,v)
 texCache[path]=t;return t
def render(name,clip,phase,output):
 header,data=pack(name);c=clips[clip];i=round(phase*(c['frames']-1));bones=np.frombuffer(mo,dtype='<f4',count=288,offset=c['offset']+i*288*4)
 mat('wcHumanBone[0]',bones,18);mat('vp',vp([2.6,1.65,4.0],[0,.90,0]))
 uni('wcHumanOn',1);uni('light',1);uni('eye',2.6,1.65,4);uni('scale',header['scale'],header['scale'],header['scale']);uni('tint',1,1,1);uni('pose',0,0,0,0);uni('bend',0,0);uni('sunDirection',.4,.8,.4);uni('fogFar',800);uni('sky',.6,.7,.8);uni('interiorLight',1);uni('shadowPass',0);uni('shadowOn',0);uni('wcHumanTexOn',0);inum('wcHumanTex',6);inum('ivProbeMap',4);F('glActiveTexture',None,U)(0x84C0+6)
 glclear(0x4000|0x0100)
 for part in header['parts']:
  vertices=np.frombuffer(data[part['offset']:part['offset']+part['vertices']*32],dtype='u1');indices=np.frombuffer(data[part['indexOffset']:part['indexOffset']+part['indices']*2],dtype='u1')
  ids=(U*2)();genbuf(2,ids);bindbuf(0x8892,ids[0]);bufdata(0x8892,vertices.nbytes,vertices.ctypes.data,0x88E4);bindbuf(0x8893,ids[1]);bufdata(0x8893,indices.nbytes,indices.ctypes.data,0x88E4)
  for n,s,t,normed,offset in [('p',3,0x1406,0,0),('n',3,0x1402,1,12),('wcHumanUV',2,0x1403,1,18),('wcHumanJoint',4,0x1401,0,22),('wcHumanWeight',4,0x1401,1,26)]:
   l=attr(prog,n.encode());enable(l);attrib(l,s,t,normed,32,V(offset))
  l=attr(prog,b'c');disable(l);F('glVertexAttrib3f',None,U,f,f,f)(l,*part['color'])
  l=attr(prog,b'm');disable(l);F('glVertexAttrib1f',None,U,f)(l,0)
  uni('wcHumanTexOn',1 if part['texture'] else 0);uni('wcHumanAlpha',1 if part['alpha'] else 0)
  if part['texture']:bindTex(0x0DE1,texture(part['texture']))
  F('glDrawElements',None,U,I,U,V)(4,part['indices'],0x1403,None)
  F('glDeleteBuffers',None,I,C.POINTER(U))(2,ids)
 err=F('glGetError',U)();assert err==0,hex(err)
 pixels=np.empty((512,512,4),dtype='u1');F('glReadPixels',None,I,I,I,I,U,U,V)(0,0,512,512,0x1908,0x1401,pixels.ctypes.data)
 im=Image.fromarray(pixels[::-1],'RGBA');im.save(ROOT/output)
 assert np.count_nonzero(np.any(pixels[:,:,:3]!=pixels[0,0,:3],axis=2))>1000
 print('GPU rendered',name,clip,output,flush=True)
render('police-000','idle',.3,'police_female_shader.png')
render('police-025','walk',.50,'police_male_shader.png')
