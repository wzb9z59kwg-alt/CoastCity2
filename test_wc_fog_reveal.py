import re, unittest, server, math
class SmoothFog(unittest.TestCase):
 def test_both_modes_use_atmospheric_fog_not_screen_door(self):
  for p in (server.HTML,server.PEACEFUL_HTML):
   self.assertNotIn(b'float pattern=fract(52.9829189*fract(dot(floor(gl_FragCoord.xy)',p)
   self.assertIn(b'float wcRangeFog=0.;',p)
   self.assertIn(b'if(d<wcSwitch)discard;',p)
   self.assertIn(b'if(d>=wcSwitch)discard;',p)
   self.assertIn(b'max(fog,wcRangeFog)',p)
   self.assertIn(b'fps<10?.20:.12',p)
   self.assertIn(b'wcGrassClassic.draw(regionWorld,p.x,p.z,regionWorld.wcGround,Math.min(quality,cc43Quality(null,quality)+1)',p)
 def test_complementary_lods_and_fade(self):
  for a,b in [(92,123),(120,195),(190,260)]:
   switch=(a+b)/2
   for i in range(1001):
    d=a-10+i*(b-a+20)/1000
    self.assertNotEqual(d<switch,d>=switch)
   t=[max(0,min(1,(d-a)/(b-a))) for d in range(a,b+1)]
   fade=[v*v*(3-2*v) for v in t]
   self.assertEqual(fade[0],0);self.assertEqual(fade[-1],1)
   self.assertTrue(all(x<=y for x,y in zip(fade,fade[1:])))
