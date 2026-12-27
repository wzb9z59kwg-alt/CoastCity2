# Stage 8 — verified static parking pilot

Retested the existing architecture and plaza modules: 500 original building variants, 289 with additional details, 43,920 added prototype triangles; 173 plaza centers and 1,038 furniture collision probes. Six committed source hashes match local tested files; concurrent task already saved these, so no duplicate changes.

New parking pilot: nine Stage 7 tiles, 186 off-street courts, 372 marked spaces, 280 original static cars. Maximum parking grade 8.153532%. Terrain triangle clipping and sidewalk frontage checks; no overlaps in accepted court/car footprints or checked road, building, tree and plaza obstacles. 3,981 candidates rejected as occupied, 195 for insufficient sidewalk access. Driveways and curb cuts NOT installed; parking is static, not drivable.

Runtime regression passed 280 car collider probes, 1,120 wheel height probes, max numerical height error 0.000001962190538 m; 239 car draw calls across sampled tiles; 16 parked cars in composed world integration. No remaining simulated GPU buffers. No browser/iPad verification. Optional createLivingWorld composition only; live multiplayer entry unchanged by this task.

Actual VTK renders from changed geometry: 250 m extraction radius around [22752.63473561676,51.03900568500475,-16240.749663142245], 24 nearby parking sites, 36 parked cars, 57 moving-traffic snapshot cars, 394 original buildings, 228 enhanced and 13 plazas. Close camera targets court center [22769.635359518925,50.67319107447831,-16271.424112235927], road 70828, 62 degree view. VTK logged X server warning but produced both PNGs; not live gameplay.

Local archive Wurst_V12_Stage8_Parkbuchten.zip (5,089,386 bytes, 43 entries, CRC passed) contains source, tests, parking GLBs, manifests, renderer source and renders. Original Stage 7/8 data and packs still required. Run python v12_parking_layout.py <data-root> <original-map.glb> <data-root>/parking then node v12-parking-runtime.test.mjs <data-root>. Binary data not in GitHub.

Next: actual curb cuts and access ramps, Jannick pedestrian routes, complete Stage 7 paving export and grade fixes, transit, remaining realism and public facilities, browser/multiplayer integration. No merge, force-push or deploy.
