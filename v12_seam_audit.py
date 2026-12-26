"""Compare pavement height along all shared tile edges, without assuming matching tessellation."""
import collections,json,sys
from pathlib import Path
import numpy as np
from v12_source_geometry import glb

def intervals(path,size):
 d,b=glb(path);out=collections.defaultdict(list)
 for p in d['meshes'][0]['primitives']:
  name=d['materials'][p['material']]['name']
  if name not in ('Asphalt','Gehweg'):continue
  a=d['accessors'][p['attributes']['POSITION']];v=d['bufferViews'][a['bufferView']];t=np.frombuffer(b,dtype='<f4',count=a['count']*3,offset=v.get('byteOffset',0)).reshape(-1,3,3).astype(float)
  for axis in (0,2):
   other=2-axis
   for side,bound in ((0,0.),(1,float(size))):
    for i,j in ((0,1),(1,2),(2,0)):
     q=t[:,i];r=t[:,j];k=(np.abs(q[:,axis]-bound)<1e-5)&(np.abs(r[:,axis]-bound)<1e-5)&(np.abs(q[:,other]-r[:,other])>1e-6)
     for a1,b1 in zip(q[k],r[k]):
      if a1[other]>b1[other]:a1,b1=b1,a1
      out[(axis,side,name)].append((float(a1[other]),float(b1[other]),float(a1[1]),float(b1[1])))
 return {k:sorted(set(v)) for k,v in out.items()}
def compare(a,b):
 i=j=n=0;worst=0.;bad=0.;covered=0.
 while i<len(a) and j<len(b):
  p,q=a[i],b[j];lo=max(p[0],q[0]);hi=min(p[1],q[1]);
  if hi-lo>1e-6:
   delta=max(abs(p[2]+(x-p[0])/(p[1]-p[0])*(p[3]-p[2])-q[2]-(x-q[0])/(q[1]-q[0])*(q[3]-q[2])) for x in (lo,hi));worst=max(worst,delta);n+=1;covered+=hi-lo
   if delta>.01:bad+=hi-lo
  if p[1]<=q[1]+1e-8:i+=1
  if q[1]<=p[1]+1e-8:j+=1
 return n,worst,bad,covered

def audit(root):
 m=json.loads((root/'manifest.json').read_text());size=m['tileSize'];cache={};stats=collections.defaultdict(lambda:dict(intervals=0,worstHeightMismatchM=0.,lengthOver1cmM=0.,comparedLengthM=0.,tilePairs=0));bad=[]
 for f in m['files']:
  x,_,z=f['origin'];cache[x,z]=intervals(root/f['file'],size)
 for (x,z),left in cache.items():
  for axis,neighbor in ((0,(x+size,z)),(2,(x,z+size))):
   right=cache.get(neighbor)
   if right is None:continue
   for material in ('Asphalt','Gehweg'):
    a=left.get((axis,1,material),[]);b=right.get((axis,0,material),[]);n,w,badlen,length=compare(a,b)
    if n:
     q=stats[material];q['intervals']+=n;q['worstHeightMismatchM']=max(q['worstHeightMismatchM'],w);q['lengthOver1cmM']+=badlen;q['comparedLengthM']+=length;q['tilePairs']+=1
    if badlen:bad.append(dict(tile=[x,z],neighbor=neighbor,material=material,worst=w,length=badlen))
 report=dict(tiles=len(cache),materialStats=dict(stats),badPairs=len(bad),worstPairs=sorted(bad,key=lambda x:-x['worst'])[:30],limitations='Only overlapping boundary intervals; does not validate missing coverage or vehicle dynamics.');print(json.dumps(report,indent=2));return report
if __name__=='__main__':
 p=Path(sys.argv[1]);r=audit(p);Path(sys.argv[2]).write_text(json.dumps(r,indent=2))
