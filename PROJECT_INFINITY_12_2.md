# WURST CITY — Project Infinity 12.2
Date: 2026-12-23. Working roadmap supplement to the owner's full 32-part specification (Parts 00–31). It does not replace existing Mega-Update requirements. Preserve original Jannick identity, existing assets, gameplay and controls. GTA VI is a visual reference only; no copied assets. Work on mega-update-jannick3 only; no merge/deploy or costs without permission.

## Initial code audit
- Custom browser WebGL renderer with embedded GLSL in index.html and Python server assembly (server.py); actual target FPS/device measurements pending.
- hyperrealism_materials.py: existing procedural microfacet, roughness, normal detail, facade aging, approximate sky/ground reflections, glazing/occupancy shader and compatibility fallback. Not full scene reflections or ray tracing.
- server.py calls material patch during assembly. Actual active shader path and Safari results still need verification.
- IV_GRAPHICS_PROGRESS.md records partial interiors/upper floors, roads, water and metro work, with visual testing gaps.
- jannick3.mjs and jas-events.mjs contain character state and social animation logic; integration and visual testing remain separate.
- Existing historical street furniture and vehicle destruction code found; architecture damage and geometry/collision synchronization not yet audited comprehensively.

## Prioritized requirement seeds (not the completed 10,000-entry catalogue)
| ID | Category | Description / implementation goal | Expected result and test / acceptance criteria | Status |
|---|---|---|---|---|
| INF-NIGHT-001 | Windows | Improve existing per-pane occupancy and brightness | At midnight unoccupied interiors remain dark; occupied warm/white panes vary; check close/far, both assembled variants, no fallback | IMPLEMENTED (source only) |
| INF-NIGHT-002 | Night | Audit ambient floors, light pools, exposure and sky | Dark outside lit areas; no daytime blue filter; compare midnight, clear/cloudy/rain/fog/moon scenarios with fixed camera | ANALYZING |
| INF-NIGHT-003 | Windows | Calibrate 0.07 m physical light-effect detail after verifying world units; not whole window | Measure in world space, inspect multiple distances and facade interaction; no giant halo | NOT STARTED |
| INF-NIGHT-004 | Streetlights | Configure full cone 50 degrees (half angle 25 degrees), downward, smooth edge and inverse-square attenuation | Verify beam geometry and dark gaps at believable placement; test wet/dry streets | NOT STARTED |
| INF-RENDER-001 | Rendering | Audit supported PBR/lighting, shadows, HDR, AO, AA, fog, exposure, reflection and post effects; budget WebGL features | Assembled shader compiles; original fallback remains; report actual hardware and measured frame times | ANALYZING |
| INF-MAT-001 | Materials | Improve concrete, asphalt, brick, stone, wood, metals, plastic, rubber, leather, fabric, ceramic, glass, soil, grass, water | Material-specific close detail, UV/scale, weathering and LOD; test dry/wet and day/night | ANALYZING |
| INF-CITY-001 | Architecture/interiors | Preserve and diversify buildings, facade details, real glass, furnishings, floor layouts and access | Inspect different districts and accessible rooms, no intersecting furniture, no duplicate controls | ANALYZING |
| INF-CITY-002 | Roads/nature | Curbs, slabs, markings, drainage, street props; instanced nearby grass and trees with wind | Inspect streets and parks at several distances; record performance | ANALYZING |
| INF-CHAR-001 | Jannick/animation | Preserve original model and clips; improve mass, momentum, contact, landing, IK/foot locking, blend, expressions and lip sync as supported | Test walking/running/turning/jumping and existing JAS actions; no sliding/floating or input lag | ANALYZING |
| INF-VEH-001 | Vehicles/objects | Mass, collision, friction, suspension, steering, realistic lighting and materials | Verify road handling, wet grip, braking and lights; no regression | ANALYZING |
| INF-NPC-001 | NPC/voice | Distinct appearance, identity, routines, goals, bounded memory, local speech where available; distinguish scripted behavior from actual AI | Verify routines day/night and persistent relevant interactions; spatial voice and lip sync, no unapproved costs | ANALYZING |
| INF-WORLD-001 | Simulation/audio | Coordinate weather, traffic, businesses, hours, NPC schedules, window occupancy, water and spatial sounds | Test weather/time transitions and world consistency including multiplayer | ANALYZING |
| INF-DMG-001 | Damage | Audit existing damage before adding bounded material-specific cosmetic and structural states, debris budgets | Test different materials and repeated changes, preserve intact structures | ANALYZING |
| INF-DMG-002 | Collision | Update visible and collision geometry together for genuinely removed sections; retain intact walls; atomic state updates | Test traversable openings and blocked intact walls, no invisible gaps, stable physics | NOT STARTED |
| INF-DMG-003 | Persistence | Store compact stable object IDs and damage state, validate restore, preserve unchanged objects | Save/reload, invalid data, repeated changes and multiplayer consistency | NOT STARTED |
| INF-PERF-001 | Performance/UI/camera | Low/Medium/High/Ultra/Cinematic, LOD/instancing/culling/budgets; smooth camera and minimal existing UI | Measure target-device CPU/GPU/frame time/memory and playability; no invented metrics | NOT STARTED |
| INF-QA-001 | Testing | Run code tests, actual assembled game and repeatable screenshot comparison at fixed location/camera when accessible | Record timestamp, commit, settings, screenshots, defects, measured performance; VERIFIED only after actual game test | NOT STARTED |
| INF-MGMT-001 | Management | Incrementally build 10,000 distinct meaningful requirements with ID/category/description/goal/result/test/acceptance/status; no filler | Check uniqueness, traceability and completeness; track version history and stable checkpoints | NOT STARTED |

## Milestones (planning only)
2027-01-01: 25%; 2027-02-01: 50%; 2027-03-01: 75%; 2027-04-01: 100%. No percentage asserted until an agreed measurable catalogue and verification evidence exist. Replan if feasibility requires; AAA photorealism not guaranteed on browser/iPad. Keep stability first.

## Changelog
2026-12-23: window occupancy fix commit 178d85b84c0ab997e3954ba8ab1bd29de03de604. Previous thresholds reached full occupancy for all seeds at midnight. New stable eligibility leaves seed >=0.72 dark and varies warm-white/yellow occupied brightness. Numeric checks: 101,101 seed/night pairs, monotonic/bounded, 720 occupied and 281 dark seeds at full night in grid. Not a GLSL compile or visual test; final scene may still be brightened by existing global night fill. No claim of 7 cm light effect, 50 degree lamps, or game verification.

2026-12-23: JAS exclusive partner reservation, commit f042d3c8be06cd36e606b9ae3256a6104574bc44. Seven isolated JavaScript logic tests passed (two reproduced failures before fix); no actual game or browser test. Six open PR file lists checked, no jas-events.mjs overlap. Existing window fix unchanged.

| ID | Category | Description / implementation goal | Expected result and test / acceptance criteria | Status |
|---|---|---|---|---|
| INF-CHAR-002 | Multiplayer animation | Reserve both partners during a hug; prevent concurrent conflicting clips | Three nearby players: at most one hug per player; active pair blocks new partner; independent pairs still work; verify in actual multiplayer game | IMPLEMENTED (logic tests only) |

| INF-PERF-002 | Multiplayer | Avoid allocating transient JAS pair histories for players without mutual visibility | 30 separated players: zero pair allocations per tick instead of 435; preserve first sight, 120-second reunion, expiry and exclusive hugs; measure real multiplayer frame times separately | IMPLEMENTED (logic tests only) |

2026-12-23: JAS unseen-pair allocation fix e5888f466bef129e7e1b41743585b82a02bb1aef. Nine isolated JavaScript tests passed; one reproduced allocation regression before fix. Pair iteration remains quadratic; no measured FPS claim. Six open PR file lists checked, no JAS file overlap. No game launch, screenshot or browser test performed. Existing window fix unchanged.
