"""Regression tests for the extracted terrain patch stage."""
import unittest
from pathlib import Path
from engine_iv_bootstrap import apply_iv_bootstrap
from engine_island_patches import apply_island_patches
from engine_vehicle_physics import apply_vehicle_physics_patches
from engine_network_interpolation import apply_network_interpolation_patches
from engine_terrain_patches import apply_terrain_patches


class TerrainPatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        html = Path(__file__).with_name("index.html").read_bytes()
        for stage in (apply_iv_bootstrap, apply_island_patches,
                      apply_vehicle_physics_patches,
                      apply_network_interpolation_patches):
            html = stage(html)
        cls.html = html
        cls.anchor = b"xx=-430-35*Math.sin(i*.87+region)"

    def test_existing_terrain_preserved(self):
        result = apply_terrain_patches(self.html)
        for marker in (
            b"xx=(region===0?-630:-430)",
            b"const MAPSPAN=1000, MAPCENTER=-125;",
            b"extraGPS({x:-385,z:38})",
            b"b.floor(-380,30,-340,46",
            b"regionIndex===0?-1650:-360",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, result)
        self.assertEqual(result.count(b"*MAPSPAN+MAPCENTER,regionIndex===0?-1650:-360,175)"), 2)

    def test_missing_anchor(self):
        with self.assertRaisesRegex(RuntimeError, "8.6 stunt terrain patch mismatch"):
            apply_terrain_patches(self.html.replace(self.anchor, b""))

    def test_duplicate_anchor(self):
        with self.assertRaisesRegex(RuntimeError, "8.6 stunt terrain patch mismatch"):
            apply_terrain_patches(self.html + self.anchor)

    def test_wrong_multi_anchor_count(self):
        with self.assertRaisesRegex(RuntimeError, "8.6 stunt terrain patch mismatch"):
            apply_terrain_patches(self.html + b"*MAPSPAN+MAPCENTER,-360,175)")

    def test_repeated_application(self):
        with self.assertRaisesRegex(RuntimeError, "8.6 stunt terrain patch mismatch"):
            apply_terrain_patches(apply_terrain_patches(self.html))


if __name__ == "__main__":
    unittest.main()
