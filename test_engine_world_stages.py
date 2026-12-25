"""Sequential regression tests for WC-0001.012 through .016."""
import unittest
from pathlib import Path
from engine_iv_bootstrap import apply_iv_bootstrap
from engine_island_patches import apply_island_patches
from engine_vehicle_physics import apply_vehicle_physics_patches
from engine_network_interpolation import apply_network_interpolation_patches
from engine_terrain_patches import apply_terrain_patches
from engine_lobby_patches import apply_lobby_patches
from engine_adaptive_motion import apply_adaptive_motion_patches
from engine_shared_damage import apply_shared_damage_patches
from engine_vehicle_seats import apply_vehicle_seat_patches
from engine_shared_pedestrians import apply_shared_pedestrian_patches
from engine_graphics_defaults import apply_graphics_default_patches
from engine_countryside import apply_countryside_patches
from engine_swimming import apply_swimming_patches
from engine_ocean import apply_ocean_patches
from engine_radial_equipment import apply_radial_equipment_patches
from engine_vehicle_effects import apply_vehicle_effect_patches


class EngineStageTests(unittest.TestCase):
    def setUp(self):
        self.html = Path(__file__).with_name("index.html").read_bytes()

    def test_engine_countryside(self):
        html = self.html
        for stage in (apply_iv_bootstrap, apply_island_patches, apply_vehicle_physics_patches, apply_network_interpolation_patches, apply_terrain_patches, apply_lobby_patches, apply_adaptive_motion_patches, apply_shared_damage_patches, apply_vehicle_seat_patches, apply_shared_pedestrian_patches, apply_graphics_default_patches):
            html = stage(html)
        anchor = "const MAPSPAN=1000, MAPCENTER=-125;".encode("utf-8")
        marker = "const MAPSPAN=3500, MAPCENTER=-800;const cc33Map={zoom:1,x:0,z:0};".encode("utf-8")
        self.assertIn(marker, apply_countryside_patches(html))
        with self.assertRaises(RuntimeError):
            apply_countryside_patches(html.replace(anchor, b"", 1))
        with self.assertRaises(RuntimeError):
            apply_countryside_patches(html + anchor)

    def test_engine_swimming(self):
        html = self.html
        for stage in (apply_iv_bootstrap, apply_island_patches, apply_vehicle_physics_patches, apply_network_interpolation_patches, apply_terrain_patches, apply_lobby_patches, apply_adaptive_motion_patches, apply_shared_damage_patches, apply_vehicle_seat_patches, apply_shared_pedestrian_patches, apply_graphics_default_patches, apply_countryside_patches):
            html = stage(html)
        anchor = "if(clearWalk(p.x+dx,p.z))p.x+=dx;if(clearWalk(p.x,p.z+dz))p.z+=dz".encode("utf-8")
        marker = "if(cc94Walkable(p,p.x+dx,p.z))p.x+=dx;if(cc94Walkable(p,p.x,p.z+dz))p.z+=dz".encode("utf-8")
        self.assertIn(marker, apply_swimming_patches(html))
        with self.assertRaises(RuntimeError):
            apply_swimming_patches(html.replace(anchor, b"", 1))
        with self.assertRaises(RuntimeError):
            apply_swimming_patches(html + anchor)

    def test_engine_ocean(self):
        html = self.html
        for stage in (apply_iv_bootstrap, apply_island_patches, apply_vehicle_physics_patches, apply_network_interpolation_patches, apply_terrain_patches, apply_lobby_patches, apply_adaptive_motion_patches, apply_shared_damage_patches, apply_vehicle_seat_patches, apply_shared_pedestrian_patches, apply_graphics_default_patches, apply_countryside_patches, apply_swimming_patches):
            html = stage(html)
        anchor = "now-c.cc93WreckAt>1800".encode("utf-8")
        marker = "now-c.cc93WreckAt>(c.cc93Wet?5000:1800)".encode("utf-8")
        self.assertIn(marker, apply_ocean_patches(html))
        with self.assertRaises(RuntimeError):
            apply_ocean_patches(html.replace(anchor, b"", 1))
        with self.assertRaises(RuntimeError):
            apply_ocean_patches(html + anchor)

    def test_engine_radial_equipment(self):
        html = self.html
        for stage in (apply_iv_bootstrap, apply_island_patches, apply_vehicle_physics_patches, apply_network_interpolation_patches, apply_terrain_patches, apply_lobby_patches, apply_adaptive_motion_patches, apply_shared_damage_patches, apply_vehicle_seat_patches, apply_shared_pedestrian_patches, apply_graphics_default_patches, apply_countryside_patches, apply_swimming_patches, apply_ocean_patches):
            html = stage(html)
        anchor = "requestAnimationFrame(frame);\n</script>".encode("utf-8")
        marker = "Coast City OneWorld 9.6 \u2013 3D-Open-World-Spiel".encode("utf-8")
        self.assertIn(marker, apply_radial_equipment_patches(html))
        with self.assertRaises(RuntimeError):
            apply_radial_equipment_patches(html.replace(anchor, b"", 1))
        with self.assertRaises(RuntimeError):
            apply_radial_equipment_patches(html + anchor)

    def test_engine_vehicle_effects(self):
        html = self.html
        for stage in (apply_iv_bootstrap, apply_island_patches, apply_vehicle_physics_patches, apply_network_interpolation_patches, apply_terrain_patches, apply_lobby_patches, apply_adaptive_motion_patches, apply_shared_damage_patches, apply_vehicle_seat_patches, apply_shared_pedestrian_patches, apply_graphics_default_patches, apply_countryside_patches, apply_swimming_patches, apply_ocean_patches, apply_radial_equipment_patches):
            html = stage(html)
        anchor = "c.cc94Launched=true;cc93Start(c);cc93Finish(c);".encode("utf-8")
        marker = "c.cc94Launched=true;cc97FlightInit(c,g);cc93Start(c);cc93Finish(c);".encode("utf-8")
        self.assertIn(marker, apply_vehicle_effect_patches(html))
        with self.assertRaises(RuntimeError):
            apply_vehicle_effect_patches(html.replace(anchor, b"", 1))
        with self.assertRaises(RuntimeError):
            apply_vehicle_effect_patches(html + anchor)


if __name__ == '__main__':
    unittest.main()
