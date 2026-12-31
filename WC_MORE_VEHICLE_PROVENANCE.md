# Additional source vehicle art
The approved black-car and two-door-sedan appearance comes from the same Mint CC0 catalog used for the test-district reference; these are the actual public-source meshes, not a reconstruction of the screenshot.

All six catalog models are distributed under CC0 (verified at each source page).
- https://mint.gg/free-3d-models/black-car
- https://mint.gg/free-3d-models/two-door-sedan
- https://mint.gg/free-3d-models/bronze-luxury-sedan
- https://mint.gg/free-3d-models/yellow-sports-car
- https://mint.gg/free-3d-models/track-only-hypercar
- https://mint.gg/free-3d-models/minivan

Consult the exact asset/source hashes in asset_report.json. Geometry retains source vertices and surface detail via LOD clustering. Original texture diffuse samples are baked into per-vertex RGB; paint surfaces are neutralized for the existing car paint tint. Glass is split into four transparent surface groups. Independent wheel groups are normalized to existing steering/suspension positions; interior is the existing Wurst City cabin, not the source interior. Generic sports and luxury body types, not licensed branded vehicle assets. No changes to physics, damage, ownership, or network interactions. Near and mid LOD are lazy-loaded, damage/entry/far fallback kept. No truck or bus gameplay type is added: existing physics only supports car/SUV envelopes, therefore a minivan is the passenger transport option, not a bus simulation.
