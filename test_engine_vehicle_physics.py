"""Regression tests for the extracted stunt and vehicle patch stage."""
import unittest
from pathlib import Path
from engine_iv_bootstrap import apply_iv_bootstrap
from engine_island_patches import apply_island_patches
from engine_vehicle_physics import apply_vehicle_physics_patches


class VehiclePhysicsPatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = apply_island_patches(apply_iv_bootstrap(
            Path(__file__).with_name("index.html").read_bytes()
        ))
        cls.anchor = b"if(!(x>-369&&Math.abs(z)<369&&(x<194||(x<271&&Math.abs(z-airfield.z)<154)))||wall||other)"

    def test_existing_vehicle_features_preserved(self):
        result = apply_vehicle_physics_patches(self.html)
        for marker in (
            b"c.airVY-=9.81*dt",
            b"function cc84Crash(",
            b"function cc84RampStep(",
            b"function cc84AirStep(",
            b"airPitch:c.airPitch||0",
            b"function cc84TickOther(",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, result)

    def test_missing_anchor(self):
        with self.assertRaisesRegex(RuntimeError, "8.4 stunt patch mismatch"):
            apply_vehicle_physics_patches(self.html.replace(self.anchor, b""))

    def test_duplicate_anchor(self):
        with self.assertRaisesRegex(RuntimeError, "8.4 stunt patch mismatch"):
            apply_vehicle_physics_patches(self.html + self.anchor)

    def test_repeated_application(self):
        with self.assertRaisesRegex(RuntimeError, "8.4 stunt patch mismatch"):
            apply_vehicle_physics_patches(apply_vehicle_physics_patches(self.html))


if __name__ == "__main__":
    unittest.main()
