# Wurst City visual-only source gear, first batch

**Poly Haven**, CC0 public-domain game art: https://polyhaven.com/license

- Service Pistol: https://polyhaven.com/a/service_pistol — exterior visual mesh for the existing pistol art slot.
- Bolt-action source game prop: https://polyhaven.com/a/bolt_action_rifle_7_62 — generic long-equipment visual replacement only, not a claim that the source is the precise inventory carbine.
- Stick Grenade: https://polyhaven.com/a/stick_grenade — generic thrown-item visual only.

The exporter makes a small, baked exterior-only visual adaptation of each source, with sampled source diffuse colors, into the previous in-game prop's existing animation-space envelope. Detached accessories, ammunition, and articulated or internal components are omitted. No real-world dimensions, functional models, or weapon behavior are supplied; the existing fictional game's animation, damage calculation, interactions, and controls remain untouched. MP and C4 have not been replaced by this batch because a suitable matching source was not verified. Old display meshes remain available as fallback when the new assets are unavailable, distant, or lower graphics quality.

Files: wc_refprop_pistol.bin.gz, wc_refprop_long.bin.gz, wc_refprop_throw.bin.gz; result geometry counts and compressed asset hashes in asset_report.json. Actual source-derived rendering previews were generated from the adapted game surface data, not illustrative image generation. Tests validate actual game Mesh buffer assembly, source selection, low-quality fallback, and generated main/peaceful JavaScript syntax. No live FPS or gameplay claim.
