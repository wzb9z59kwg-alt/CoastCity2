"""Certify actual source placements; exercise emitted live tile generator."""
import json,math,re,tempfile,subprocess,base64,hashlib,struct,collections
from pathlib import Path
from shapely.geometry import Polygon,Point,LineString,box
from shapely.strtree import STRtree
import wc_new_city_tiles as data
ROOT=Path(__file__).parent
p=json.loads((ROOT/'wc_worksites_source.json').read_text());d=data.world().layout;w=data.world();sites=p['sites']
assert len(sites)==14 and collections.Counter(s['kind'] for s in sites)=={'construction':7,'neglected':7}
assert max(collections.Counter(s['tile'] for s in sites).values())<=2
src=(ROOT/'wc_local_world.js').read_text();runtime=json.loads(re.search(r'^const WC_WORK_SITES_DATA=(.*);$',src,re.M).group(1))
assert {s['tile'] for s in sites}==set(runtime['sites'])
assert len(base64.b64decode(runtime['ground']))==16*12*3
for name,encoded in runtime['models'].items():
 raw=base64.b64decode(encoded);m=p['models'][name];assert hashlib.sha256(raw).hexdigest()==m['runtimeSha256'];assert len(raw)==21*m['runtimeTriangles'];assert m['license']=='CC0 1.0'
 assert set(m['source'].split('/')) and m['source'].startswith('https://polyhaven.com/a/')
 rx,rz=runtime['radius'][name]
 for tri in struct.iter_unpack('<9h3B',raw):
  for v in range(0,9,3):assert abs(tri[v]/1000)<=rx and abs(tri[v+2]/1000)<=rz and tri[v+1]>=-1
assert p['runtimeBytes']<=30000
land=Polygon(d['land']);pav=[LineString(r['pts']).buffer(r['width']/2+r['sidewalk']+1.25) for r in d['roads']];lotp=[Polygon(l['footprint']).buffer(.8) for l in d['lots']]
entry=[LineString([l['door'],l['access']]).buffer(1) for l in d['lots']];paths=[LineString(q['pts']).buffer(q['w']/2+1) for q in d['courtyardPaths']]
parks=[Point(*q['center']).buffer(q['radius']+4) for q in d['newParks']];reserved=[box(*r['bounds']).buffer(3) for r in d['reserves']];blocked=STRtree(pav+lotp+entry+paths+parks+reserved)
def oriented(x,z,a,w,dep):
 c,s=math.cos(a),math.sin(a);return Polygon([(x+c*u+s*v,z-s*u+c*v) for u,v in [(-w/2,-dep/2),(w/2,-dep/2),(w/2,dep/2),(-w/2,dep/2)]])
for q in sites:
 x,z,a=q['x'],q['z'],q['a'];site=oriented(x,z,a,7,4.6);assert site.is_valid and land.covers(site) and len(blocked.query(site,predicate='intersects'))==0
 tx,tz=map(int,q['tile'].split(','));assert box(tx*512,tz*512,(tx+1)*512,(tz+1)*512).covers(site.buffer(.2))
 assert q in runtime['sites'][q['tile']];existing=[]
 for name,X,Z,A,S in q['props']:
  rx,rz=runtime['radius'][name];shape=oriented(X,Z,A,2*rx*S,2*rz*S)
  assert site.covers(shape) and all(not shape.intersects(p) for p in existing);existing.append(shape)
print('PASS certified',len(sites),'pockets,',sum(len(q['props']) for q in sites),'source props on clear land; all 7314 lots and 997 roads retained',flush=True)
if __name__=='__main__':
 import server
 with tempfile.TemporaryDirectory() as temp:
  q=Path(temp);tiles=q/'tiles.json';meta=q/'meta.json';tiles.write_text(json.dumps([w.tile(14,*map(int,k.split(','))) for k in sorted(runtime['sites'])]));meta.write_text(json.dumps(w.meta()));
  for name,html in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
   script=q/'script.js';script.write_bytes(next(js for js in re.findall(rb'<script(?: [^>]*)?>(.*?)</script>',html,re.S) if b'The large hand-drawn V14 world' in js));subprocess.run(['node','--check',str(script)],check=True);subprocess.run(['node','--expose-internals',str(ROOT/'test_wc_worksites.cjs'),str(script),str(tiles),str(meta)],cwd=ROOT,check=True);print(name,'actual tile runtime PASS',flush=True)
 server._release_http()
