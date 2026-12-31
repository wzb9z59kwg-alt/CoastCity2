import math,json,hashlib,struct
from wc_world_data import asset_blob,TILE
from wc_new_city_tiles import world,route,pointseg
from wc_expansion_landmarks import AIR_SHIFT,HARBOR_SHIFT,AIR_BOUNDS,AIR_ISLAND,HARBOR_CENTER,area,AIR_PATH,HARBOR_PATH,rounded_path
W=world()
def inside(p,poly):
 x,z=p[:2];yes=False
 for a,b in zip(poly,poly[1:]+poly[:1]):
  if (a[1]>z)!=(b[1]>z) and x<(b[0]-a[0])*(z-a[1])/(b[1]-a[1])+a[0]:yes=not yes
 return yes
def tile(p):return W.tile(14,math.floor(p[0]/TILE),math.floor(p[1]/TILE))
assert all(inside(p,AIR_ISLAND) for p in [(AIR_BOUNDS[0],AIR_BOUNDS[1]),(AIR_BOUNDS[0],AIR_BOUNDS[3]),(AIR_BOUNDS[2],AIR_BOUNDS[1]),(AIR_BOUNDS[2],AIR_BOUNDS[3])])
assert len(W.layout['lots'])==1157
assert sum(sum(h[7] for h in W.tile(14,x,z)['houses']) for x in (-1,0) for z in (-1,0))==1157
assert len(W.layout['roads'])==275
assert abs(AIR_SHIFT[0])%512==abs(AIR_SHIFT[1])%512==abs(HARBOR_SHIFT[0])%512==abs(HARBOR_SHIFT[1])%512==0
count=0;total_bytes=0
for x,z in W.airport_tiles:
 code,payload,mime=route(f'/api/wc-new-city/airport/{x}/{z}')
 source=asset_blob('airport',f'{x-AIR_SHIFT[0]//512}/{z-AIR_SHIFT[1]//512}')
 assert code==200 and payload==source and len(payload)%21==0
 count+=len(payload)//21;total_bytes+=len(payload)
assert count==2983571,(count,'airport original count')
harbor_count=0
for x,z in W.harbor['tiles']:
 code,payload,mime=route(f'/api/wc-new-city/landmark/harbor/{x}/{z}')
 source=asset_blob('landmark',f'harbor/{x-HARBOR_SHIFT[0]//512}/{z-HARBOR_SHIFT[1]//512}')
 assert code==200 and payload==source and len(payload)%21==0
 harbor_count+=len(payload)//21
assert harbor_count==54307
assert route('/api/wc-new-city/airport/-5/-5')[0]==404
meta=W.meta();assert meta['airport']==[1173,2415,-math.pi/2]
assert meta['landmarks']['harbor']['sourceScale']==1
# Exact source/map entrances, continuous walkable terrain/deck mask.
for path in [AIR_PATH,HARBOR_PATH]:
 chain=rounded_path(path)
 for a,b in zip(chain,chain[1:]):
  n=max(1,math.ceil(math.dist(a[:2],b[:2])/1.5))
  for j in range(n):
   p=(a[0]+(b[0]-a[0])*j/n,a[1]+(b[1]-a[1])*j/n)
   assert any(inside(p,q) for q in tile(p)['land']),p
assert all(not any(inside((l['x'],l['z']),p) for p in tile((l['x'],l['z']))['accessPlazas']) for l in W.layout['lots'])
# Check center of original airport base is physically land but not terrain-filled.
p=(1173,2415);assert any(inside(p,q) for q in tile(p)['land']);assert not any(inside(p,q) for q in tile(p)['renderLand'])
# Harbor center terrain cut, original route's harbor wet-mask classifies basin in existing JS.
p=HARBOR_CENTER;assert not any(inside(p,q) for q in tile(p)['renderLand'])
# Check complete existing building footprints (not only centers) against every new road.
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def segdist(a,b,c,d):
 if cross(a,b,c)*cross(a,b,d)<=0 and cross(c,d,a)*cross(c,d,b)<=0 and max(min(a[0],b[0]),min(c[0],d[0]))<=min(max(a[0],b[0]),max(c[0],d[0])) and max(min(a[1],b[1]),min(c[1],d[1]))<=min(max(a[1],b[1]),max(c[1],d[1])):return 0
 return min(pointseg(a,c,d),pointseg(b,c,d),pointseg(c,a,b),pointseg(d,a,b))
min_clear=1e9
for a,b,w,kind in W.segments[-W.expansion_meta['roadSegments']:]:
 for l in W.layout['lots']:
  pts=l['footprint']
  if min(a[0],b[0])-20>max(q[0] for q in pts) or max(a[0],b[0])+20<min(q[0] for q in pts):continue
  if min(a[1],b[1])-20>max(q[1] for q in pts) or max(a[1],b[1])+20<min(q[1] for q in pts):continue
  assert not inside(a,pts) and not inside(b,pts)
  gap=min(segdist(a,b,p,q) for p,q in zip(pts,pts[1:]+pts[:1]))-w/2-(2.1 if kind==0 else .18)
  min_clear=min(min_clear,gap)
  assert gap>.01,(l['id'],a,b,w,kind,gap)
print('Minimum new-road edge-to-core-lot clearance',min_clear,'m')
print('PASS: 1157 core lots preserved, 275 core roads preserved; airport original triangles',count,'harbor original triangles',harbor_count,'exact asset bytes, connected approach land masks, source model cutouts and plazas')
# Verify real source-derived wall sections are indexed across tile boundaries and
# vehicle-width samples along every expansion road remain outside the wall strips.
from facility_walls_backend import _load
from collections import defaultdict
walls=_load()
unique={tuple(s) for values in walls.values() for s in values}
assert len(unique)==27730
grid=defaultdict(list)
for x,z,X,Z in unique:
 for i in range(math.floor((min(x,X)-.38)/8),math.floor((max(x,X)+.38)/8)+1):
  for j in range(math.floor((min(z,Z)-.38)/8),math.floor((max(z,Z)+.38)/8)+1):
   grid[i,j].append(((x,z),(X,Z)))
 for i in range(math.floor((min(x,X)-.26)/512),math.floor((max(x,X)+.26)/512)+1):
  for j in range(math.floor((min(z,Z)-.26)/512),math.floor((max(z,Z)+.26)/512)+1):
   assert [x,z,X,Z] in walls[f'{i}/{j}']
samples=0
for a,b,w,kind in W.segments[-W.expansion_meta['roadSegments']:]:
 length=math.dist(a[:2],b[:2]);n=max(1,math.ceil(length));nx=(b[1]-a[1])/length;nz=-(b[0]-a[0])/length
 for i in range(n+1):
  for side in (-2.5,-1.7,-.9,0,.9,1.7,2.5):
   q=(a[0]+(b[0]-a[0])*i/n+nx*side,a[1]+(b[1]-a[1])*i/n+nz*side)
   assert all(pointseg(q,u,v)>.38 for u,v in grid[math.floor(q[0]/8),math.floor(q[1]/8)]),q
   samples+=1
print('PASS: 27,730 indexed wall slices and',samples,'vehicle-width samples clear')
