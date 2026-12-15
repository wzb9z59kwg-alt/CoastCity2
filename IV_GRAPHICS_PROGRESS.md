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
