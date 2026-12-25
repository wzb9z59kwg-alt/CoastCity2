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

## Owner specification 12.2 — 32-part implementation checklist (23 December 2026)
This is a condensed traceability checklist of the owner's full master prompt, not a replacement. Preserve all earlier requirements.
- 00 Identity: original Wurst City/Jannick, editable engine/hardware/resolution/FPS/map parameters based on evidence; minimal UI; 30/5 aspiration only.
- 01 Visual vision: original photorealistic city, characters, expressions, architecture, vegetation, weather, shadows, interiors and destruction; GTA VI reference only.
- 02 Rendering: investigate PBR, GI, supported ray tracing/SSR, AO/contact shadows, volumetrics, AA/upscaling, HDR/exposure/tone mapping, grading, atmosphere, DOF and motion blur; actual support required.
- 03 Materials: concrete, asphalt, brick, stone, wood, painted/stainless metal, plastic, rubber, leather, fabric, ceramic, glass, soil, grass, water; albedo/roughness/metal/normal/height/transparency, wear, dirt, cracks, UV, streaming and LOD.
- 04 Night: deep darkness, moon/weather, gradual exposure, individual dark/warm/white windows, curtains and furniture, physical 0.07 m small light effect, downward full 50-degree streetlight cone, inverse-square falloff, plausible spacing, actual wet scene reflections, six night scenarios.
- 05 Day: sunrise through night, golden/blue hours, clouds, rain, fog, storms, smooth transitions.
- 06 Architecture: residential/commercial/industrial districts, squares, parks, parking, yards, sidewalks; unique proportions, windows, entrances, roofs, balconies, gutters, pipes, lights, mailboxes, numbers, signs and imperfections.
- 07 Glass: Fresnel, transparency, supported refraction, tint/thickness, frames/seals/handles/sills, blinds and furnished shopfronts.
- 08 Interiors: apartments, kitchens, bathrooms, bedrooms, halls, stairs, storage, offices, shops and restaurants; appropriate furniture and appliances; no intersections; match exterior and lighting.
- 09 Streets: asphalt grain, markings, potholes, repairs, drains, manholes, tire marks, individual slabs, curbs/ramps, street furniture, bus stops and smooth transitions.
- 10 Nature: individual near grass blades, varied foliage, trees/branches/leaves, flowers, hedges, wind, instancing/LOD and night lighting.
- 11 Jannick: preserve identity; mass, inertia, gravity, friction, balance, acceleration, ground contact, weight transfer, jump anticipation/landing, breathing and responsive controls.
- 12 Animation: IK, supported motion matching, procedural blending, foot locking, ground adaptation, face/lip sync; no sliding or floating.
- 13 Objects/vehicles: material-specific physics, mass, impulses, detailed paint/glass/tires/interiors, suspension, steering/braking, realistic headlights.
- 14 NPC: distinct identities, faces, clothing, voices, routines, goals, relationships, bounded persistent memories, work/shop/eat/rest/weather reactions; distinguish scripted and actual AI.
- 15 Audio: natural voices, emotion, pauses, lip sync, spatial sound, material footsteps, interior acoustics and outdoor/night ambience; no unapproved costs.
- 16 Simulation: weather/time/traffic/NPC/business schedules/events/persistent changes; wet handling and occupancy-driven lights.
- 17 Water: reflection, supported refraction, waves/ripples, transparency/depth, puddles and wet interaction.
- 18 Camera: smooth perspective/FOV, exposure, AA and optional cinematic effects without compromising control.
- 19 Gameplay/UI: functional doors/furniture/drawers/vehicles/shops/NPCs/buildings; reuse interactions, no duplicate or decorative controls.
- 20 Damage: material-specific cosmetic and structural states, bounded debris, atomic visible geometry/collision/state, intact walls remain solid, persistent compact save/restore, stable buildings, performance and actual playtests.
- 21 Performance: CPU/GPU/memory, LOD/HLOD, instancing/culling/streaming, shadows, budgets; Low/Medium/High/Ultra/Cinematic, actual measurements only.
- 22 QA: compare actual gameplay screenshots, lighting, materials, animation, density, damage and collision; no unsupported quality claims.
- 23 Monitoring: owner now requests genuine screenshots every 10 minutes instead of hourly, same camera/location, timestamp/commit/settings/changes/problems/metrics; only if actual game capture and scheduling supported; otherwise report limitation.
- 24 Milestones: Jan 1 25%, Feb 1 50%, Mar 1 75%, Apr 1 100% planning only; revise honestly.
- 25 Catalogue: 10,000 distinct actionable requirements with ID/category/description/goal/result/test/acceptance/status; no filler.
- 26 QA cycle: inspect, test, launch, inspect, fix, measure, checkpoint, document.
- 27 Improve weaknesses proactively, no vanity features.
- 28 Living specification, explicit conflicts/version history, safe checkpoints, statuses NOT STARTED/ANALYZING/IN PROGRESS/IMPLEMENTED/TESTING/VERIFIED/BLOCKED; VERIFIED requires actual game.
- 29 Small iterative changes, preserve playability, no unsupported background claims.
- 30 Audit existing engine/assets/map/controller/physics/NPC/audio/UI/performance/lighting/windows/streetlights/collision/damage/save before implementation.
- 31 Unified final vision: original believable world, realistic light/physics/characters/damage and persistent state.

## Earlier-chat recovery and new-map priorities
Soundtrack-creation conversation excluded. Available earlier conversations and current source inspected, not an exhaustive audit of every chat. Existing airport code in index.html (makeAirfield, airTraffic, terminal, hangars, tower, gates, booking and flight); server.py retains cc49Layout multi-island map and airport patches. No evidence of completed new 50x50 km island. IV_GRAPHICS_PROGRESS.md documents upper floors for existing enterable buildings only, not all buildings. No actual game verification.
| ID | Category | Description / implementation goal | Expected result and test / acceptance criteria | Status |
|---|---|---|---|---|
| INF-MAP-001 | World | Organic 50x50 km island, sea-connected lakes, city districts, bridges/tunnels and streaming | Verify scale, continuous land/water, roads and collision, travel across map, memory budgets | NOT STARTED |
| INF-MAP-002 | Aviation | Restore existing airport functionality on new island, terminal, runway, tower, hangars, gates, aircraft and flight routes | Reserve land, road access, walkable terminal, runway collision, boarding/takeoff/landing and multiplayer tests | NOT STARTED |
| INF-CITY-003 | Buildings | Unique architecture, accessible distinct floors, roofs, lifts and automatic doors | Sample every building class, ensure interior/exterior consistency and no blocked access | ANALYZING |
| INF-TRANSIT-001 | Transport | Buses, harbor, stunt park, metro U1-U8 with 30 stations per island where applicable, route planning and physical escalators without teleport | Walk continuously into stations, board and ride, verify route selection and synchronized transit | ANALYZING |
| INF-CHAR-003 | Jannick | Preserve original animations/model; add missing JAS actions, gaze, blink, sweat, sauces, cartoon reactions, vehicle entry and exit, visible carried weapons | Actual multiplayer and animation test-world checks; no duplicate clips or inverted touch look | ANALYZING |
| INF-GAME-001 | Gameplay | Audit prior requests for PC/mobile controls, minimap, chat, jobs, economy, pets, vehicles, police, shared car seats, damage and saved state | Trace each request to code and actual game tests, fix missing features without regressions | ANALYZING |

## Owner clarification — continuous sidewalks, street frontage, towers and character weight
| ID | Category | Description / implementation goal | Expected result and test / acceptance criteria | Status |
|---|---|---|---|---|
| INF-CITY-004 | Sidewalks | Continuous raised pedestrian sidewalks on urban roads, curb ramps, crossings and driveway transitions; connect to building entrances | Walk along both sides and through junctions without gaps, clipping or unintended obstacles; verify pedestrian routing and accessibility | NOT STARTED |
| INF-CITY-005 | Street frontage | Align urban building facades and entrances directly along sidewalk frontage with district-specific setbacks; reserve pedestrian clearance and avoid road overlap | Sample downtown and residential blocks; entrances connect to sidewalk, no arbitrary grass gaps in dense streets, no overlapping collision | NOT STARTED |
| INF-CITY-006 | Skyline | Large distinct high-rise towers and skyscrapers in downtown, with varied heights, silhouettes, accessible floors and roof access, LOD and stable collision | Inspect skyline from street and distance; enter tower, reach upper floors and roof; verify performance and no floating geometry | NOT STARTED |
| INF-CHAR-004 | Character physics | Give Jannick and sausage NPCs consistent physical mass, inertia, acceleration, braking, gravity, friction, grounded feet and weight transfer; bounded collision response and responsive controls | Test walk/run/stop/turn/jump/land, slopes and NPC contact; no balloon motion, sliding or uncontrolled impulses; measure actual game behavior | ANALYZING |

2026-12-23: INF-CHAR-004 partial implementation 780c4abfca202cf4e5aa198d98fcbf428d859e68: normalized animation gait inertia and weight shift, six isolated JS tests passed. No actual mass, collision or renderer integration yet. Existing sidewalk navigation code cc48KeepSide and old street frontage call cc50StreetFront found; new map frontage and towers not implemented in this run. Local Chromium available but repository clone failed DNS resolution; no browser connector found, no actual screenshot. No merge/deploy requested.

| INF-ANIM-005 | Facial animation | Preserve full eyelid closure during coarse animation updates | At 100 ms sample interval blink reaches 1, returns to 0 after 240 ms, remains finite and bounded; actual eye mesh inspection required | IMPLEMENTED (logic tests only) |

2026-12-23: c48009a61228c6f75bd7ca73895bfa0b98251a5a implements eased eyelid closure, brief hold and reopening in jannick3.mjs. Five isolated JS tests pass, one reproduced old incomplete closure. Six open PR file lists inspected; no jannick3.mjs overlap, PR #19 eye_fix.py/server.py may interact semantically, integration review pending. No actual game launch or screenshot in this run; renderer integration and map work remain open.


## Owner clarification — futuristic metropolis and animated advertising
| ID | Category | Description / implementation goal | Expected result and test / acceptance criteria | Status |
|---|---|---|---|---|
| INF-CITY-007 | Skyline | Dense high-rise metropolis across the designated city region; original paired towers, twisted towers, curved glass and varied silhouettes, street frontage | Check density, unique geometry, interiors, collision, skyline and streaming in actual new map | IN PROGRESS |
| INF-CITY-008 | Advertising | Static posters and animated LED advertisements, original fictional brands and video-like motion; synchronized time, distance-based update budgets | Screens animate and change campaigns; static posters remain static; verify visibility and performance | IN PROGRESS |
| INF-LIGHT-002 | Night | Colored emissive advertising with localized light on nearby pedestrians, roads and buildings; wet reflections, preserve dark mountain areas and unlit windows | Compare same street day/night/rain, verify actual local illumination and reflection rather than global tint | IN PROGRESS |

2026-12-23: 57c132d4e183dbc737bd8eacd17ce341b41c87fa adds infinity-skyline.mjs, renderer-independent tower rings/facade geometry, paired towers, looping billboard color/phase and localized light parameters. Nine isolated logic checks passed. Not connected to map, renderer, collision, actual video textures or lighting; no gameplay screenshot. Owner's annotated V5 zoning: Mount Theo northwest, industry north, military northeast, mountain belt separating metropolis in south/center, airport in city. Prototype summit 2400 m provisional; preserve owner's marked summit position. Prototype images are not evidence of main game integration.

## Owner night reference — illuminated metropolis (23 December 2026)
Owner supplied a night photograph of the Petronas Towers surrounded by a dense illuminated skyline as the visual target, not a game screenshot or asset to copy. Combine independent window occupancy, warm/cool interior lights, colored architectural facade bands, illuminated tower crowns and skybridges, LED advertisements, static lit posters, decorative string lights, storefronts, streetlights and vehicle lights. Preserve a dark sky and dark unlit areas; no blanket ambient brightening or uniform neon wash. Local colored illumination, distance attenuation, restrained bloom, exposure and wet-surface reflections must be tested from street and skyline viewpoints. Decorative lights use bounded budgets and LOD; no rapid flashing. Extend INF-LIGHT-002 and INF-CITY-007/008. Status: specified, renderer integration and actual visual verification outstanding.

## Owner revision — V8
Remove the metro U1–U8 from the new map and active development scope; supersedes earlier metro requirements. Preserve unrelated transit. Move the stunt park to a separate offshore island, with road bridge access; reuse the former mainland site for dense urban infill. Preserve main island zoning and Mount Theo. Implementation and game verification pending.


## Owner revision — intro as loading screen
2026-12-24: Play the owner-supplied intro video on every game startup, not only the first visit. Load the initial playable world, essential assets and selected multiplayer connection in parallel. Do not equate elapsed video time with actual readiness. If the video ends before readiness, display genuine loading status; allow skip once ready, then fade into the game. Handle missing media, autoplay restrictions, failed loading and offline mode without trapping the player. Preserve existing startup controls and avoid loading all 50x50 km at once. The supplied video is not yet a repository asset; confirm publication rights before distribution. No upload of the video, deployment or game verification in this change.


## Owner revision — view-dependent rendering and sector streaming
2026-12-24: For the 22-sector V8 world, use camera-frustum culling with conservative geometry bounds, distance-based LOD and asynchronous sector streaming. Render only potentially visible objects, including a safety margin for rapid camera rotation; keep nearby collision, navigation, NPC/vehicle state and multiplayer simulation independent of view direction. Retain objects required for visible shadows/reflections even if off-camera. Keep distant skyline/terrain proxies; prioritize streaming ahead of camera and movement, with speed-dependent lookahead, hysteresis, bounded memory and stable IDs. Avoid blank terrain, road seams, missing collision, visible pop-in and synchronous loading stalls. Startup video gates entry on initial playable area readiness, not loading all 22 sectors. Test fast 180/360-degree turns, reverse driving, high-speed flight, sector boundaries, offscreen interactions, shadows/reflections and iPad frame time/memory. Existing index.html render() uses distance thresholds for chunks/detailChunks/cars/people; no explicit camera-frustum test found in that file. New sector integration and runtime tests pending. No claim of GTA internal implementation or measured performance.


2026-12-24: INF-CITY-008 billboard loop fix 35946ec3c5cf2fcd180a2c515e0a1d1a1d586fbf. Corrected final scene color interpolation to target the first scene rather than an unused fourth palette. 20 isolated JS checks across five seeds passed (three transition boundaries and static behavior per seed); old loop reproduced a maximum RGB channel jump of approximately 0.9 for seed 0. Six open PR file lists checked, no skyline module overlap. Renderer integration, original 22-sector geometry recovery, actual gameplay and screenshot remain outstanding. No VERIFIED status, merge or deploy.


2026-12-25: fcb082cf6421d5c8d1510c8c576d2219d1425db1 guards decorative string-light endpoints and arithmetic overflow. Seven isolated JavaScript source logic checks passed; no actual game or browser test. Six open PR file lists checked. Renderer and map integration pending.


2026-12-25: 376583bc16f3a745b9e548a3826dde758f62648e fixes recovery sweat wiping while airborne in jannick3.mjs. Isolated source logic test reproduced premature wipe and confirmed zero wipe in air, initiation on landing, and countdown on next frame. Six open PR file lists checked, no direct overlap; semantic integration pending. IMPLEMENTED, not VERIFIED. No game launch, screenshot or map changes in this run.


2026-12-25: 914c5f9c075ba7370ac084320b3376a23efb0b25 normalizes skyline crown accent RGB to three bounded channels, preventing null accent crashes. Six isolated JS checks passed; original null crash reproduced. 6 open PR file lists checked, no direct overlap. IMPLEMENTED in standalone module, renderer integration and game screenshot pending.
