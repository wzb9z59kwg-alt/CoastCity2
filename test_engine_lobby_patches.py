"""Regression tests for the extracted lobby patch stage."""
import unittest
from pathlib import Path
from engine_iv_bootstrap import apply_iv_bootstrap
from engine_island_patches import apply_island_patches
from engine_vehicle_physics import apply_vehicle_physics_patches
from engine_network_interpolation import apply_network_interpolation_patches
from engine_terrain_patches import apply_terrain_patches
from engine_lobby_patches import apply_lobby_patches


class LobbyPatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        html = Path(__file__).with_name("index.html").read_bytes()
        for stage in (apply_iv_bootstrap, apply_island_patches,
                      apply_vehicle_physics_patches,
                      apply_network_interpolation_patches,
                      apply_terrain_patches):
            html = stage(html)
        cls.html = html
        cls.anchor = b"owCount+' / 8 Spieler'"

    def test_existing_lobby_preserved(self):
        result = apply_lobby_patches(self.html)
        for marker in (
            b"owCount+' / 30 Spieler'",
            b"owCount+'/30'",
            b"knownWorld:mpRegion===regionIndex?cc85WorldSeen:-1",
            b"if(Array.isArray(q.world.cars)&&(mpRegion!==regionIndex",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, result)
        self.assertNotIn(self.anchor, result)

    def test_missing_anchor(self):
        with self.assertRaisesRegex(RuntimeError, "8.7 lobby patch mismatch"):
            apply_lobby_patches(self.html.replace(self.anchor, b""))

    def test_duplicate_anchor(self):
        with self.assertRaisesRegex(RuntimeError, "8.7 lobby patch mismatch"):
            apply_lobby_patches(self.html + self.anchor)

    def test_wrong_multi_anchor_count(self):
        with self.assertRaisesRegex(RuntimeError, "8.7 lobby patch mismatch"):
            apply_lobby_patches(self.html + b"bis zu acht Spieler")

    def test_repeated_application(self):
        with self.assertRaisesRegex(RuntimeError, "8.7 lobby patch mismatch"):
            apply_lobby_patches(apply_lobby_patches(self.html))


if __name__ == "__main__":
    unittest.main()
