# Photographic street materials
The classic map retains its existing road graph, buildings, collisions, live traffic,
NPCs and save format. The material pass replaces procedural-only asphalt, masonry,
concrete and base grass detail with four photographic PBR texture sets:
- [Asphalt 02](https://polyhaven.com/a/asphalt_02)
- [Concrete Wall 008](https://polyhaven.com/a/concrete_wall_008)
- [Brick Wall 02](https://polyhaven.com/a/brick_wall_02)
- [Leafy Grass](https://polyhaven.com/a/leafy_grass)

All source assets are from Poly Haven under [CC0](https://polyhaven.com/license).
Original 1K diffuse, OpenGL normal and roughness maps were repacked into two
2048×2048 JPEG atlases with wrapped gutters; the second stores normal X/Y and
roughness in RGB. The game loads both from its own server (including offline
localhost), uses the existing two sampler slots, and falls back to procedural
materials if unsupported; no third-party runtime requests. Photographic normals
and roughness feed the existing urban BRDF. Window shading keeps glass near-black in daytime and illuminates selected windows
in the original five-color palette at night. Cars and general signage are unchanged.
