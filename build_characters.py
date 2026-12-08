import io, json, struct, os, re, urllib.request, tempfile
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation
ROOT=Path(__file__).parent
class GLB:
 def __init__(self,b):
  if b[:4]!=b'glTF':raise ValueError('Not GLB')
  n,t=struct.unpack_from('<II',b,12);self.j=json.loads(b[20:20+n]);size,typ=struct.unpack_from('<II',b,20+n);self.buf=b[28+n:28+n+size]
 def acc(self,i):
  a=self.j['accessors'][i];v=self.j['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]);d={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
  return np.ndarray((a['count'],d),dtype=dt,buffer=self.buf,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',d*dt.itemsize),dt.itemsize)).copy()
 def worlds(self,trs):
  out=np.zeros((len(trs),4,4))
  def walk(i,parent):
   t,r,s=trs[i];m=np.eye(4);m[:3,:3]=Rotation.from_quat(r).as_matrix()*s;m[:3,3]=t;out[i]=parent@m
   for c in self.j['nodes'][i].get('children',[]):walk(c,out[i])
  for i in self.j['scenes'][0]['nodes']:walk(i,np.eye(4))
  return out
 def trs(self):return [[np.array(n.get('translation',[0,0,0]),float),np.array(n.get('rotation',[0,0,0,1]),float),np.array(n.get('scale',[1,1,1]),float)] for n in self.j['nodes']]
def fetch(url,cap):
 req=urllib.request.Request(url,headers={'User-Agent':'CoastCity asset builder/1.0','Referer':'https://grab3d.com/'})
 with urllib.request.urlopen(req,timeout=45) as r:
  data=r.read(cap+1)
  if len(data)>cap:raise ValueError('Asset too large')
  return data
def original(key):
 local=ROOT/(key+'-rigged.glb')
 if local.exists():return GLB(local.read_bytes())
 prefix='https://grab3d.com/dl/'+key+'/'
 urls=[prefix+key+'-rigged.glb',prefix+key+'_rigged.glb',prefix+key+'-rigged-light.glb',prefix+key+'-light-rigged.glb']
 try:
  page=fetch('https://grab3d.com/de/models/characters/'+key+'/',2000000).decode('utf8','ignore')
  for u in re.findall(r'[^"\s<>]+\.glb',page):
   if key in u and 'rigged' in u.lower():
    if u.startswith('/'):u='https://grab3d.com'+u
    if u.startswith('https://grab3d.com/') or u.startswith('https://cdn.grab3d.com/'):urls.insert(0,u)
 except Exception:pass
 for u in dict.fromkeys(urls):
  try:
   g=GLB(fetch(u,65000000))
   if not g.j.get('skins') or not g.j.get('animations'):continue
   print('Source:',u,flush=True);return g
  except Exception as e:print('Source unavailable:',u,type(e).__name__,flush=True)
 raise RuntimeError('Rigged asset unavailable: '+key)
def sample(g,a,t):
 trs=g.trs()
 for ch in a['channels']:
  s=a['samplers'][ch['sampler']];ts=g.acc(s['input']).ravel();vs=g.acc(s['output']);path=ch['target']['path'];slot={'translation':0,'rotation':1,'scale':2}.get(path)
  if slot is None:continue
  if len(ts)==1:v=vs[0]
  else:
   t0=np.clip(t,ts[0],ts[-1]);k=min(len(ts)-2,max(0,np.searchsorted(ts,t0,side='right')-1));u=(t0-ts[k])/max(1e-8,ts[k+1]-ts[k]);a0,b=vs[k],vs[k+1]
   if path=='rotation' and np.dot(a0,b)<0:b=-b
   v=a0*(1-u)+b*u
   if path=='rotation':v=v/np.linalg.norm(v)
  trs[ch['target']['node']][slot]=v.astype(float)
 return trs
def build():
 chunks=[];meta=[];offset=0
 def add(a):
  nonlocal offset
  b=a.tobytes();o=offset;chunks.append(b);offset+=len(b);return o
 for key,name in [('man-in-t-shirt','Mann im T-Shirt'),('jungle-explorer','Dschungelforscherin'),('guitarist','Gitarrist')]:
  g=original(key);j=g.j
  pr=next(p for m in j['meshes'] for p in m['primitives'] if 'JOINTS_0' in p['attributes'])
  a=pr['attributes'];p=g.acc(a['POSITION']);normals=g.acc(a['NORMAL']);uv=g.acc(a['TEXCOORD_0']);joints=g.acc(a['JOINTS_0']);weights=g.acc(a['WEIGHTS_0']);faces=g.acc(pr['indices']).reshape(-1,3)
  cell=.026
  for attempt in range(6):
   keys=np.column_stack([np.round(p/cell).astype('i4'),joints[np.arange(len(joints)),weights.argmax(1)]]);_,ix,inv=np.unique(keys,axis=0,return_index=True,return_inverse=True);n=len(ix);f=inv[faces];f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])];_,fi=np.unique(np.sort(f,axis=1),axis=0,return_index=True);f=f[np.sort(fi)]
   if n<=15000 and len(f)<=25000:break
   cell*=1.25
  if n>15000 or len(f)>25000:raise ValueError('Geometry exceeds budget')
  f=f.astype('<u2');counts=np.bincount(inv,minlength=n)[:,None]
  def avg(v):return np.stack([np.bincount(inv,weights=v[:,k],minlength=n) for k in range(v.shape[1])],1)/counts
  pos=avg(p);norm=avg(normals);norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1e-8)
  skin=j['skins'][0];ji=skin['joints'];dense=np.zeros((n,len(ji)))
  for k in range(4):np.add.at(dense,(inv,joints[:,k]),weights[:,k])
  js=np.argsort(dense,axis=1)[:,-4:];w=np.take_along_axis(dense,js,axis=1);w/=np.maximum(w.sum(1,keepdims=True),1e-8)
  tid=j['materials'][pr.get('material',0)]['pbrMetallicRoughness']['baseColorTexture']['index'];img=j['images'][j['textures'][tid]['source']];bv=j['bufferViews'][img['bufferView']];start=bv.get('byteOffset',0);im=np.asarray(Image.open(io.BytesIO(g.buf[start:start+bv['byteLength']])).convert('RGB'));h,wi=im.shape[:2];u=np.clip((uv[:,0]*wi).astype(int),0,wi-1);v=np.clip((uv[:,1]*h).astype(int),0,h-1);color=np.round(avg(im[v,u])).astype('u1')
  ib=g.acc(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1);pos4=np.column_stack([pos,np.ones(n)])
  def bake(trs):
   m=(g.worlds(trs)[ji]@ib)[js];pp=np.einsum('nkij,nj->nki',m,pos4)[:,:,:3];nn=np.einsum('nkij,nj->nki',m[:,:,:3,:3],norm);pp=(pp*w[:,:,None]).sum(1);nn=(nn*w[:,:,None]).sum(1);nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-8);return pp,nn
  clips={a['name'].lower():a for a in j['animations']};walk=next(a for k,a in clips.items() if 'walk' in k);run=next(a for k,a in clips.items() if 'run' in k)
  duration=lambda a:float(g.acc(a['samplers'][0]['input'])[-1,0])
  dur=duration(walk);walktrs=[sample(g,walk,k*dur/16) for k in range(16)]
  idle=[]
  for i in range(len(j['nodes'])):
   t=np.mean([v[i][0] for v in walktrs],axis=0);qs=np.array([v[i][1] for v in walktrs]);qs[qs@qs[0]<0]*=-1;q=qs.mean(0);q/=np.linalg.norm(q);sc=np.mean([v[i][2] for v in walktrs],axis=0);idle.append([t,q,sc])
  def gesture(amount=0.):
   trs=[[v.copy() for v in node] for node in idle];parent={c:i for i,node in enumerate(j['nodes']) for c in node.get('children',[])}
   def point(i,child,direction):
    if i not in parent or parent.get(child)!=i:return
    world=g.worlds(trs);cur=world[child,:3,3]-world[i,:3,3];cur/=max(np.linalg.norm(cur),1e-8);dr=np.asarray(direction,float);dr/=np.linalg.norm(dr);axis=np.cross(cur,dr);na=np.linalg.norm(axis);angle=np.arctan2(na,np.dot(cur,dr))
    if na<1e-8:return
    delta=Rotation.from_rotvec(axis/na*angle).as_matrix();pr=world[parent[i],:3,:3];pr=pr/np.linalg.norm(pr,axis=0);trs[i][1]=Rotation.from_matrix(pr.T@delta@pr@Rotation.from_quat(trs[i][1]).as_matrix()).as_quat()
   for arm,fore,hand,side in [(10,9,8,1),(18,17,16,-1)]:
    point(arm,fore,[-side*.32,-.28+amount*.24,.80]);point(fore,hand,[-side*.16,.18+amount*.25,.85])
   return trs
  model={'id':key,'name':name,'vertices':n,'triangles':len(f),'indices':add(f),'colors':add(color),'clips':{}}
  for clip,trslist,d in [('idle',[idle],1.),('walk',walktrs,dur),('run',[sample(g,run,k*duration(run)/12) for k in range(12)],duration(run)),('aim',[gesture()],1.),('recoil',[gesture(a) for a in [0,.9,1,.65,.36,.15,.04,0]],.24)]:
   poses=[]
   for trs in trslist:
    pp,nn=bake(trs);hip=trs[ji[0]][0]*.01;pp[:,0]-=hip[0];pp[:,2]-=hip[2];poses.append((pp,nn))
   base=min(float(p[:,1].min()) for p,nm in poses);frames=[]
   for pp,nn in poses:
    pp[:,1]-=base;frames.append(np.column_stack([np.rint(pp*1000),np.rint(nn*32767)]).clip(-32767,32767).astype('<i2'))
   model['clips'][clip]={'offset':add(np.stack(frames)),'frames':len(frames),'duration':d}
  meta.append(model);print(key,n,len(f),flush=True)
 header=json.dumps({'version':1,'models':meta},ensure_ascii=False,separators=(',',':')).encode();out=ROOT/'characters.ccpack';tmp=out.with_suffix('.tmp')
 with tmp.open('wb') as f:f.write(b'CCCHAR1\n');f.write(struct.pack('<I',len(header)));f.write(header);f.writelines(chunks)
 if tmp.stat().st_size>18000000:raise ValueError('Pack too large')
 tmp.replace(out)
if __name__=='__main__':build()
