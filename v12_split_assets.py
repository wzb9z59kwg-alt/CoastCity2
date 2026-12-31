"""Extract exact glTF dependency subsets; keep original accessor bytes and mesh primitives."""
import copy,json,struct,sys,hashlib
from pathlib import Path

def load(p):
 with open(p,'rb') as f:
  magic,ver,size=struct.unpack('<III',f.read(12));assert magic==0x46546c67 and ver==2
  n,t=struct.unpack('<II',f.read(8));assert t==0x4e4f534a;d=json.loads(f.read(n));n,t=struct.unpack('<II',f.read(8));assert t==0x004e4942;return d,f.read(n)

def extract(d,bin,roots,path):
 out={'asset':copy.deepcopy(d['asset']),'scene':0,'scenes':[{'nodes':[]}],'buffers':[{'byteLength':0}]};maps={};buf=bytearray();verified=0
 def take(kind,i):
  nonlocal verified
  mp=maps.setdefault(kind,{})
  if i in mp:return mp[i]
  arr=out.setdefault(kind,[]);j=len(arr);mp[i]=j;obj=copy.deepcopy(d[kind][i]);arr.append(obj)
  if kind=='nodes':
   assert not any(k in obj for k in ('skin','camera','extensions'))
   if 'mesh'in obj:obj['mesh']=take('meshes',obj['mesh'])
   if 'children'in obj:obj['children']=[take('nodes',x) for x in obj['children']]
  elif kind=='meshes':
   for p in obj['primitives']:
    assert 'extensions' not in p and 'targets' not in p
    p['attributes']={k:take('accessors',v) for k,v in p['attributes'].items()}
    if 'indices'in p:p['indices']=take('accessors',p['indices'])
    if 'material'in p:p['material']=take('materials',p['material'])
  elif kind=='accessors':
   assert 'sparse' not in obj;obj['bufferView']=take('bufferViews',obj['bufferView'])
  elif kind=='bufferViews':
   assert obj['buffer']==0 and 'extensions' not in obj;start=obj.get('byteOffset',0);data=bin[start:start+obj['byteLength']];assert len(data)==obj['byteLength'];buf.extend(b'\0'*(-len(buf)%4));obj['byteOffset']=len(buf);buf.extend(data);assert buf[obj['byteOffset']:obj['byteOffset']+len(data)]==data;verified+=len(data)
  elif kind=='materials':
   def tex(x):
    if isinstance(x,dict):
     for key,val in x.items():
      if key.endswith('Texture') and isinstance(val,dict) and 'index'in val:val['index']=take('textures',val['index'])
      else:tex(val)
    elif isinstance(x,list):
     for val in x:tex(val)
   tex(obj)
  elif kind=='textures':
   assert 'extensions' not in obj
   if 'source'in obj:obj['source']=take('images',obj['source'])
   if 'sampler'in obj:obj['sampler']=take('samplers',obj['sampler'])
  elif kind=='images':
   assert 'uri' not in obj;obj['bufferView']=take('bufferViews',obj['bufferView'])
  return j
 out['scenes'][0]['nodes']=[take('nodes',r) for r in roots];out['buffers'][0]['byteLength']=len(buf)
 if 'extensionsUsed'in d:out['extensionsUsed']=copy.deepcopy(d['extensionsUsed'])
 if 'extensionsRequired'in d:out['extensionsRequired']=copy.deepcopy(d['extensionsRequired'])
 js=json.dumps(out,separators=(',',':')).encode();js+=b' '*(-len(js)%4);buf.extend(b'\0'*(-len(buf)%4));path.write_bytes(struct.pack('<III',0x46546c67,2,28+len(js)+len(buf))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(buf),0x004e4942)+buf)
 # Re-open and compare each remapped byte range against its exact original bytes.
 dd,bb=load(path)
 for i,j in maps.get('bufferViews',{}).items():
  a=d['bufferViews'][i];b=dd['bufferViews'][j];s=a.get('byteOffset',0);q=b.get('byteOffset',0);assert a['byteLength']==b['byteLength'] and bin[s:s+a['byteLength']]==bb[q:q+b['byteLength']]
 return maps,verified

def main(mp,ap,catpath,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);cat=json.loads(Path(catpath).read_text());d,b=load(mp);roots=[i for i,n in enumerate(d['nodes']) if n['name'].startswith('V12_3_Gelaende_')];assert len(roots)==3;_,terrainbytes=extract(d,b,roots,out/'v12-terrain-only.glb');del d,b
 d,b=load(ap);packs=[];packed=copy.deepcopy(cat);total=0
 # Small packs by category; source node references remapped without changing geometry.
 for kind in ['house','shop','tower']:
  ids=[i for i,a in enumerate(cat) if a['kind']==kind]
  for n in range(0,len(ids),10):
   group=ids[n:n+10];name=f'v12-{kind}-{n//10+1:02d}.glb';roots=[r for i in group for r in cat[i]['sourceNodes']];maps,verified=extract(d,b,roots,out/name);total+=verified
   for i in group:packed[i]['originalSourceNodes']=packed[i]['sourceNodes'];packed[i]['sourceNodes']=[maps['nodes'][r] for r in cat[i]['sourceNodes']];packed[i]['pack']=name
   packs.append({'file':name,'assets':len(group),'bytes':(out/name).stat().st_size,'verifiedSourceBytes':verified,'sha256':hashlib.sha256((out/name).read_bytes()).hexdigest()})
 (out/'v12-packed-catalog.json').write_text(json.dumps(packed,separators=(',',':')));report={'assets':len(packed),'packs':len(packs),'terrainSourceBytesVerified':terrainbytes,'assetSourceBytesVerified':total,'totalPackBytes':sum(p['bytes'] for p in packs),'largestPackBytes':max(p['bytes'] for p in packs),'packsDetail':packs};(out/'v12-pack-report.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k!='packsDetail'})
if __name__=='__main__':main(*sys.argv[1:])
