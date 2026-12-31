"""Extract exact original street detail meshes into runtime-compatible packs."""
import argparse,json,hashlib
from pathlib import Path
from v12_split_assets import load,extract

def main(source,catalog,out):
 out.mkdir(exist_ok=True,parents=True);doc,blob=load(source);cat=json.loads(catalog.read_text())['catalog'];assert len(cat)==300;packs=[]
 for start in range(0,300,10):
  group=cat[start:start+10];roots=[a['originalSourceNode'] for a in group];name=f'v12-details-{start//10+1:02}.glb';maps,verified=extract(doc,blob,roots,out/name);packs.append(dict(file=name,bytes=(out/name).stat().st_size,verifiedSourceBytes=verified,sha256=hashlib.sha256((out/name).read_bytes()).hexdigest()))
  for a in group:a.update(pack=name,sourceNodes=[maps['nodes'][a['originalSourceNode']]],sourceUp='+Y')
 (out/'catalog.json').write_text(json.dumps(dict(details=300,packs=packs,catalog=cat),separators=(',',':')));print('Original detail packs',len(packs),'verified bytes',sum(p['verifiedSourceBytes'] for p in packs))
if __name__=='__main__':p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('catalog',type=Path);p.add_argument('out',type=Path);a=p.parse_args();main(a.source,a.catalog,a.out)
