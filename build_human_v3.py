"""Pack the supplied Milo / 102 humanoid GLBs for the native WebGL renderer."""
import argparse, gzip, hashlib, io, json, struct
from pathlib import Path
import numpy as np
from PIL import Image

def glb(path):
 with open(path,'rb') as f:
  magic,v,total=struct.unpack('<4sII',f.read(12)); n,t=struct.unpack('<I4s',f.read(8));d=json.loads(f.read(n));n,t=struct.unpack('<I4s',f.read(8));b=f.read(n)
 assert magic==b'glTF' and v==2 and total==Path(path).stat().st_size
 return d,b

def view(d,b,i):
 v=d['bufferViews'][i];o=v.get('byteOffset',0);return b[o:o+v['byteLength']]
def acc(d,b,i):
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2'}[a['componentType']]);n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
 o=v.get('byteOffset',0)+a.get('byteOffset',0)
 x=np.ndarray((a['count'],n),dtype=dt,buffer=b,offset=o,strides=(v.get('byteStride',n*dt.itemsize),dt.itemsize)).copy()
 if a.get('normalized') and dt.kind in 'iu':x=np.maximum(-1,x.astype(np.float32)/np.iinfo(dt).max)
 return x
def pack(header,buf):
 j=json.dumps(header,separators=(',',':'),ensure_ascii=False).encode()
 j+=b' '*((-len(j))%4);return struct.pack('<4sI',b'WHV3',len(j))+j+buf
def write(dst,data):
 dst.write_bytes(gzip.compress(data,compresslevel=5,mtime=0))
def sRGB(v):
 return np.where(v<=.0031308,12.92*v,1.055*np.maximum(v,0)**(1/2.4)-.055)
def mat(q,t):
 x,y,z,w=q.T
 m=np.zeros((len(q),4,4),dtype=np.float32)
 m[:,0,0]=1-2*(y*y+z*z);m[:,0,1]=2*(x*y-z*w);m[:,0,2]=2*(x*z+y*w)
 m[:,1,0]=2*(x*y+z*w);m[:,1,1]=1-2*(x*x+z*z);m[:,1,2]=2*(y*z-x*w)
 m[:,2,0]=2*(x*z-y*w);m[:,2,1]=2*(y*z+x*w);m[:,2,2]=1-2*(x*x+y*y)
 m[:,:3,3]=t;m[:,3,3]=1
 return m
def motion(d,b,out):
 s=d['skins'][0];js=s['joints'];ib=acc(d,b,s['inverseBindMatrices']).reshape(18,4,4).transpose(0,2,1);parts=[];buf=bytearray()
 # Blender exported flat absolute joints, with local transforms in the unchanged armature root frame.
 assert len(js)==18 and not any(set(d['nodes'][i].get('children',[]))&set(js) for i in js)
 for a in d['animations']:
  chans={(c['target']['node'],c['target']['path']):a['samplers'][c['sampler']] for c in a['channels']}
  duration=max(float(acc(d,b,s['input'])[-1,0]) for s in a['samplers'])
  n=max(2,int(np.ceil(duration*24))+1);times=np.linspace(0,duration,n)
  ms=[];hand=[]
  for j,i in enumerate(js):
   values={}
   for k in ('translation','rotation'):
    s=chans[i,k];ts=acc(d,b,s['input']).ravel();val=acc(d,b,s['output'])
    if k=='rotation':
     for r in range(1,len(val)):
      if np.dot(val[r-1],val[r])<0:val[r]*=-1
    v=np.stack([np.interp(times,ts,val[:,k]) for k in range(val.shape[1])],axis=1)
    if k=='rotation':v/=np.linalg.norm(v,axis=1,keepdims=True)
    values[k]=v
   trans=mat(values['rotation'],values['translation'])
   if j==14:hand=trans[:,:3,3].copy()
   ms.append((trans@ib[j]).transpose(0,2,1))
  result=np.stack(ms,axis=1).astype('<f4')
  assert np.isfinite(result).all()
  offset=len(buf);buf.extend(result.tobytes());hand_off=len(buf);buf.extend(np.asarray(hand,dtype='<f4').tobytes())
  parts.append(dict(name=a['name'],frames=n,duration=duration,offset=offset,hand=hand_off))
 write(out/'motion.whv.gz',pack(dict(version=3,clips=parts,joints=18),buf))
 return ib,parts

def actor(d,b,skin_id,out,name,tex_cache,ib):
 skin=d['skins'][skin_id];assert np.array_equal(acc(d,b,skin['inverseBindMatrices']).reshape(18,4,4).transpose(0,2,1),ib)
 root=next(x for x in d['nodes'] if set(skin['joints']).issubset(x.get('children',[])))
 scale=root.get('scale',[1,1,1])[0];assert all(abs(i-scale)<1e-5 for i in root.get('scale',[1,1,1]))
 parts=[];buf=bytearray();total=0
 dtype=np.dtype({'names':['p','n','uv','j','w'],'formats':[('<f4',3),('<i2',3),('<u2',2),('u1',4),('u1',4)],'offsets':[0,12,18,22,26],'itemsize':32})
 for node in d['nodes']:
  if node.get('skin')!=skin_id or 'mesh' not in node:continue
  for pr in d['meshes'][node['mesh']]['primitives']:
   a=pr['attributes'];p=acc(d,b,a['POSITION']);n=len(p)
   v=np.zeros(n,dtype=dtype);v['p']=p;v['n']=np.rint(np.clip(acc(d,b,a['NORMAL']),-1,1)*32767).astype('<i2')
   uv=acc(d,b,a['TEXCOORD_0']);v['uv']=np.rint(np.clip(uv,0,1)*65535).astype('<u2')
   v['j']=acc(d,b,a['JOINTS_0']);weights=acc(d,b,a['WEIGHTS_0']);assert np.max(v['j'])<18
   weights/=np.maximum(weights.sum(axis=1,keepdims=True),1e-8);v['w']=np.rint(weights*255).astype('u1')
   ix=acc(d,b,pr['indices']).ravel().astype('<u4');assert ix.max()<n and len(ix)%3==0
   material=d['materials'][pr['material']];pm=material.get('pbrMetallicRoughness',{});factor=pm.get('baseColorFactor',[1,1,1,1]);col=sRGB(np.array(factor[:3])).tolist()
   tex=None
   if 'baseColorTexture' in pm:
    idx=d['textures'][pm['baseColorTexture']['index']]['source'];raw=view(d,b,d['images'][idx]['bufferView']);key=hashlib.sha256(raw).hexdigest()[:16]
    if key not in tex_cache:
     im=Image.open(io.BytesIO(raw));im.thumbnail((1024,1024),Image.Resampling.LANCZOS)
     if 'A' in im.getbands():ext='png';im.save(out/(key+'.png'),optimize=True)
     else:ext='jpg';im.convert('RGB').save(out/(key+'.jpg'),quality=85,optimize=True)
     tex_cache[key]=key+'.'+ext
    tex=tex_cache[key]
   for chunk in np.array_split(ix.reshape(-1,3),max(1,int(np.ceil(len(ix)/60000)))) if n>=65536 else [ix.reshape(-1,3)]:
    flat=chunk.ravel()
    if n>=65536:
     ids,inverse=np.unique(flat,return_inverse=True);verts=v[ids];indices=inverse.astype('<u2')
    else:verts=v;indices=flat.astype('<u2')
    assert len(verts)<65536
    off=len(buf);buf.extend(verts.tobytes());idx_off=len(buf);buf.extend(indices.tobytes());buf.extend(b'\0'*((-len(buf))%4));total+=len(indices)//3
    parts.append(dict(vertices=len(verts),indices=len(indices),offset=off,indexOffset=idx_off,texture=tex,color=col,alpha=material.get('alphaMode','OPAQUE')!='OPAQUE'))
 assert len(parts)>=3
 write(out/(name+'.whv.gz'),pack(dict(version=3,id=name,scale=scale,parts=parts),buf))
 return dict(id=name,triangles=total,scale=scale,gender=root.get('extras',{}).get('gender','male'))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('milo');ap.add_argument('npcs');ap.add_argument('out');x=ap.parse_args();out=Path(x.out);out.mkdir(parents=True,exist_ok=True)
 d,b=glb(x.milo);ib,clips=motion(d,b,out);tex={}
 rows=[actor(d,b,0,out,'milo',tex,ib)]
 path=out/'milo.whv.gz';raw=path.read_bytes();size=(len(raw)+7)//8
 for i in range(8):path.with_name(path.name+f'.part{i:02d}').write_bytes(raw[i*size:(i+1)*size])
 path.unlink()
 d,b=glb(x.npcs)
 for i in range(len(d['skins'])):rows.append(actor(d,b,i,out,f'npc-{i:03d}',tex,ib))
 assert len(rows)==103
 (out/'manifest.json').write_text(json.dumps(dict(version=3,actors=rows,animations=[s['name'] for s in clips],textures=len(tex),source='MakeHuman CC0; human motion data from mocap.cs.cmu.edu (NSF EIA-0196217); authored game animation clips.'),indent=2))
 from build_lina import build_lina
 build_lina(out)
 from build_main_men import build_main_men
 build_main_men(out)
 print('Actors',len(rows),'clips',len(clips),'textures',len(tex),'total MiB',round(sum(p.stat().st_size for p in out.iterdir())/1048576,2))
if __name__=='__main__':main()
