"""Certify actual source Airport V4 walking strips, not guessed sidewalk offsets.
Run from repo root with NumPy and Shapely installed. Source tiles read directly
from immutable original packs, preserving exact coordinates and authored colors.
"""
import hashlib,json,re,unittest
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon,box
from shapely.ops import unary_union
from wc_world_data import pack_index,asset_blob
from wc_expansion_landmarks import AIR_CENTER,AIR_SHIFT
ROOT=Path(__file__).parent
DT=np.dtype([('v','<i2',(3,3)),('rgb','u1',(3,))])
class AirportExteriorWalk(unittest.TestCase):
 def test_source_paving(self):
  pavement=[];blocked=[];audit=[]
  for path in sorted(ROOT.glob('wc_airport_v4_*.pack')):
   _,index=pack_index(path)
   for key in index:
    tx,tz=map(int,key.split('/'));tx+=AIR_SHIFT[0]//512;tz+=AIR_SHIFT[1]//512
    if tx!=2 or tz not in (2,3):continue
    raw=asset_blob('airport',key);a=np.frombuffer(raw,dtype=DT)
    v=a['v'].astype(float)*[.1,.01,.1]+[AIR_CENTER[0],0,AIR_CENTER[1]]
    lo=v.min(1);hi=v.max(1)
    select=(lo[:,0]<1150)&(hi[:,0]>1126)&(lo[:,2]<1847)&(hi[:,2]>1325)
    audit.append((key,hashlib.sha256(raw).hexdigest(),len(a)))
    for i in np.flatnonzero(select):
     rgb=tuple(a['rgb'][i]);L=lo[i];H=hi[i]
     if H[1]-L[1]<.005 and L[1]==.27 and rgb==(165,167,167):pavement.append(Polygon(v[i][:,[0,2]]));continue
     # Source asphalt overlays and every solid above pedestrian foot height.
     if H[1]-L[1]<.005 and .27<=L[1]<.4 and rgb==(94,100,103):blocked.append(Polygon(v[i][:,[0,2]]));continue
     if H[1]>.34 and L[1]<2.1:blocked.append(box(L[0],L[2],H[0],H[2]).buffer(.015))
  self.assertEqual(len(audit),2)
  P=unary_union(pavement);B=unary_union(blocked);runs=[]
  for x in (1127.75,1148.25):
   ok=[]
   for z in range(1327,1844):
    # Entire 1m longitudinal interval and all .45m pedestrian envelope edges.
    corridor=box(x-.45,z-.45,x+.45,z+1.45)
    if P.covers(corridor) and B.disjoint(corridor):ok.append(z)
   for r in np.split(ok,np.flatnonzero(np.diff(ok)!=1)+1):
    if len(r)>=10:runs.append([x,int(r[0]),int(r[-1])+1])
  declared=json.loads(re.search(r'const WC_AIRPORT_EXTERIOR_WALKS=(\[.*?\]);',(ROOT/'wc_geo_traffic.js').read_text()).group(1))
  self.assertEqual(runs,declared)
  self.assertEqual(sum(b-a for x,a,b in runs),989)
  # Independent polygon certificate of each merged whole corridor.
  for x,a,b in runs:
   corridor=box(x-.45,a-.45,x+.45,b+.45)
   self.assertTrue(P.covers(corridor));self.assertTrue(B.disjoint(corridor))
  print('Source tile bytes SHA256, triangles:',audit)
  print('PASS 989m actual source pavement, 6 continuous collision-free corridors, 0 road crossings')
if __name__=='__main__':unittest.main()
