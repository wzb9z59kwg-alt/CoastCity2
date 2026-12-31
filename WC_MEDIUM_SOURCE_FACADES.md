# Medium-distance original façade relief (independent patch)

Implemented against source head 679d6d7 and integrated into the next Wurst City batch.

## Integration
The source geometry patch is integrated in `wc_local_world.js` and `wc_facade_runtime.js`. It reuses existing source packs. Run `node test_wc_mid_facade.cjs` to validate actual roof and window geometry, UVs and budgets.

## Behavior
- Existing complete-source close podium geometry and original source budget remain unchanged.
- For a camera-facing medium-distance fallback façade, replace each selected flat baked bay with four actual masonry surround strips around measured source aperture, real plaster/brick jamb returns, exact original source-window frame LOD (original source UV), and recessed source-baked glazing at measured glass depth.
- The authentic source bake still provides fine original mullions and window textures. Baked UV is the exact original XY projection, not newly invented window rectangles. No duplicate transparent glass plane.
- Corner returns close transitions between flat and relieved source sides. Actual source cornice appears at roof only. Actual registered doorway bay omits the window frame; existing interactive door is shifted inward at that same exact world entrance when medium relief affects its bay.
- Relief only for one or two physically camera-facing sides and a limited vertical band. Unselected bays remain true source baked. Horizon mesh, lot dimensions, road layout, all collisions and near-source geometry unchanged.
- Independent extra triangle cap: Ultra 16,000 (6,080 under <23fps pressure); High 7,000; Low 0. ≤2 newly built medium GPU buffers/frame; ≤12 cached meshes/6MB. Existing near source and flat baked caches unchanged. Draw falls back to actual flat source-baked LOD when medium budget/allocations exhausted.

## Evidence
- `source-audit.json`: measured actual checked-in original full GLTF geometry openings and source glass depths. Urban opening x±950mm, y460–2150; factory x±1010mm, y655–2235; factory alt x±1125mm, y550–2462. Source exact glass triangles and depths verified, source pack SHA-256 included.
- `test.log`: 120 variants through 65m; projected source UV alignment on all four source models, real frame vertices, distinct wall/glass planes, entry bay, AABB/height preservation, cache/budget/high/low fallback. Worst tested building 8,960 extra triangles; worst simulated 30-building frame 15,979/16,000 cap. Existing near source budget not spent by medium relief.
- `shader-test.log`: both actual assembled game and peaceful shaders compile/link on headless GLES; no shader edits.
- `actual-tile-test.log`: actual compiled CPU tile builder and lifeFor all 1260 lots, existing valid entrances/spawn, 558 pedestrians/312 traffic vehicles, 8s simulated movement 0 off-road ticks; actual source fixture placement and collision 102 hydrants/17 benches.
- `near-budget-test.log`: original near-source 32 camera/LOD variants and cache/budget test PASS.

No live in-game screenshot or measured device FPS claim. The medium mesh is source-derived 3D detail rendered within the actual game's existing UV/texture pipeline; actual browser visual validation remains to be done.

### Refined true source window profiles after visual diagnosis
Same-camera genuine engine replay revealed central deep-mid sampled windows with jagged white shards/black rectangles. An actual source GLTF z-buffer projection identified that the original sampled mid meshes lost 80% (urban) / 92% (factory) of visible full original frame pixels. Increased 24-bit replay depth did not fix that, establishing missing source frame coverage rather than depth precision as the primary issue.
The new source-derived pane partition uses the measured connected actual glazing regions (14 urban, 36 factory), nonoverlapping exact source bake and physical depth/returns where original geometry warrants it. Factory tiny ~11mm grid uses a coplanar exact source-baked image at LOD instead of overlapping nearly identical surfaces. Hidden/back profiles retain actual source bake; camera-facing profiles get source relief inside original budgets. Full original near facades remain intact. Fix covers lower deep-mid and upper fallback source profiles, not just one tower.
Actual same-camera 1440×900 GLES replay central window grids restored, eliminating black holes/white fragments. Source-detail visible draw triangles 987,464→978,002 in the agent's controlled actual warmed capture (not measured device FPS), medium relief extra 6,278 vs previous 15.9k for this camera. 120 building dimensions, real geometry disjoint coverage for four source variants (2,021 interior sample points each), 32 complete-original near variants and 54 shallow/54 legacy compatibility shapes passed; worst examined frame 15,982 additional triangles <16k cap.
