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
