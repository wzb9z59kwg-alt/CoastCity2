import gzip,struct,json,numpy as np
from pathlib import Path
root=Path(__file__).parent/'human-v3'
def pack(name):
 raw=gzip.decompress((root/(name+'.whv.gz')).read_bytes());n=struct.unpack_from('<I',raw,4)[0];m=json.loads(raw[8:8+n]);return m,memoryview(raw)[8+n:]
def part(d,p):
 v=np.ndarray((p['vertices'],32),dtype='u1',buffer=d,offset=p['offset']);pos=v[:,:12].copy().view('<f4');uv=v[:,18:22].copy().view('<u2')/65535.
 ix=np.frombuffer(d[p['indexOffset']:p['indexOffset']+p['indices']*2],'<u2').reshape(-1,3)
 return pos,uv,ix
def rast(pos,uv,ix,lo,hi,N=72):
 xx,yy=np.meshgrid(np.linspace(lo[0],hi[0],N),np.linspace(lo[1],hi[1],N));depth=np.full((N,N),-np.inf);out=np.zeros((N,N,2))
 pts=pos[ix];mask=np.all(pts.max(axis=1)[:,:2]>=lo,axis=1)&np.all(pts.min(axis=1)[:,:2]<=hi,axis=1)
 for tri in ix[mask]:
  a,b,c=pos[tri]
  # Only sample triangles inside each eye socket in front of the sphere back.
  x0,y0=a[:2];x1,y1=b[:2];x2,y2=c[:2];den=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
  if abs(den)<1e-12:continue
  u=((y1-y2)*(xx-x2)+(x2-x1)*(yy-y2))/den;v=((y2-y0)*(xx-x2)+(x0-x2)*(yy-y2))/den;w=1-u-v
  z=a[2]*u+b[2]*v+c[2]*w;mask=(u>=0)&(v>=0)&(w>=0)&(z>depth)
  depth[mask]=z[mask];out[mask]=u[mask,None]*uv[tri[0]]+v[mask,None]*uv[tri[1]]+w[mask,None]*uv[tri[2]]
 return depth,out
ids=['lina']+[f'npc-{i:03d}' for i in range(51)]+[f'police-{i:03d}' for i in range(25)]
table={}
for name in ids:
 m,b=pack(name);body=part(b,m['parts'][0]);eye=part(b,m['parts'][-1]);pos=eye[0];r=[]
 for side in (-1,1):
  p=pos[pos[:,0]*side>0];lo=p.min(0)[:2];hi=p.max(0)[:2]
  f,_=rast(*body,lo,hi);e,uv=rast(*eye,lo,hi)
  mask=np.isfinite(e)&(e>f-.0002)
  # Use actual visible eye pixels, not the hidden pole of the sphere.
  if mask.sum()<8:print(name,'little opening',mask.sum());r.append(None);continue
  yy,xx=np.where(mask);cy,cx=np.median(yy),np.median(xx)
  w=np.exp(-((yy-cy)**2+(xx-cx)**2)/80)
  center=(uv[mask]*w[:,None]).sum(0)/w.sum()
  r.append([round(float(v),5) for v in center])
 table[name]=r
print('count',len(table),'sample',[(k,table[k]) for k in ['lina','npc-007','npc-010','npc-013','npc-039','npc-042','npc-048']])
print(json.dumps(table,separators=(',',':')))
