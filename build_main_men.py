"""Create three original male leads using the existing rig and textures.
Michael reuses the established high-detail male model. Niko and Claude have
individual original male variants and exclusive clothing palettes.
"""
from pathlib import Path
import gzip,json,struct
def build_main_men(out):
 out=Path(out)
 m=json.loads((out/'manifest.json').read_text())
 rows=[]
 for name,src,top,trousers,hair in [
   ('niko','npc-067',[.90,.92,.78],[.72,.76,.80],[.74,.64,.53]),
   ('claude','npc-082',[.68,.74,.78],[.55,.59,.65],[.63,.60,.58])]:
  data=gzip.decompress((out/(src+'.whv.gz')).read_bytes());magic,n=struct.unpack_from('<4sI',data)
  assert magic==b'WHV3';meta=json.loads(data[8:8+n]);binary=data[8+n:]
  meta['id']=name
  for i,tint in [(1,top),(2,trousers),(3,hair)]:meta['parts'][i]['color']=tint
  raw=json.dumps(meta,separators=(',',':'),ensure_ascii=False).encode();raw+=b' '*((-len(raw))%4)
  (out/(name+'.whv.gz')).write_bytes(gzip.compress(struct.pack('<4sI',b'WHV3',len(raw))+raw+binary,compresslevel=5,mtime=0))
  rows.append(dict(id=name,name=name.title(),gender='male',scale=meta['scale'],triangles=sum(p['indices']//3 for p in meta['parts']),mainCharacter=True,sourceActor=src))
 michael=dict(next(v for v in m['actors'] if v['id']=='milo'),name='Michael',mainCharacter=True)
 civilians=[v for v in m['actors'] if v['id'].startswith('npc-')]
 legacy=[dict(v,mainCharacter=False) for v in m['actors'] if v['id']=='lina']
 m['actors']=[michael]+rows+civilians+legacy
 m['mainCharacters']=[dict(id='michael',name='Michael',type='human',asset='milo',selection=3,avatar=6),dict(id='niko',name='Niko',type='human',asset='niko',selection=0,avatar=3),dict(id='claude',name='Claude',type='human',asset='claude',selection=1,avatar=4)]
 (out/'manifest.json').write_text(json.dumps(m,indent=2,ensure_ascii=False)+'\n')
 print([(a['id'],a['asset']) for a in m['mainCharacters']],len(m['actors']))
if __name__=='__main__':
 import sys
 build_main_men(sys.argv[1])
