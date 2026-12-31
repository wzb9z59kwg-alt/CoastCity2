import unittest
from shapely.geometry import box
from v12_dense_frontage import fill_gaps
from v12_plaza_layout import footprint
class DenseTest(unittest.TestCase):
 def test_fill(self):
  roads=[dict(id=1,points=[[0,0,0],[100,0,0]],width=6,sidewalk=2)]
  cat=[dict(width=8,depth=10)]
  paved=[box(0,-5,100,5)]
  rows=fill_gaps(roads,cat,[],paved,[],lambda x,z:2,[0])
  self.assertGreater(len(rows),10)
  polys=[footprint(r,cat[0]) for r in rows]
  for i,p in enumerate(polys):
   self.assertFalse(p.intersects(paved[0]))
   self.assertLess(p.distance(paved[0]),.2)
   for q in polys[:i]:self.assertFalse(p.intersects(q))
 def test_water(self):
  self.assertEqual(fill_gaps([dict(id=1,points=[[0,0,0],[100,0,0]],width=6,sidewalk=2)],[dict(width=8,depth=10)],[],[],[],lambda x,z:0,[0]),[])
if __name__=='__main__':unittest.main()
