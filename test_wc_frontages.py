import gzip,json,math,unittest,random
import wc_world_data as w

def box(h):
 _,x,z,a,W,H,D,*_=h;return x,z,math.cos(a),math.sin(a),W/2,D/2

def intersects(a,b):
 x,z,c,s,w,d=a;X,Z,C,S,W,D=b;X-=x;Z-=z;cc=abs(c*C+s*S);ss=abs(c*S-s*C)
 return not (abs(X*c-Z*s)>=w+W*cc+D*ss-.025 or abs(X*s+Z*c)>=d+W*ss+D*cc-.025 or abs(X*C-Z*S)>=W+w*cc+d*ss-.025 or abs(X*S+Z*C)>=D+w*ss+d*cc-.025)

class Frontages(unittest.TestCase):
 def test_counts(self):
  q=w.world();homes=[h for group in q.houses.values() for h in group if h[7]];r=q.frontage_report
  self.assertEqual(sum(not h[8] for h in homes),123454)
  self.assertEqual(sum(h[8] for h in homes),169747)
  self.assertEqual(len(homes),293201)
  self.assertGreater(r['both_sides_after']/r['urban_road_segments'],.98)
  self.assertLess(r['both_sides_before']/r['urban_road_segments'],.01)
 def test_sample_facades_and_clearance(self):
  q=w.world();rng=random.Random(15);tiles=[k for k,v in q.houses.items() if any(h[7] and h[8] for h in v)]
  tested=0
  for x,z in rng.sample(tiles,min(80,len(tiles))):
   t=q.tile(14,x,z);owned=[h for h in t['houses'] if h[7] and h[8]]
   for h in rng.sample(owned,min(4,len(owned))):
    _,X,Z,a,W,H,D,*_=h;B=box(h)
    for other in t['houses']:
     if other is h or other[:7]==h[:7]:continue
     self.assertFalse(intersects(B,box(other)),(h,other))
    front=(X+math.sin(a)*D/2,Z+math.cos(a)*D/2);closest=None
    for p,r,width,kind in t['roadMask']:
     if kind!=0:continue
     dx,dz=r[0]-p[0],r[1]-p[1];l=dx*dx+dz*dz
     if not l:continue
     u=max(0,min(1,((front[0]-p[0])*dx+(front[1]-p[1])*dz)/l));vx=p[0]+u*dx-front[0];vz=p[1]+u*dz-front[1];dist=math.hypot(vx,vz);edge=dist-width/2
     if closest is None or edge<closest[0]:closest=(edge,(vx*math.sin(a)+vz*math.cos(a))/max(.001,dist))
    self.assertIsNotNone(closest);self.assertGreaterEqual(closest[0],1.95);self.assertGreater(closest[1],.75);tested+=1
  self.assertGreater(tested,200)
 def test_tile_border_mask(self):
  q=w.world();t=q.tile(14,-4,-16)
  self.assertGreaterEqual(len(t['roadMask']),len(t['roads']));self.assertTrue(any(not(t['bounds'][0]<=p[0]<=t['bounds'][2] and t['bounds'][1]<=p[1]<=t['bounds'][3]) for p,r,_,_ in t['roadMask']))
  self.assertEqual(w.route('/api/wc-world/meta')[1]['report']['buildings'],293201)
if __name__=='__main__':unittest.main()
