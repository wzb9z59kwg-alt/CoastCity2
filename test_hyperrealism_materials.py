import unittest
from hyperrealism_materials import apply, ANCHOR

class MaterialPatchTest(unittest.TestCase):
    def test_patch_and_idempotence(self):
        original=(b'const fs=`'+ANCHOR.encode()+b'`;function cc44ShaderSource('
                  +b'if(!gl.getShaderParameter(a,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(a));return a}')
        patched=apply(original)
        self.assertNotEqual(patched, original)
        self.assertIn(b'cc50BaseFS',patched)
        self.assertIn(b'window.cc50MaterialRenderer',patched)
        self.assertEqual(apply(patched),patched)
    def test_incompatible(self):
        self.assertEqual(apply(b'other'),b'other')

if __name__=='__main__':
    unittest.main()
