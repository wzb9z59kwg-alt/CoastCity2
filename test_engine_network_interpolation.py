"""Regression tests for the extracted network interpolation stage."""
import unittest
from pathlib import Path
from engine_iv_bootstrap import apply_iv_bootstrap
from engine_island_patches import apply_island_patches
from engine_vehicle_physics import apply_vehicle_physics_patches
from engine_network_interpolation import apply_network_interpolation_patches


class NetworkInterpolationPatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = apply_vehicle_physics_patches(apply_island_patches(
            apply_iv_bootstrap(Path(__file__).with_name("index.html").read_bytes())
        ))
        cls.anchor = b"setInterval(()=>onlineTick(performance.now()),150);"

    def test_existing_interpolation_preserved(self):
        result = apply_network_interpolation_patches(self.html)
        for marker in (
            b"function cc85Angle(",
            b"function cc85Target(",
            b"function cc85Smooth(",
            b"function cc85Direct(",
            b"stamp<=p.stamp",
            b"Math.min(.35,age+.07)",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, result)

    def test_controller_hook_preserved(self):
        result = apply_network_interpolation_patches(self.html)
        self.assertEqual(result.count(
            b"last=now;try{cc85Smooth(now,dt);wcPadTick(dt);dotUpdate(now);"
        ), 1)

    def test_missing_anchor(self):
        with self.assertRaisesRegex(RuntimeError, "8.5 network patch mismatch"):
            apply_network_interpolation_patches(self.html.replace(self.anchor, b""))

    def test_duplicate_anchor(self):
        with self.assertRaisesRegex(RuntimeError, "8.5 network patch mismatch"):
            apply_network_interpolation_patches(self.html + self.anchor)

    def test_repeated_application(self):
        with self.assertRaisesRegex(RuntimeError, "8.5 network patch mismatch"):
            apply_network_interpolation_patches(apply_network_interpolation_patches(self.html))


if __name__ == "__main__":
    unittest.main()
