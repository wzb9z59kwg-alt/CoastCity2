"""Generate compact skinned LODs from the actual installed Human V3 assets.
Usage: python build_wc_npc_lod.py PATH_TO_GAME/human-v3 OUTPUT_DIR
No third-party geometry; same model id, material atlas and original skin weights.
"""
import gzip, json, struct, sys
from pathlib import Path
import numpy as np
from PIL import Image

src, dest=Path(sys.argv[1]),Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
paths=sorted(src.glob('npc-*.whv.gz'))+sorted(src.glob('police-*.whv.gz'))
def load(path):
 d=gzip.decompress(path.read_bytes());n=struct.unpack_from('<I',d,4)[0]
 return json.loads(d[8:8+n]),memoryview(d)[8+n:]
rows=[load(p) for p in paths if not p.name.startswith("npc-lod")]
texnames=sorted({p['texture'] for m,_ in rows for p in m['parts'] if p['texture']})
# 128x128 cells, with 4px clamped border; same texture UV orientation as original.
cell=128; side=2048; columns=side//cell; atlas=Image.new('RGBA',(side,side),(255,255,255,255))
tile={}
for i,name in enumerate(texnames):
 x,y=(i%columns)*cell,(i//columns)*cell
 im=Image.open(src/name).convert('RGBA').resize((cell-8,cell-8),Image.Resampling.LANCZOS)
 image=np.pad(np.asarray(im),((4,4),(4,4),(0,0)),mode='edge')
 atlas.paste(Image.fromarray(image),(x,y));tile[name]=(x+4.5,y+4.5,cell-9)
atlas.save(dest/'npc-lod-atlas.png',optimize=True)
DT=np.dtype({'names':['pos','normal','uv','joint','weight'],'formats':[('<f4',3),('<i2',3),('<u2',2),('u1',4),('u1',4)],'offsets':[0,12,18,22,26],'itemsize':32})

def trim(v,indices,step):
 if len(indices)<70:return v.copy(),indices.copy()
 # Keep front/back normals and principal bone boundaries apart if nearby.
 p=v['pos'];key=np.column_stack((np.floor(p/step).astype(np.int32),v['joint'][:,0].astype(np.int32),np.floor(v['uv'].astype(np.float32)/65535*4).astype(np.int32)))
 _,representative,remap=np.unique(key,axis=0,return_index=True,return_inverse=True)
 f=remap[indices.reshape((-1,3))]
 f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]
 if not len(f):return v.copy(),indices.copy()
 _,ii=np.unique(np.sort(f,axis=1),axis=0,return_index=True);f=f[np.sort(ii)]
 keep=np.unique(f);new=np.full(len(representative),-1,dtype=np.int32);new[keep]=np.arange(len(keep))
 vv=v[representative[keep]].copy()
 # Cluster centroid position reduces faceting, but UV and weights stay from a real vertex.
 count=np.bincount(remap)
 for a in range(3):vv['pos'][:,a]=(np.bincount(remap,weights=p[:,a])/count)[keep]
 return vv,new[f].astype('<u2').ravel()

def encode(m,raw):
 groups={False:[],True:[]}
 for part in m['parts']:
  vertices=np.frombuffer(raw,dtype=DT,count=part['vertices'],offset=part['offset'])
  inds=np.frombuffer(raw,dtype='<u2',count=part['indices'],offset=part['indexOffset'])
  # 9.5 cm body surface cells; thinner detail retains silhouette at a distance.
  v,i=trim(vertices,inds,.095)
  if part['texture']:
   x,y,t=tile[part['texture']]
   u=np.float64(v['uv'])/65535.
   v['uv'][:,0]=np.rint((x+t*u[:,0])/side*65535).astype('<u2')
   v['uv'][:,1]=np.rint((y+t*u[:,1])/side*65535).astype('<u2')
  else:
   v['uv'][:]=65535
  groups[bool(part['alpha'])].append((v,i))
 parts=[];blob=bytearray()
 for alpha,g in groups.items():
  if not g:continue
  vs=[];inds=[];n=0
  for v,i in g:vs.append(v);inds.append((i.astype(np.int32)+n).astype('<u2'));n+=len(v)
  v=np.zeros(n,dtype=DT);start=0
  for arr in vs:v[start:start+len(arr)]=arr;start+=len(arr)
  ind=np.concatenate(inds)
  assert len(v)<65536 and len(ind)%3==0 and ind.max()<len(v)
  while len(blob)%4:blob.append(0)
  off=len(blob);blob+=v.tobytes();io=len(blob);blob+=ind.tobytes()
  parts.append(dict(vertices=len(v),indices=len(ind),offset=off,indexOffset=io,texture='npc-lod-atlas.png',color=[1,1,1],alpha=alpha))
 out=dict(version=3,id=m['id'],scale=m['scale'],parts=parts,lod=True)
 j=json.dumps(out,separators=(',',':')).encode();j+=b' '*((-len(j))%4)
 return struct.pack('<4sI',b'WHV3',len(j))+j+blob,sum(p['indices']//3 for p in parts)
stats=[]
for group,subset in enumerate([rows[:51],rows[51:102],rows[102:127],rows[127:]]):
 directory={};payload=bytearray()
 for m,raw in subset:
  while len(payload)%4:payload.append(0)
  packed,count=encode(m,raw);directory[m['id']]=[len(payload),len(packed)]
  payload+=packed;stats.append(count)
 j=json.dumps({'version':1,'models':directory},separators=(',',':')).encode();j+=b' '*((-len(j))%4)
 b=struct.pack('<4sI',b'WCLD',len(j))+j+payload;f=dest/f'npc-lod{group}.whv.gz';f.write_bytes(gzip.compress(b,compresslevel=7,mtime=0));print(f.name,len(b),f.stat().st_size)
print('actors',len(stats),'mean tris',round(sum(stats)/len(stats)),'max',max(stats),'atlas',len(texnames))
