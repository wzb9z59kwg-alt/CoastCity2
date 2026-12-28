"""Keep original tree geometry only over the original mainland, conform to new terrain."""
import numpy as np,sys,json
from pathlib import Path
from matplotlib.tri import Triangulation,LinearTriInterpolator
from wc_geometry import load,arr
from clip_mount_theo import GLB,CENTER,heights,LO,HI,distance_edges
out=Path(sys.argv[2]); a=np.load(out/'mount-theo-audit.npz')
v,f,edges=a['v'],a['f'],a['edges']
# The updated mainland itself is the exact ground for trees, not a surrogate.
tr=Triangulation(v[:,0],v[:,2],f[:,::-1]); interp=LinearTriInterpolator(tr,v[:,1])
md,mb=load(sys.argv[1]);mp=md['meshes'][0]['primitives'][0];h=arr(md,mb,mp['attributes']['POSITION'])[:,1].reshape(577,577)
forest=GLB(); total=0;kept=0
for i,p in enumerate(md['meshes'][1]['primitives']):
 pos=arr(md,mb,p['attributes']['POSITION']).astype(float);pos[:,[0,2]]+=CENTER
 faces=arr(md,mb,p['indices']).reshape(-1,3)
 xz=pos[:,[0,2]];ground=interp(xz[:,0],xz[:,1]); ok=~np.ma.getmaskarray(ground)
 # leave a margin at coast to keep branches from jutting out over water
 ok[ok]=distance_edges(xz[ok],edges)>20
 k=np.all(ok[faces],axis=1);total+=len(faces);faces=faces[k];kept+=len(faces)
 used,ind=np.unique(faces,return_inverse=True)
 pos=pos[used]; pos[:,1]+=np.asarray(ground)[used]-heights(xz[used],h)
 color=md['materials'][p['material']]['pbrMetallicRoughness']['baseColorFactor']
 c=np.tile(np.array(color)*255,(len(pos),1))
 forest.add_node('Original Alpine spruce material '+str(i),pos,ind.reshape(-1,3),c)
forest.save(out/'mount-theo-forest.glb')
print('Forest source triangles',total,'kept',kept)
# Include the corrected original trees in the standalone full-world export.
from wc_geometry import prim
full_path=out/'Wurst_City_V12_Mount_Theo_Zugeschnitten.glb'
if full_path.exists():
 d,b=load(full_path);fd,fb=load(out/'mount-theo-forest.glb')
 if not any(n.get('name','').startswith('Original Alpine spruce material ') for n in d['nodes']):
  result=GLB(d,b)
  for n in fd['nodes']:
   q,v,f=prim(fd,fb,n);c=arr(fd,fb,q['attributes']['COLOR_0']);result.add_node(n['name'],v,f,c)
  tmp=full_path.with_suffix('.tmp');result.save(tmp);tmp.replace(full_path)
