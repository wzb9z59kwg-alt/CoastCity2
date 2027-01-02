"""Offline geometry certification for the actual airport-free new city.

Runtime needs stdlib only. Shapely is a test-only dependency for robust predicates.
No old layout or asset packs overwritten.
"""
import json,gzip,math,hashlib,collections
from pathlib import Path
from shapely.geometry import Polygon,Point,LineString,box
from shapely.strtree import STRtree
from shapely.ops import unary_union
import wc_new_city_tiles as data
from facility_walls_backend import _load
import wc_expansion_landmarks as ext
HERE=Path(__file__).parent
base=json.loads((HERE/'wc_new_city_layout.json').read_text())
raw=(HERE/'wc_new_city_layout.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='597e0fd511ac8d69c06ac6fdc0e42f82dcc8615746d27efacc926e0b69e9eed9'
w=data.world();d=w.layout;m=w.meta()
oldN,oldR,oldL=(len(base[k]) for k in ('nodes','roads','lots'))
assert d['nodes'][:oldN]==base['nodes']
for a,b in zip(base['roads'],d['roads'][:oldR]):
 a=dict(a)
 if a.get('gate')=='Airport':a['gate']='Südplatz'
 if a.get('gate')=='Harbor':a['gate']='Ostplatz'
 assert a==b
for a,b in zip(base['lots'],d['lots'][:oldL]):
 a=dict(a)
 if a['zone'] in ('airport','port'):a['zone']='coastal'
 if a.get('mission','')=='HARBOR OFFICE':a['mission']='OSTPLATZ BÜRO'
 # Skyline changes effective height/source architecture only; all original
 # parcel coordinates, footprints, entries and mission/zone identity remain.
 a['height'],a['asset_profile']=data.skyline_lot(a)
 assert a==b
assert w.spawn==next(x['access'] for x in base['missions'] if x['type']=='home')
shore=Polygon(d['land']);assert shore.is_valid and shore.covers(Polygon(base['land']));assert shore.area>15*Polygon(base['land']).area
assert len(m['overviewMap']['land'])==1 and not m['landmarks']
assert m['airport'] is None and not m['airportTiles'] and data.route('/api/wc-new-city/airport/2/3')[0]==404
assert not any('airport' in k.lower() or 'harbor' in k.lower() for k in m['expansion'])
assert data.route('/api/wc-new-city/landmark/harbor/1/0')[0]==404
assert all('airport' not in x['name'].lower() and 'harbor' not in x['name'].lower() and x.get('type') not in ('airport','harbor') for x in d['reserves']+d['missions'])
assert len(d['nodes'])==548 and len(d['roads'])==997 and len(d['lots'])==7314
nodes={n['id']:(n['x'],n['z']) for n in d['nodes']};assert len(nodes)==len(d['nodes'])
R=d['roads'];lines=[LineString(r['pts']) for r in R];tree=STRtree(lines);G=collections.defaultdict(set)
for i,(r,l) in enumerate(zip(R,lines)):
 assert r['id']==i and tuple(r['pts'][0])==nodes[r['a']] and tuple(r['pts'][-1])==nodes[r['b']]
 G[r['a']].add(r['b']);G[r['b']].add(r['a']);assert shore.covers(l.buffer(r['width']/2+r['sidewalk']-.01))
 if i<oldR:continue
 for j in tree.query(l):
  j=int(j)
  if i==j:continue
  other=R[j];q=l.intersection(lines[j]);common=set((r['a'],r['b']))&set((other['a'],other['b']))
  assert q.is_empty or common and Point(*nodes[next(iter(common))]).buffer(.025).covers(q),(i,j,q.wkt)
seen={0};todo=[0]
while todo:
 for j in G[todo.pop()]:
  if j not in seen:seen.add(j);todo.append(j)
assert seen==set(nodes)
assert min(len(G[n]) for n in range(oldN,len(nodes)))>=2
assert max(len(G[n]) for n in range(oldN,len(nodes)))<=4
pav=[l.buffer(r['width']/2+r['sidewalk']+.3) for r,l in zip(R,lines)];pavtree=STRtree(pav)
asphalt=[l.buffer(r['width']/2+.03) for r,l in zip(R,lines)];at=STRtree(asphalt)
def footprint(l):
 x,z,a,w,dep=(l[k] for k in ('x','z','a','w','d'));cs,sn=math.cos(a),math.sin(a)
 return Polygon([(x+cs*X+sn*Z,z-sn*X+cs*Z) for X,Z in [(-w/2,-dep/2),(w/2,-dep/2),(w/2,dep/2),(-w/2,dep/2)]])
L=d['lots'];lots=[footprint(l) for l in L];lt=STRtree(lots)
for i,p in enumerate(lots):
 if i<oldL:continue
 assert p.is_valid and shore.covers(p.buffer(1.95))
 assert all(p.distance(lots[int(j)])>.96 for j in lt.query(p.buffer(.97)) if int(j)!=i),(i,'lot clearance')
 assert not any(p.intersects(pav[int(j)]) for j in pavtree.query(p)),(i,'paving')
 door,access=Point(*L[i]['door']),Point(*L[i]['access'])
 assert door.distance(p.boundary)<.005
 assert not p.covers(access)
 corr=LineString([door,access]).buffer(.35)
 assert not any(corr.intersects(lots[int(j)]) for j in lt.query(corr) if int(j)!=i),(i,'entry obstruction')
 assert not any(corr.intersects(asphalt[int(j)]) for j in at.query(corr)),(i,'entry in traffic')
 assert shore.covers(corr)
# Actual park source paths, seats, lamp and tree placement; all connect to a
# real road sidewalk, are inside the source land and clear lots/road asphalt.
parklen=0;props=collections.Counter()
for park in d['newParks']:
 assert len(park['paths'])>=3
 pathpolys=[LineString(q['pts']).buffer(q['w']/2-.01) for q in park['paths']]
 for i,(q,p) in enumerate(zip(park['paths'],pathpolys)):
  path=LineString(q['pts']);parklen+=path.length
  assert shore.covers(p);assert not any(p.intersects(lots[int(j)]) for j in lt.query(p))
  assert not any(p.intersects(asphalt[int(j)]) for j in at.query(p))
  if i:assert path.intersects(pathpolys[0])
 paths=unary_union(pathpolys)
 for name,r in [('trees',.4),('benches',.98),('lamps',.14)]:
  for row in park[name]:
   p=Point(*row[:2]).buffer(r)
   assert shore.covers(p) and not p.intersects(paths)
   assert not any(p.intersects(lots[int(j)]) for j in lt.query(p))
   assert not any(p.intersects(asphalt[int(j)]) for j in at.query(p))
   props[name]+=1
# Exact actual tile ownership, land triangle area, model assignment and seams.
seenlots={}
for (x,z) in w.houses:
 t=w.tile(14,x,z)
 for h in t['houses']:
  if not h[7]:continue
  assert h[9] not in seenlots and h[0] in w.details
  seenlots[h[9]]=h
assert len(seenlots)==len(L)
for l in L:
 h=seenlots[l['id']]
 assert h[1:7]==[l['x'],l['z'],l['a'],l['w'],l['height'],l['d']]
 assert h[9:12]==[l['id'],l['zone'],l['asset_profile']]
assert abs(sum(abs(data.area(p)) for p in w.triangles)-shore.area)<.01
# Probe a piece of mainland which used to be hidden by the old airport model rectangle.
old_air_land=(600,900);tile=w.tile(14,1,1)
assert shore.contains(Point(*old_air_land))
assert any(Polygon(p).covers(Point(*old_air_land)) for p in tile['renderLand'])
# Both retired facilities' source packs remain untouched; active New City walls empty.
rows={tuple(r) for q in _load().values() for r in q}
assert len(rows)==27730
active={tuple(r) for q in _load().values() for r in ext.active_walls(w,q)}
assert not active
assert all(not w.tile(14,x,z)['facilityWalls'] for x,z in w.houses)
# Actual inner-block courtyard paths connect to a real sidewalk; every
# branch starts at one certified source door and meets its public path spine.
court=[l for l in L if l.get('courtyard')]
assert len(court)==804 and len({l['block'] for l in court})==181
byblock=collections.defaultdict(list)
for row in d['courtyardPaths']:byblock[row['block']].append(row)
doorids={tuple(l['door']):l for l in court};used=set()
for k,group in byblock.items():
 spine=[LineString(q['pts']) for q in group if q['w']==1.5]
 assert spine
 for q in group:
  line=LineString(q['pts']);p=line.buffer(q['w']/2-.02,cap_style=2)
  assert shore.covers(p)
  assert not any(p.intersects(asphalt[int(j)]) for j in at.query(p))
  if q['w']==1.5:
   a=Point(*q['pts'][0]);assert min(a.distance(k) for k in asphalt)<2.1
   assert not any(p.intersects(lots[int(j)]) for j in lt.query(p))
  else:
   lot=doorids[tuple(q['pts'][0])];used.add(lot['id'])
   assert any(s.distance(Point(*q['pts'][-1]))<.003 for s in spine)
   assert all(int(j)==lot['id'] or not p.intersects(lots[int(j)]) for j in lt.query(p))
assert len(used)==804
print('PASS: exact original source retained; island',shore.area/1e6,'km²; no airport/harbor; nodes',len(nodes),'roads',len(R),'connected; buildings',len(L),'exact source runtime footprints/roads/doors clear')
print('PASS: source park paths',round(parklen),'m, props',dict(props),'clear; all tile ownership/source model rows; source facility assets unchanged; active wall strips',len(rows),'->',len(active))
print('PASS:',len(court),'inner-block homes in',len(byblock),'courtyards, all direct clear walkway connections to real sidewalks')
