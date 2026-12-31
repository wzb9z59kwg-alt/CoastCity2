# V12 stage 2 – 2026-12-26

Approved design: original three-island terrain and Mount Theo; new V12 road network, NOT the old V10 road network. No merge/deploy. Reference images define coastline/areas, not street geometry.

## Measured local build
- 17,721 new mainland roads, 12,357 shared nodes, 299,488 road point records verified. 22,823 records raised, max raise 0.834 m; shared endpoints exactly agree. No surveyed surface lowered.
- 87,330 first-pass original-asset placement records (81,378 houses, 5,018 shops, 934 towers), using all 500 variants. 16,619 road IDs represented. Zero accepted parcel/corridor intersections in conservative 2D footprint audit. Nine sampled terrain heights per building. First pass uses approximately 70 m spacing after the fully dense run timed out; do not call it final city density.
- Separate dense district: 1,146 placements across 51 roads; not merged into first-pass data.
- 1,918 frontage chunks; 698,640 foundation vertices and 873,300 foundation triangles verified by Node test.
- Original models split into 50 GLB packs (largest 5,054,576 bytes). Copied source bytes verified exactly. Terrain-only GLB retains the three original terrain meshes.
- Native adapter decoded all 500 assets and terrain: 3,482,868 triangles, zero degenerates. This is a geometry import test, not a gameplay test.

## Code commits
- 3dd75f6d4cff345977feb3973809138639a968e5 – shared road heights.
- fdb049619bf53ec5a5ff19687dd5e197804e0b5b – frontage chunk and foundation runtime.
- a4c0966bc338fb7d666e0e9006d84dd8200043f5 – grade roundoff tolerance.
- 057dbb78e284aac67db6b66b1f4e7caa0b44f764 – native WebGL GLB adapter.

Data and generators are in the user-delivered archive Wurst_V12_Stage2_Daten_und_Code.zip (7,665,957 bytes); the large data and GLBs are NOT present in this commit. Original uploaded archives are required to regenerate the packs. Never substitute cubes or claim their presence on GitHub.

## Next real work
1. Complete junction trim/mesh geometry, curb ramps, lane markings and junction collision checks.
2. Densify main-island placement in bounded batches; validate across batch boundaries; keep original model geometry and terrain. Verify actual entrance axes, foundations and full 3D collision.
3. Integrate the native GLB adapter with the real game's custom WebGL renderer, native physics and coordinate system. The older Three.js helper alone is insufficient. Existing map coordinate range is much smaller than V12.
4. Implement bounded pack/mesh streaming and test actual gameplay/iPad performance before deployment.

Blockers: localhost browser navigation in current environment was blocked by ERR_BLOCKED_BY_ADMINISTRATOR; no successful browser/gameplay test. Native adapter preserves triangles and base/vertex colors, not full PBR, transparency or textures. No complete islands, military, airport, transport, or final map yet.
