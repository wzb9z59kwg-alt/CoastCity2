import gzip,json,math,unittest,struct
import wc_world_data as w

def inside(p,poly):
    x,z=p;out=False
    for a,b in zip(poly,poly[1:]+poly[:1]):
        if (a[1]>z)!=(b[1]>z) and x<(b[0]-a[0])*(z-a[1])/(b[1]-a[1])+a[0]:out=not out
    return out

class LandmarksTests(unittest.TestCase):
    def test_asset_integrity(self):
        world=w.world();_,idx=w.pack_index(w.HERE/'wc_landmarks.pack')
        self.assertEqual(len(idx),8)
        for kind,m in world.landmarks.items():
            X,Z=m['center']
            self.assertEqual(len(m['tiles']),4)
            for x,z in m['tiles']:
                status,raw,_=w.route(f'/api/wc-world/landmark/{kind}/{x}/{z}')
                self.assertEqual(status,200);self.assertGreater(len(raw),0);self.assertEqual(len(raw),21*idx[f'{kind}/{x}/{z}'][2])
                for a,b,c,d,e,f,g,h,i in (struct.unpack_from('<9h',raw,n) for n in range(0,len(raw),21)):
                    for u,v in [(a,c),(d,f),(g,i)]:
                        self.assertTrue(x*512-.051<=X+u/10<=(x+1)*512+.051)
                        self.assertTrue(z*512-.051<=Z+v/10<=(z+1)*512+.051)
        self.assertEqual(w.route('/api/wc-world/landmark/stunt/0/0')[0],404)
        self.assertEqual(w.route('/api/wc-world/landmark/../../server.py')[0],404)
    def test_connections(self):
        d=json.loads(gzip.decompress((w.HERE/'wc_world_v14.json.gz').read_bytes()));points={tuple(r[:2]) for r in d['roads']}|{tuple(r[3:5]) for r in d['roads']}
        approaches=w.landmark_approach_roads();chains=[]
        for r in approaches:
            if not chains or chains[-1][-1][3:6]!=r[:3]:chains.append([])
            chains[-1].append(r)
        self.assertEqual(len(chains),2)
        self.assertEqual([tuple(c[-1][3:5]) for c in chains],[(1500000,-805000),(1829000,-213333)])
        for c in chains:
            self.assertIn(tuple(c[0][:2]),points)
            for r in c:
                a,b=(r[0]+r[3])/200,(r[1]+r[4])/200;t=w.world().tile(14,math.floor(a/512),math.floor(b/512));self.assertTrue(any(inside((a,b),poly) for poly in t['land']))
    def test_harbor_basin(self):
        q=w.world();x,z=q.landmarks['harbor']['center'];t=q.tile(14,math.floor(x/512),math.floor(z/512))
        self.assertTrue(any(inside((x,z),p) for p in t['land']))
        self.assertFalse(any(inside((x,z),p) for p in t['renderLand']))
        self.assertEqual(sum(h[7] and not h[8] for group in q.houses.values() for h in group),123454)

if __name__=='__main__':unittest.main()
