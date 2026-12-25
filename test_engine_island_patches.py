"""Regression tests for the island patch stage, after IV bootstrap."""
import unittest
from pathlib import Path
from engine_iv_bootstrap import apply_iv_bootstrap
from engine_island_patches import apply_island_patches


class IslandPatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = apply_iv_bootstrap(
            Path(__file__).with_name("index.html").read_bytes()
        )
        cls.anchor = b"const nodes=coords.map(([x,z],i)=>({x,z,i,links:[],owner:null})), roads=[],edges=[];"

    def test_island_layout_and_boundaries(self):
        result = apply_island_patches(self.html)
        self.assertIn(b"const islandLayouts=", result)
        self.assertIn(b"return x>-369&&(x<194", result)
        self.assertIn(b"mpRegion=null;mpPending=null;mpPassenger=false;", result)
        self.assertIn(b"gl.deleteBuffer(m.b);f.preview=null;", result)

    def test_missing_anchor(self):
        with self.assertRaisesRegex(RuntimeError, "8.3 island patch mismatch"):
            apply_island_patches(self.html.replace(self.anchor, b""))

    def test_duplicate_anchor(self):
        with self.assertRaisesRegex(RuntimeError, "8.3 island patch mismatch"):
            apply_island_patches(self.html + self.anchor)

    def test_repeated_application(self):
        with self.assertRaisesRegex(RuntimeError, "8.3 island patch mismatch"):
            apply_island_patches(apply_island_patches(self.html))


if __name__ == "__main__":
    unittest.main()
