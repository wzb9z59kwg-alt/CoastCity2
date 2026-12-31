"""Extract 200 original tree variants plus the individual-leaf specimen, without decimation."""
import argparse,hashlib,json,math
from pathlib import Path
import numpy as np
from v12_split_assets import load,extract
from v12_source_geometry import mat,tr

def bounds(doc,root):
 boxes=[];nodes=doc['nodes']
 def walk(i,parent):
  n=nodes[i];m=parent@mat(n)
  if 'mesh' in n:
   for p in doc['meshes'][n['mesh']]['primitives']:
    a=doc['accessors'][p['attributes']['POSITION']];lo=a['min'];hi=a['max'];boxes.append(tr(np.array([[x,y,z] for x in [lo[0],hi[0]] for y in [lo[1],hi[1]] for z in [lo[2],hi[2]]]),m))
  for c in n.get('children',[]):walk(c,m)
 walk(root,np.eye(4));a=np.concatenate(boxes);return a.min(0),a.max(0)

def main(source,out):
 out.mkdir(exist_ok=True,parents=True);doc,bin=load(source);nodes=doc['nodes'];scene=doc['scenes'][0]['nodes'];group=next(i for i in scene if nodes[i]['name']=='Wurst_City_200_Baeume');roots=nodes[nodes[group]['children'][0]]['children'];assert len(roots)==200;roots=roots+[next(i for i in scene if nodes[i]['name']=='Wurst_City_Laubbaum')];catalog=[];packs=[]
 for start in range(0,len(roots),10):
  ids=roots[start:start+10];name=f'v12-trees-{start//10+1:02}.glb';maps,verified=extract(doc,bin,ids,out/name);packs.append(dict(file=name,bytes=(out/name).stat().st_size,verifiedSourceBytes=verified,sha256=hashlib.sha256((out/name).read_bytes()).hexdigest()))
  for i,root in enumerate(ids,start):
   n=nodes[root];assert n['name']==(f'Tree_{i+1:03}' if i<200 else 'Wurst_City_Laubbaum');lo,hi=bounds(doc,root);m=mat(n);anchor=[float(m[0,3]),float(lo[1]),float(m[2,3])];height=float(hi[1]-lo[1]);radius=math.hypot(max(abs(lo[0]-anchor[0]),abs(hi[0]-anchor[0])),max(abs(lo[2]-anchor[2]),abs(hi[2]-anchor[2])));assert 1<height<30 and radius<20
   catalog.append(dict(id=i,name=n['name'],pack=name,sourceNodes=[maps['nodes'][root]],originalSourceNode=root,anchor=anchor,height=height,radius=radius,sourceUp='+Y'))
 assert len(catalog)==201;report=dict(trees=len(catalog),packs=packs,catalog=catalog);(out/'catalog.json').write_text(json.dumps(report,separators=(',',':')));print(dict(trees=len(catalog),packs=len(packs),verifiedSourceBytes=sum(p['verifiedSourceBytes'] for p in packs),totalPackBytes=sum(p['bytes'] for p in packs),radiusMin=min(a['radius'] for a in catalog),radiusMax=max(a['radius'] for a in catalog),heightMin=min(a['height'] for a in catalog),heightMax=max(a['height'] for a in catalog)),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path);a=p.parse_args();main(a.source,a.out)
