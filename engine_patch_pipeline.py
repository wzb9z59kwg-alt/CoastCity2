"""Ordered compatibility patch pipeline for the initial engine stages."""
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
from engine_aim_gate import apply_aim_gate_patches
from engine_classic_features import apply_classic_feature_patches


PATCH_STAGES = (
    ("engine_iv_bootstrap", apply_iv_bootstrap),
    ("engine_island_patches", apply_island_patches),
    ("engine_vehicle_physics", apply_vehicle_physics_patches),
    ("engine_network_interpolation", apply_network_interpolation_patches),
    ("engine_terrain_patches", apply_terrain_patches),
    ("engine_lobby_patches", apply_lobby_patches),
    ("engine_adaptive_motion", apply_adaptive_motion_patches),
    ("engine_shared_damage", apply_shared_damage_patches),
    ("engine_vehicle_seats", apply_vehicle_seat_patches),
    ("engine_shared_pedestrians", apply_shared_pedestrian_patches),
    ("engine_graphics_defaults", apply_graphics_default_patches),
    ("engine_countryside", apply_countryside_patches),
    ("engine_swimming", apply_swimming_patches),
    ("engine_ocean", apply_ocean_patches),
    ("engine_radial_equipment", apply_radial_equipment_patches),
    ("engine_vehicle_effects", apply_vehicle_effect_patches),
    ("engine_quick_settings", apply_quick_settings_patches),
    ("engine_surface_hits", apply_surface_hit_patches),
    ("engine_visible_car_damage", apply_visible_car_damage_patches),
    ("engine_collision_escape", apply_collision_escape_patches),
    ("engine_shore_recovery", apply_shore_recovery_patches),
    ("engine_aim_gate", apply_aim_gate_patches),
    ("engine_classic_features", apply_classic_feature_patches),
)


class EnginePatchError(RuntimeError):
    """A compatibility stage failed before the server could start."""


def apply_engine_patches(html: bytes, stages=PATCH_STAGES) -> bytes:
    """Apply stages in order; name the failing stage and preserve its cause."""
    if not isinstance(html, bytes):
        raise TypeError("engine input must be bytes")
    for name, stage in stages:
        try:
            result = stage(html)
            if not isinstance(result, bytes):
                raise TypeError("stage did not return bytes")
        except Exception as exc:
            raise EnginePatchError(f"{name}: {exc}") from exc
        html = result
    return html


if __name__ == "__main__":
    original = Path(__file__).with_name("index.html").read_bytes()
    result = apply_engine_patches(original)
    print(f"Engine preflight: {len(PATCH_STAGES)} stages passed; {len(result)} bytes")
