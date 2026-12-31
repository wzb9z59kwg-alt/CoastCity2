"""Extract both original street-detail libraries at their original scale."""
import argparse,hashlib,json,math
from pathlib import Path
from v12_split_assets import load,extract
from v12_tree_packs import bounds

def main(source,out):
 out.mkdir(exist_ok=True,parents=True);doc,bin=load(source);nodes=doc['nodes'];scene=doc['scenes'][0]['nodes'];roots=[]
 for name,count in [('Wurst_City_200_Strassenobjekte',200),('Wurst_City_Strassendetails_V2',100)]:
  g=next(i for i in scene if nodes[i]['name']==name);r=nodes[nodes[g]['children'][0]]['children'];assert len(r)==count;roots.extend(r)
 catalog=[];packs=[]
 for start in range(0,len(roots),10):
  ids=roots[start:start+10];name=f'v12-details-{start//10+1:02}.glb';maps,verified=extract(doc,bin,ids,out/name);packs.append(dict(file=name,bytes=(out/name).stat().st_size,verifiedSourceBytes=verified,sha256=hashlib.sha256((out/name).read_bytes()).hexdigest()))
  for i,root in enumerate(ids,start):
   n=nodes[root];lo,hi=bounds(doc,root);width,height,depth=hi-lo;assert min(width,height,depth)>0 and max(width,height,depth)<.5;anchor=[float((lo[0]+hi[0])/2),float(lo[1]),float((lo[2]+hi[2])/2)];kind=n['name'].split('_',1)[1];surface='asphalt' if kind in ('drain_grate','oil_stain') else 'sidewalk';catalog.append(dict(id=i,name=n['name'],kind=kind,pack=name,sourceNodes=[maps['nodes'][root]],originalSourceNode=root,anchor=anchor,width=float(width),height=float(height),depth=float(depth),radius=float(math.hypot(width,depth)/2),sourceUp='+Y',surface=surface))
 assert len(catalog)==300;report=dict(details=300,packs=packs,catalog=catalog);(out/'catalog.json').write_text(json.dumps(report,separators=(',',':')));print(dict(details=len(catalog),packs=len(packs),verifiedSourceBytes=sum(p['verifiedSourceBytes'] for p in packs),totalPackBytes=sum(p['bytes'] for p in packs),maxRadius=max(a['radius'] for a in catalog)),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path);a=p.parse_args();main(a.source,a.out)
