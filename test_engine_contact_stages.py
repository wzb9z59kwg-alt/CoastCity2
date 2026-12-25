"""Sequential regression tests for WC-0001.017 through .021."""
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
from engine_quick_settings import apply_quick_settings_patches
from engine_surface_hits import apply_surface_hit_patches
from engine_visible_car_damage import apply_visible_car_damage_patches
from engine_collision_escape import apply_collision_escape_patches
from engine_shore_recovery import apply_shore_recovery_patches


class EngineContactStageTests(unittest.TestCase):
    def setUp(self):
        self.html = Path(__file__).with_name("index.html").read_bytes()

    def test_engine_quick_settings(self):
        html = self.html
        for stage in (apply_iv_bootstrap, apply_island_patches, apply_vehicle_physics_patches, apply_network_interpolation_patches, apply_terrain_patches, apply_lobby_patches, apply_adaptive_motion_patches, apply_shared_damage_patches, apply_vehicle_seat_patches, apply_shared_pedestrian_patches, apply_graphics_default_patches, apply_countryside_patches, apply_swimming_patches, apply_ocean_patches, apply_radial_equipment_patches, apply_vehicle_effect_patches):
            html = stage(html)
        anchor = "function add(label,id,fn){const source=id?el(id):null;if(id&&!source)return;const b=document.createElement('button');b.type='button';b.textContent=label||source.textContent.trim();b.onclick=()=>{close();if(fn)fn();else source.click();};list.append(b);}".encode("utf-8")
        marker = "const originalActive=active;active=function(){return (menu.hidden||menuAction)&&originalActive();};".encode("utf-8")
        self.assertIn(marker, apply_quick_settings_patches(html))
        with self.assertRaises(RuntimeError):
            apply_quick_settings_patches(html.replace(anchor, b"", 1))
        with self.assertRaises(RuntimeError):
            apply_quick_settings_patches(html + anchor)

    def test_engine_surface_hits(self):
        html = self.html
        for stage in (apply_iv_bootstrap, apply_island_patches, apply_vehicle_physics_patches, apply_network_interpolation_patches, apply_terrain_patches, apply_lobby_patches, apply_adaptive_motion_patches, apply_shared_damage_patches, apply_vehicle_seat_patches, apply_shared_pedestrian_patches, apply_graphics_default_patches, apply_countryside_patches, apply_swimming_patches, apply_ocean_patches, apply_radial_equipment_patches, apply_vehicle_effect_patches, apply_quick_settings_patches):
            html = stage(html)
        anchor = "return {body:b.upload(),door:door.upload()};}return b.upload();}".encode("utf-8")
        marker = "return {body:b.upload(),door:door.upload()};}const model=b.upload();model.cc99Vertices=new Float32Array(b.v);return model;}".encode("utf-8")
        self.assertIn(marker, apply_surface_hit_patches(html))
        with self.assertRaises(RuntimeError):
            apply_surface_hit_patches(html.replace(anchor, b"", 1))
        with self.assertRaises(RuntimeError):
            apply_surface_hit_patches(html + anchor)

    def test_engine_visible_car_damage(self):
        html = self.html
        for stage in (apply_iv_bootstrap, apply_island_patches, apply_vehicle_physics_patches, apply_network_interpolation_patches, apply_terrain_patches, apply_lobby_patches, apply_adaptive_motion_patches, apply_shared_damage_patches, apply_vehicle_seat_patches, apply_shared_pedestrian_patches, apply_graphics_default_patches, apply_countryside_patches, apply_swimming_patches, apply_ocean_patches, apply_radial_equipment_patches, apply_vehicle_effect_patches, apply_quick_settings_patches, apply_surface_hit_patches):
            html = stage(html)
        anchor = "b.quad(A,B,F,E,[.13,.19,.24],4);b.quad(C,D,I,G,[.13,.19,.24],4);b.quad(D,A,E,I,[.13,.19,.24],4);".encode("utf-8")
        marker = "b.quad(A,B,F,E,[.13,.19,.24],4.01);b.quad(C,D,I,G,[.13,.19,.24],4.02);b.quad(D,A,E,I,[.13,.19,.24],4.03);".encode("utf-8")
        self.assertIn(marker, apply_visible_car_damage_patches(html))
        with self.assertRaises(RuntimeError):
            apply_visible_car_damage_patches(html.replace(anchor, b"", 1))
        with self.assertRaises(RuntimeError):
            apply_visible_car_damage_patches(html + anchor)

    def test_engine_collision_escape(self):
        html = self.html
        for stage in (apply_iv_bootstrap, apply_island_patches, apply_vehicle_physics_patches, apply_network_interpolation_patches, apply_terrain_patches, apply_lobby_patches, apply_adaptive_motion_patches, apply_shared_damage_patches, apply_vehicle_seat_patches, apply_shared_pedestrian_patches, apply_graphics_default_patches, apply_countryside_patches, apply_swimming_patches, apply_ocean_patches, apply_radial_equipment_patches, apply_vehicle_effect_patches, apply_quick_settings_patches, apply_surface_hit_patches, apply_visible_car_damage_patches):
            html = stage(html)
        anchor = "wall=blocks.find(o=>overlaps(test,o)),other=cars.find(o=>o!==c&&overlaps(test,o));".encode("utf-8")
        marker = "wall=blocks.find(o=>(o.h??1)>.18&&cc101Blocks(c,test,o,impact)),other=cars.find(o=>o!==c&&cc101Blocks(c,test,o,impact));".encode("utf-8")
        self.assertIn(marker, apply_collision_escape_patches(html))
        with self.assertRaises(RuntimeError):
            apply_collision_escape_patches(html.replace(anchor, b"", 1))
        with self.assertRaises(RuntimeError):
            apply_collision_escape_patches(html + anchor)

    def test_engine_shore_recovery(self):
        html = self.html
        for stage in (apply_iv_bootstrap, apply_island_patches, apply_vehicle_physics_patches, apply_network_interpolation_patches, apply_terrain_patches, apply_lobby_patches, apply_adaptive_motion_patches, apply_shared_damage_patches, apply_vehicle_seat_patches, apply_shared_pedestrian_patches, apply_graphics_default_patches, apply_countryside_patches, apply_swimming_patches, apply_ocean_patches, apply_radial_equipment_patches, apply_vehicle_effect_patches, apply_quick_settings_patches, apply_surface_hit_patches, apply_visible_car_damage_patches, apply_collision_escape_patches):
            html = stage(html)
        anchor = "!cc93Land(x,z)||wall||other".encode("utf-8")
        marker = "!cc102Bounds(c,x,z)||wall||other".encode("utf-8")
        self.assertIn(marker, apply_shore_recovery_patches(html))
        with self.assertRaises(RuntimeError):
            apply_shore_recovery_patches(html.replace(anchor, b"", 1))
        with self.assertRaises(RuntimeError):
            apply_shore_recovery_patches(html + anchor)


if __name__ == '__main__':
    unittest.main()
