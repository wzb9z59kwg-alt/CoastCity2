import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
import shapely as s
from v12_expand_city_organic import (
    street_candidates, district_influence, signed_distance, nonoverlap,
    validate_reference, audit_new_graph, save, sha,
)

class OrganicExpansionTests(unittest.TestCase):
    def test_irregular_deterministic_layout_and_transition(self):
        zones=[(0,0,1800,1900)]
        p,e=street_candidates(zones,seed=8)
        q,f=street_candidates(zones,seed=8)
        np.testing.assert_array_equal(p,q)
        np.testing.assert_array_equal(e,f)
        segments=p[e]
        mid=segments.mean(1)
        d=signed_distance(mid,zones)
        self.assertGreater((d>0).sum(),100)
        self.assertGreater((d<0).sum(),100)
        # Not a two-axis rectangular lattice: all angle bins represented.
        v=segments[:,1]-segments[:,0]
        angle=np.mod(np.arctan2(v[:,1],v[:,0]),np.pi)
        self.assertTrue(np.all(np.histogram(angle,bins=12,range=(0,np.pi))[0]>0))
        self.assertGreater(np.std(np.linalg.norm(v,axis=1)),10)
        self.assertTrue(np.all((district_influence(mid,zones)>=0)&(district_influence(mid,zones)<=1)))

    def test_deduplicate_footprints(self):
        a=np.array([s.box(0,0,3,3),s.box(2,2,4,4),s.box(5,5,6,6)])
        result=a[nonoverlap(a)]
        self.assertEqual(len(result),2)
        self.assertFalse(result[0].intersects(result[1]))

    def test_reference_guard(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'frontage').mkdir()
            paths={'baseCatalogSha256':root/'frontage/catalog.json',
                   'baseRoadsSha256':root/'traffic-roads.json',
                   'baseFrontageSha256':root/'frontage/manifest.json',
                   'terrainSha256':root/'terrain.glb'}
            for p in paths.values():p.write_text('fixture')
            ref=root/'old.json';save(ref,{k:sha(p) for k,p in paths.items()})
            validate_reference(root,paths['terrainSha256'],ref)
            paths['baseRoadsSha256'].write_text('different')
            with self.assertRaisesRegex(ValueError,'baseRoadsSha256'):
                validate_reference(root,paths['terrainSha256'],ref)

    def test_crossing_rejected_and_connected_link_valid(self):
        old=[dict(id=1,a=0,b=1,points=[[0,1,0],[20,1,0]])]
        valid=[dict(id=2,a=1,b=2,points=[[20,1,0],[20,1,30]])]
        self.assertEqual(audit_new_graph(old,valid)['unconnectedNewNodes'],0)
        crossing=[dict(id=3,a=10,b=11,points=[[10,1,-10],[10,1,10]])]
        with self.assertRaisesRegex(ValueError,'Unconnected crossing'):
            audit_new_graph(old,crossing)
        isolated=[dict(id=4,a=12,b=13,points=[[40,1,40],[50,1,50]])]
        with self.assertRaisesRegex(ValueError,'Unconnected expansion'):
            audit_new_graph(old,isolated)

if __name__=='__main__':unittest.main()
