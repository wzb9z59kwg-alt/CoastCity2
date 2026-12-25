"""Regression coverage for the five extracted legacy stages."""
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

PRIOR = (apply_iv_bootstrap, apply_island_patches, apply_vehicle_physics_patches, apply_network_interpolation_patches, apply_terrain_patches, apply_lobby_patches,)
STAGES = (
    (apply_adaptive_motion_patches, "setInterval(()=>onlineTick(performance.now()),85);".encode("utf-8"), "Coast City OneWorld 8.8 – 3D-Open-World-Spiel".encode("utf-8")),
    (apply_shared_damage_patches, "o.x+=nx*.24;o.z+=nz*.24;updatePropCell(o);".encode("utf-8"), "Coast City OneWorld 8.9 – 3D-Open-World-Spiel".encode("utf-8")),
    (apply_vehicle_seat_patches, "mpApplyCars=function(list,region){if(p2pHost||region!==regionIndex||!Array.isArray(list))return;mpRegion=region;let old=new Map(cars.filter(c=>c.mpId).map(c=>[c.mpId,c])),next=[];for(let d of list.slice(0,160)){if(!mpValidCar(d))continue;let c=old.get(d.id)||makeCar(d.x,d.z,d.a);c.mpId=d.id;c.mpDriver=d.driver||0;if(!(c===car&&!mpPassenger&&c.mpDriver===onlineSession.slot)){Object.assign(c,{airY:d.airY||0,airPitch:d.airPitch||0,airRoll:d.airRoll||0,x:d.x,z:d.z,a:d.a,v:d.v,kind:d.kind?1:0,t:d.t,damage:d.damage||0,panelDamage:d.panels||[0,0,0,0],mode:'remote'});}next.push(c);}if(car&&!next.includes(car))mpDropSeat();cars=next;};".encode("utf-8"), "Coast City OneWorld 9.0 – 3D-Open-World-Spiel".encode("utf-8")),
    (apply_shared_pedestrian_patches, "if(p.hp<=0)return false;p.hp=Math.max(0,p.hp-amount);".encode("utf-8"), "Coast City OneWorld 9.1 – 3D-Open-World-Spiel".encode("utf-8")),
    (apply_graphics_default_patches, "id=\"quality\">GRAFIK: AUTO".encode("utf-8"), "Coast City OneWorld 9.2 – 3D-Open-World-Spiel".encode("utf-8")),
)


class BatchPatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        html = Path(__file__).with_name("index.html").read_bytes()
        for stage in PRIOR:
            html = stage(html)
        cls.html = html

    def test_pipeline_and_strict_anchors(self):
        html = self.html
        for stage, anchor, title in STAGES:
            with self.subTest(stage=stage.__name__):
                result = stage(html)
                self.assertIn(title, result)
                with self.assertRaises(RuntimeError):
                    stage(html.replace(anchor, b""))
                with self.assertRaises(RuntimeError):
                    stage(html + anchor)
                with self.assertRaises(RuntimeError):
                    stage(result)
                html = result

    def test_controller_frame_survives(self):
        html = self.html
        for stage, _, _ in STAGES:
            html = stage(html)
        self.assertEqual(html.count(b"cc91Tick(dt);wcPadTick(dt);dotUpdate(now);"), 1)


if __name__ == "__main__":
    unittest.main()
