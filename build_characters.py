import io, json, struct, os, re, urllib.request, tempfile, gzip, base64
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
# Animation-only GLB from the Coast Dance reference chat, not a character.
DANCE_SOURCE = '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'
def dance_tracks(g,idle):
 source=GLB(gzip.decompress(base64.b64decode(DANCE_SOURCE)))
 clip=source.j['animations'][0]
 sn={n.get('name'):i for i,n in enumerate(source.j['nodes'])}
 tn={n.get('name'):i for i,n in enumerate(g.j['nodes'])}
 parent={c:i for i,n in enumerate(g.j['nodes']) for c in n.get('children',[])}
 def norm(x): return x/max(np.linalg.norm(x),1e-10)
 def rotation(m): return m[:3,:3]/np.maximum(np.linalg.norm(m[:3,:3],axis=0),1e-10)
 def pose(t):
  src=sample(source,clip,t)
  sw=source.worlds(src)
  trs=[[v.copy() for v in node] for node in idle]
  def turn(i,delta):
   if i not in parent:return
   p=rotation(g.worlds(trs)[parent[i]])
   trs[i][1]=Rotation.from_matrix(p.T@delta@p@Rotation.from_quat(trs[i][1]).as_matrix()).as_quat()
  def point(a,b,d):
   i,c=tn[a],tn[b];world=g.worlds(trs)
   u=norm(world[c,:3,3]-world[i,:3,3]);v=norm(d)
   axis=np.cross(u,v);n=np.linalg.norm(axis);dot=np.clip(np.dot(u,v),-1,1)
   if n<1e-8:
    if dot>0:return
    axis=norm(np.cross(u,[1,0,0] if abs(u[0])<.9 else [0,1,0]));angle=np.pi
   else:axis=axis/n;angle=np.arctan2(n,dot)
   turn(i,Rotation.from_rotvec(axis*angle).as_matrix())
  def direction(a,b):return norm(sw[sn[b],:3,3]-sw[sn[a],:3,3])
  hips=tn['Hips'];spos=src[sn['Hips']][0]
  # Retain this character's rest proportions, add the source root sway in rig units.
  scale=float(np.mean(np.linalg.norm(g.worlds(trs)[parent[hips]][:3,:3],axis=0)))
  trs[hips][0]+=np.array([spos[0],spos[1]-.9525,spos[2]])/max(scale,1e-8)
  for a,b in [('Hips','Hips'),('Spine02','Spine'),('Spine','Chest'),('Head','Head')]:
   if a in tn and b in sn:turn(tn[a],Rotation.from_quat(src[sn[b]][1]).as_matrix())
  for side,sign in [('Left',1),('Right',-1)]:
   point(side+'UpLeg',side+'Leg',direction(side+'UpperLeg',side+'LowerLeg')+np.array([sign*.10,0,0]))
   point(side+'Leg',side+'Foot',direction(side+'LowerLeg',side+'Foot'))
   turn(tn[side+'Foot'],Rotation.from_quat(src[sn[side+'Foot']][1]).as_matrix())
   point(side+'Arm',side+'ForeArm',direction(side+'UpperArm',side+'LowerArm'))
   point(side+'ForeArm',side+'Hand',direction(side+'LowerArm',side+'Hand'))
  return trs
 return [pose(k*9.9/40) for k in range(40)]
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
  for clip,trslist,d in [('idle',[idle],1.),('walk',walktrs,dur),('run',[sample(g,run,k*duration(run)/12) for k in range(12)],duration(run)),('aim',[gesture()],1.),('recoil',[gesture(a) for a in [0,.9,1,.65,.36,.15,.04,0]],.24),('dance',dance_tracks(g,idle),9.9)]:
   poses=[]
   for trs in trslist:
    pp,nn=bake(trs);hip=(idle if clip=='dance' else trs)[ji[0]][0]*.01;pp[:,0]-=hip[0];pp[:,2]-=hip[2];poses.append((pp,nn))
   base=min(float(p[:,1].min()) for p,nm in poses);frames=[]
   for pp,nn in poses:
    pp[:,1]-=(float(pp[:,1].min()) if clip=='dance' else base);frames.append(np.column_stack([np.rint(pp*1000),np.rint(nn*32767)]).clip(-32767,32767).astype('<i2'))
   model['clips'][clip]={'offset':add(np.stack(frames)),'frames':len(frames),'duration':d}
  meta.append(model);print(key,n,len(f),flush=True)
 header=json.dumps({'version':1,'models':meta},ensure_ascii=False,separators=(',',':')).encode();out=ROOT/'characters.ccpack';tmp=out.with_suffix('.tmp')
 with tmp.open('wb') as f:f.write(b'CCCHAR1\n');f.write(struct.pack('<I',len(header)));f.write(header);f.writelines(chunks)
 if tmp.stat().st_size>18000000:raise ValueError('Pack too large')
 tmp.replace(out)
if __name__=='__main__':build()
