import json, math, sys, hashlib, base64, struct, random
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
from PIL import Image
from shapely.geometry import Polygon, Point, LineString, box
from shapely.strtree import STRtree
from shapely.affinity import rotate,translate
import wc_new_city_tiles as data
# Offline source converter; callers supply a directory containing each verified
# original glTF and diffuse texture alongside rubble_diff_1k.jpg.
if len(sys.argv)!=4:raise SystemExit("usage: wc_build_worksites.py SOURCE_DIRECTORY MANIFEST_JSON RUNTIME_DATA_JSON")
SRC=Path(sys.argv[1])
IDS={'concrete_road_barrier_02':('Amal Kumar',600,0.04),'trashbag':('Benny Weimer',230,0.02),'cardboard_box_01':('Rahul Chaudhary',280,0.02),'cement_bag':('PierreB3D',120,0.015)}

def encode(a):return base64.b64encode(a).decode()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def readmesh(name,limit,vox):
 p=SRC/name;gp=p/'model.gltf';g=json.loads(gp.read_bytes());prim=g['meshes'][0]['primitives'][0];assert len(g['nodes'])==len(g['meshes'])==len(g['buffers'])==1
 assert len(g['meshes'][0]['primitives'])==1 and ('rotation' not in g['nodes'][0] and 'scale' not in g['nodes'][0])
 bp=p/g['buffers'][0]['uri'];blob=bp.read_bytes();assert len(blob)==g['buffers'][0]['byteLength']
 def acc(i):
  a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];ct={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']];n={'VEC3':3,'VEC2':2,'SCALAR':1}[a['type']]
  assert (v.get('byteStride') or np.dtype(ct).itemsize*n)==np.dtype(ct).itemsize*n
  return np.frombuffer(blob,ct,a['count']*n,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],n)
 P=acc(prim['attributes']['POSITION']).astype(float);uv=acc(prim['attributes']['TEXCOORD_0']);F=acc(prim['indices']).reshape(-1,3)
 P+=np.array(g['nodes'][0].get('translation',[0,0,0]));P-=np.array([(P[:,0].min()+P[:,0].max())/2,P[:,1].min(),(P[:,2].min()+P[:,2].max())/2])
 image=g['images'][g['textures'][g['materials'][prim['material']]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]['uri'];ip=p/image;img=np.asarray(Image.open(ip).convert('RGB'));H,W=img.shape[:2]
 # glTF uses top-left convention in texture coordinates. Sample all three vertices and centroid.
 us=uv[F];u=np.concatenate([us,us.mean(1)[:,None,:]],1);xy=(u%1)*np.array([W,H]);color=img[xy[:,:,1].astype(int).clip(0,H-1),xy[:,:,0].astype(int).clip(0,W-1)].mean(1)
 # Preserve source surface grid, choose no invented triangles. Connected triangles are vertex-clustered.
 original=len(F)
 for _ in range(24):
  keys=np.floor(P/vox+.5).astype(np.int32);_,inv=np.unique(keys,axis=0,return_inverse=True)
  C=np.zeros((inv.max()+1,3));weights=np.bincount(inv);np.add.at(C,inv,P);C/=weights[:,None];faces=inv[F];valid=np.all(np.sort(faces,axis=1)[:,1:]!=np.sort(faces,axis=1)[:,:-1],axis=1);faces=faces[valid];cols=color[valid]
  # Retain exactly one orientation for each surviving clustered source triangle.
  _,first=np.unique(np.sort(faces,axis=1),axis=0,return_index=True);faces=faces[first];cols=cols[first];Q=np.round(C[faces]*1000).astype(np.int16)
  valid=np.linalg.norm(np.cross((Q[:,1]-Q[:,0]).astype(float),(Q[:,2]-Q[:,0]).astype(float)),axis=1)>.01;Q=Q[valid];cols=cols[valid]
  if len(Q)<=limit:break
  vox*=1.15
 assert 12<len(Q)<=limit,(name,len(Q))
 raw=b''.join(struct.pack('<9h3B',*q.reshape(-1),*np.round(c).astype(np.uint8)) for q,c in zip(Q,cols));extent=np.max(np.abs(Q[:, :, (0,2)]),axis=(0,1))/1000
 m={'source':f'https://polyhaven.com/a/{name}','license':'CC0 1.0','author':IDS[name][0],'originalTriangles':original,'runtimeTriangles':len(Q),'span':[round(float(t),4) for t in np.ptp(P,axis=0)],'radius':[round(float(t)+.01,4) for t in extent],'sha256':sha(bp),'gltfSha256':sha(gp),'diffuseSha256':sha(ip),'files':[{'url':f'https://dl.polyhaven.org/file/ph-assets/Models/gltf/1k/{name}/{name}_1k.gltf','sha256':sha(gp),'bytes':gp.stat().st_size},{'url':f'https://dl.polyhaven.org/file/ph-assets/Models/gltf/1k/{name}/{bp.name}','sha256':sha(bp),'bytes':bp.stat().st_size},{'url':f'https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/{name}/{ip.name}','sha256':sha(ip),'bytes':ip.stat().st_size}], 'runtimeSha256':hashlib.sha256(raw).hexdigest(),'voxelSize':round(vox,6)}
 return raw,m
meshes={};manifest={}
for n,(_,l,v) in IDS.items():
 raw,m=readmesh(n,l,v);meshes[n]=encode(raw);manifest[n]=m;print(n,m['span'],m['runtimeTriangles'],m['radius'],flush=True)

world=data.world();d=world.layout;roads=d['roads'];lots=d['lots'];land=Polygon(d['land']);pav=[LineString(r['pts']).buffer(r['width']/2+r['sidewalk']+1.25) for r in roads];lotp=[Polygon(l['footprint']).buffer(.8) for l in lots]
entry=[LineString([l['door'],l['access']]).buffer(1.0) for l in lots];paths=[LineString(q['pts']).buffer(q['w']/2+1.0) for q in d['courtyardPaths']]
parks=[Point(*p['center']).buffer(p['radius']+4) for p in d['newParks']];reserved=[box(*r['bounds']).buffer(3) for r in d['reserves']]
# Infill site pockets exclude every physical footprint and certified access path, even if a different tile owns it.
blocked=pav+lotp+entry+paths+parks+reserved;tree=STRtree(blocked)

def clear(poly):return land.covers(poly) and not len(tree.query(poly,predicate='intersects'))
def oriented(x,z,a,w,dep):
 cs,sn=math.cos(a),math.sin(a);return Polygon([(x+cs*X+sn*Z,z-sn*X+cs*Z) for X,Z in [(-w/2,-dep/2),(w/2,-dep/2),(w/2,dep/2),(-w/2,dep/2)]])
# Nearby existing commercial/industrial building identifies a realistic staging/service parcel;
# road direction orients each pocket, never enclosing any preexisting access.
commercial=[l for l in lots if l['type']!='mission' and (l['zone']=='industrial' or l['asset_profile'] in ('warehouse','workshop','shop','mixed-use','office'))];ct=STRtree([Point(l['x'],l['z']) for l in commercial])
candidates=[]
for r in roads:
 pts=r['pts'];line=LineString(pts);L=line.length
 if L<22:continue
 for t in range(12,int(L)-12,12):
  p=line.interpolate(t);A=line.interpolate(t-1.0);B=line.interpolate(t+1.0);dx=B.x-A.x;dz=B.y-A.y;norm=math.hypot(dx,dz);ux=dx/norm;uz=dz/norm;a=math.atan2(-uz,ux)
  for side in (-1,1):
   # 6.8x4.8m pocket, immediately behind public sidewalk clearance.
   x=round(p.x-uz*side*(r['width']/2+r['sidewalk']+5.0),3);z=round(p.y+ux*side*(r['width']/2+r['sidewalk']+5.0),3);a1=round(a+(math.pi if side<0 else 0),6)
   site=oriented(x,z,a1,7.0,4.6)
   minx,minz,maxx,maxz=site.bounds
   if math.floor((minx-.3)/512)!=math.floor((maxx+.3)/512) or math.floor((minz-.3)/512)!=math.floor((maxz+.3)/512):continue
   if not clear(site):continue
   k=int(ct.nearest(Point(x,z)));near=commercial[k];D=math.hypot(x-near['x'],z-near['z']);
   if D>42:continue
   # Candidate must be genuinely beside the nearest active street; no isolated remote plot.
   candidates.append((x,z,a1,site,near['id'],near['zone'],r['id'],D))
print('candidates',len(candidates),flush=True)
# Interleave industrial construction pockets and smaller neglected service yards.
rng=random.Random(2439);rng.shuffle(candidates);selected=[];tiles=Counter()
for mode,limit in [('construction',7),('neglected',7)]:
 n=0
 for x,z,a,site,lid,zone,rid,dist in candidates:
  if mode=='construction' and zone!='industrial':continue
  if any(math.hypot(x-q['x'],z-q['z'])<115 for q in selected):continue
  key=f'{math.floor(x/512)},{math.floor(z/512)}'
  if tiles[key]>=2:continue
  # Source objects grounded on the original vacant site. Barrier row never spans the public path.
  rows=[('concrete_road_barrier_02',-2.25,-1.6,0,1),('concrete_road_barrier_02',-.5,-1.6,0,1),('concrete_road_barrier_02',1.25,-1.6,0,1),('cement_bag',-2.2,.3,.2,1),('cement_bag',-1.4,.7,-.12,1),('cement_bag',-2.1,1.3,1.5,1),('cardboard_box_01',1.5,.4,.4,1)] if mode=='construction' else [('concrete_road_barrier_02',-1.9,-1.1,.12,1),('trashbag',-2,.4,.5,1),('trashbag',-1.3,1.3,1.7,.85),('trashbag',1.3,.7,3.8,1),('cardboard_box_01',2.4,.25,.7,1),('cardboard_box_01',.3,1.55,-.7,.8)]
  cs,sn=math.cos(a),math.sin(a);props=[];used=[]
  for name,u,v,da,scale in rows:
   xx=round(x+cs*u+sn*v,3);zz=round(z-sn*u+cs*v,3);aa=round(a+da,6);rx,rz=manifest[name]['radius'];poly=oriented(xx,zz,aa,rx*scale*2,rz*scale*2)
   if not site.covers(poly) or any(poly.intersects(q) for q in used):continue
   props.append([name,xx,zz,aa,scale]);used.append(poly)
  if len(props)<5:continue
  selected.append({'x':x,'z':z,'a':a,'kind':mode,'lot':lid,'road':rid,'tile':key,'props':props});tiles[key]+=1;n+=1
  if n>=limit:break
 assert n>=4,(mode,n)
print('sites',Counter(x['kind'] for x in selected),'tiles',tiles,flush=True)
# Real rubble diffuse sampled once into a compact 16x12 set of cell colours. No new texture upload.
rubblep=SRC/'rubble_diff_1k.jpg';im=Image.open(rubblep).convert('RGB').resize((16,12),Image.Resampling.BOX);ground=encode(np.asarray(im,dtype=np.uint8).tobytes())
manifest['rubble_surface']={'source':'https://polyhaven.com/a/rubble','author':'Amal Kumar','license':'CC0 1.0','sha256':sha(rubblep),'download':'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/rubble/rubble_diff_1k.jpg','runtime':'16x12 diffuse colour samples on flat patch; not a new rubble mesh'}
bytile=defaultdict(list)
for q in selected:bytile[q['tile']].append(q)
rt={'models':meshes,'radius':{n:m['radius'] for n,m in manifest.items() if 'radius'in m},'sites':bytile,'ground':ground}
Path(sys.argv[2]).write_text(json.dumps({'license':'CC0 1.0 originals by Poly Haven; source-derived compact triangle meshes and colour samples','models':manifest,'sites':selected,'runtimeBytes':sum(len(base64.b64decode(v)) for v in meshes.values())},indent=2)+'\n')
Path(sys.argv[3]).write_text(json.dumps(rt,separators=(',',':')))
