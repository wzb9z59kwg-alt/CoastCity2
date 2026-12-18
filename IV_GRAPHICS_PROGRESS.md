# IV graphics progress

## 2026-12-14 — Day 1
Facade weathering commit 9a609e9c6f5d669203133e6747adb345f9a3a79a (reviewed); browser validation pending.

## 2026-12-15 — Day 2
- Asphalt resurfacing: broad world-space tonal variation, rain-dependent darkening, distance fade (22–85 m), upward-facing exterior road material only. No geometry changes.
- Commit: 912c88befa20e3ec1b60c05265ff4059514c2d38.
- 23,331 CPU numerical checks for multiplier bounds and fade; source insertion checked for isolation. Not a GLSL compile or browser test.
- Pending: generated HTML startup, WebGL 1/2 shader compilation, visual iPad/Safari test and FPS measurements. No deployment triggered; automatic deployment settings not verified.


## 2026-12-15 — IV regression hotfix
- Commit `67b9f2e9d929c9edef6f1c3937d60ab5a1eee451`: replay existing intro once per mode per page, including saved games; retain the camera path. Reduce shore clipping margin with center-classified boundary tiles. Walk into the metro entrance without a button, add step markings, correct touch look direction, use imported avatar draw path, prevent immediate reentry after exit.
- Tests: extracted intro, metro and ocean JavaScript parse successfully; simulated walking on up/down escalators; five synthetic shoreline checks pass. Verified committed source markers.
- Not tested: assembled Python server, actual Safari/WebGL rendering, multiplayer, station entry/exit in live world and intro playback. Station remains a separate rendered space, not a continuous terrain cutout. Render automatic deployment is off; no deployment triggered.


## 2026-12-16 — Street cleanup activity
- Commit `35721115e9d515380d3363574bc4360546bd7597`: existing street-cleanup job displays remaining litter within 65 m and collects current target on foot within 1.35 m, with progress notice. Existing rewards, GPS and eligibility retained. Reviewed recent pedestrian-routine and exit fixes; left them intact.
- Tests: both replacement JavaScript functions parse; four mocked pickup cases pass (near, vehicle, distant, ineligible). No assembled-server or Safari/WebGL test; final patch anchors not verified in assembled HTML. No deployment requested. Remaining: actual playtest, richer NPC routines and activities.


## 2026-12-17 — facade glazing
- Commit `1422fe6a4f8edf6c7a0c85dd9a8c674a2b4dc7fb`: directional sky/ground approximation in existing facade windows, Fresnel reflection, stable per-window warm dusk lighting and distance-faded blind shading. No additional textures or draw calls. Both game HTML variants patched; latest coastal water and police commits retained.
- Tests: unique original index.html anchor, 10,201 numerical checks of Fresnel blend and night factor ranges, distance fade endpoint, committed source marker verified. No assembled-server, GLSL compiler, visual Safari or FPS test available in this run. Reflections approximate environment, not actual nearby buildings. No deployment triggered.


## 2026-12-17 — Vehicle clearcoat
- Commit `7ea255af4ca957868c3f54da2b8f7f066b6d01e7`: directional sky/ground reflection, Fresnel clearcoat and two sunlight highlight lobes with sunset tint on existing vehicle paint material. No new textures or draw calls. Both editions; incompatible assembled anchor safely skips the patch.
- Checked recent commits including coastal water `2d75b5fceb3dbf77a4d4e56fd72784324434a3e7`; preserved existing code. Verified unique original shader anchor and insertion point, 10,201 numerical range checks for reflection weight and specular intensity, and committed source presence.
- Full assembled server, GLSL compilation, visual Safari/WebGL and FPS tests remain outstanding; activation in assembled HTML not verified. No deployment triggered.


## 2026-12-17 — Grass material
- 8b29627af7a7faf3ca0db03aef191d1ca38f1fcd: natural straw-colored patches driven by existing meadow and tuft noise; directional close-range grass texture fades out by 36 m. No extra texture samples or draw calls; one sine per grass fragment.
- 102010 numerical range and distance-fade checks passed; unique replacement anchor checked against latest blob. Existing coastal water and vehicle changes retained. Render auto-deploy off; no deploy triggered.
- GLSL compilation, assembled server, actual appearance and iPad FPS not tested. No claim of photorealism.


## 2026-12-18 — Wurst City graphics integration
- Ported exact IV paving shader patch from `6968cdbf0885ebe3390d64aa578903e6c55a39cc` in commit `a935c492ce2c8cb88c611ebf736d5415f2725928`. Earlier IV graphics and city-life history already shared up to `aeb699f1ef2cdb5a96863801ef9274dbb8b8c2a3`; Wurst City equipment and character-specific changes preserved. Additive edit only.
- 10,086 numeric material multiplier and distance-fade combinations passed; no assembled server, GLSL compilation or iPad visual/FPS test. Render auto-deploy is on, so commits use `[skip render]`; no manual deploy requested.


## 2026-12-18 — Accessible upper floors and admin flight (Wurst City)
- `bed2a8101ef6b4def327d7433274c4d15e41c758`: added deterministic lift-accessible upper rooms for existing enterable buildings, using separate floor IDs, varied colors, furniture and alternating apartment/office/lounge/studio layouts. 2–18 total levels according to existing height when available; original map and ground-floor systems retained. Lazily builds one upper room at a time. Added admin-code-validated unlock and personal offline flight with height controls, collision checks and safe landing.
- Extracted JS syntax passed before and after commit; deterministic floor plans checked across 100 synthetic buildings, 7,290 furniture bounds and central-corridor checks passed. Server auth branch placement verified statically. Not tested: actual server assembly, WebGL/Safari gameplay, upper-floor multiplayer or flight in real play. Non-enterable buildings still lack interiors, exterior heights unchanged; lift transition not a continuous stairwell. Flight is offline only (no synchronized altitude). Auto-deploy suppression requested via [skip render]; no manual deployment.
