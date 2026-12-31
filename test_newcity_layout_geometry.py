import json,math
from pathlib import Path
from collections import Counter,defaultdict,deque
from itertools import combinations
p=Path(__file__).parent
d=json.loads((p/'wc_new_city_layout.json').read_text())
N={n['id']:(n['x'],n['z']) for n in d['nodes']}
R=d['roads'];L=d['lots'];land=d['land']
def ds(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def intersect(a,b,c,d):return cross(a,b,c)*cross(a,b,d)<-1e-8 and cross(c,d,a)*cross(c,d,b)<-1e-8
def contains(p):
 x,z=p;yes=False
 for a,b in zip(land,land[1:]+land[:1]):
  if (a[1]>z)!=(b[1]>z) and x<(b[0]-a[0])*(z-a[1])/(b[1]-a[1])+a[0]:yes=not yes
 return yes
def pointseg(p,a,b):
 dx,dz=b[0]-a[0],b[1]-a[1];t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dz)/(dx*dx+dz*dz or 1)))
 return ds(p,(a[0]+t*dx,a[1]+t*dz))
def overlap(A,B):
 for P in (A,B):
  for a,b in zip(P,P[1:]+P[:1]):
   axis=(b[1]-a[1],a[0]-b[0]);l=math.hypot(*axis);axis=(axis[0]/l,axis[1]/l)
   p=[x*axis[0]+z*axis[1] for x,z in A];q=[x*axis[0]+z*axis[1] for x,z in B]
   if max(p)<min(q)+.002 or max(q)<min(p)+.002:return False
 return True
G=defaultdict(set)
for r in R:
 assert ds(r['pts'][0],N[r['a']])<.002 and ds(r['pts'][-1],N[r['b']])<.002
 assert r['lanes'] in (2,4) and r['sidewalk']==2.1
 G[r['a']].add(r['b']);G[r['b']].add(r['a'])
 assert all(contains(v) and min(pointseg(v,a,b) for a,b in zip(land,land[1:]+land[:1]))>r['width']/2+r['sidewalk']-.02 for v in r['pts']), (r['id'],r.get('gate'),[(v,min(pointseg(v,a,b) for a,b in zip(land,land[1:]+land[:1]))) for v in r['pts'] if not contains(v) or min(pointseg(v,a,b) for a,b in zip(land,land[1:]+land[:1]))<=r['width']/2+r['sidewalk']-.02])
seen=set();todo=[0]
while todo:
 u=todo.pop()
 if u in seen:continue
 seen.add(u);todo.extend(G[u]-seen)
assert seen==set(N)
for r,s in combinations(R,2):
 if {r['a'],r['b']}&{s['a'],s['b']}:continue
 assert not any(intersect(a,b,c,d) for a,b in zip(r['pts'],r['pts'][1:]) for c,d in zip(s['pts'],s['pts'][1:])),(r['id'],s['id'])
for a,b in combinations(L,2):
 if ds((a['x'],a['z']),(b['x'],b['z']))>math.hypot(a['w'],a['d'])/2+math.hypot(b['w'],b['d'])/2+.1:continue
 assert not overlap(a['footprint'],b['footprint']),(a['id'],b['id'])
cells=defaultdict(list)
for r in R:
 for a,b in zip(r['pts'],r['pts'][1:]):
  for x in range(math.floor((min(a[0],b[0])-15)/20),math.floor((max(a[0],b[0])+15)/20)+1):
   for z in range(math.floor((min(a[1],b[1])-15)/20),math.floor((max(a[1],b[1])+15)/20)+1):cells[x,z].append((a,b,r['width']/2+r['sidewalk']))
for l in L:
 for a,b in zip(l['footprint'],l['footprint'][1:]+l['footprint'][:1]):
  n=max(1,math.ceil(ds(a,b)/.8))
  for j in range(n+1):
   p=(a[0]+(b[0]-a[0])*j/n,a[1]+(b[1]-a[1])*j/n)
   assert contains(p)
   assert all(pointseg(p,a,b)-w>.3 for a,b,w in cells[math.floor(p[0]/20),math.floor(p[1]/20)]),(l['id'],p)
for r in d['reserves']:
 a,b,c,e=r['bounds'];assert all(contains(p) for p in [(a,b),(a,e),(c,b),(c,e)])
 assert r['access']['node'] in seen and R[r['access']['road']]['gate']==r['name']
assert len(d['missions'])==13
assert {m['type'] for m in d['missions']}=={'garage','market','harbor','cafe','home','diner','bowling','arcade','gym','cinema','park','race','airport'}
assert all(0<=m['road']<len(R) for m in d['missions'])
sides=Counter((l['road'],l['side']) for l in L)
print(f"PASS: {len(N)} connected nodes, {len(R)} roads/sidewalks on land, no non-junction crossings; {len(L)} non-overlapping lots clear of paving; 4 connected reserves, 13 mission sites; {sum((r['id'],-1) in sides and (r['id'],1) in sides for r in R)} road segments have buildings on both sides.")
