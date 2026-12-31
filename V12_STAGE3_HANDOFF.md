# V12 Stage 3 — verified geometry build (2026-12-26)

Branch mega-update-jannick3, no deployment.

- Original main-island road graph: 17,721 sections.
- Densification completed across all sections: 385,768 placements, including 298,438 additional placements (363,344 houses, 20,153 shops, 2,271 towers). All 500 original variants used. Global audit of rounded asset bounding footprints found zero overlaps and zero road/sidewalk intersections. Not a full 3D collision test.
- All 1,925 expected 512 m road GLB tiles generated (368,995,212 bytes); 1,175,102 asphalt, 1,954,251 sidewalk, 1,936,776 curb triangles; zero degenerate triangles in structural audit. Asphalt area 24,375,134.82 m². Geometry clipped to original terrain faces; district reproduction matched byte-for-byte.
- Outstanding slope defects: 1,574 asphalt triangles exceed 15% slope (4,087.68 m²); 611 exceed 30% (478.95 m²); 118 exceed 100% (18.39 m²). Do NOT call the roads fully driveable until smoothed and seams checked.
- Runtime ground query and streamer: tested with 23 GLB tiles, 5,484 triangle-center probes and simulated GPU buffer lifetime. No browser/iPad success claimed.
- Source code committed at 6fb5909a57e8ea6203969707d2de4503f6f8cc09, streamer at 3b1893e8a30c59e72bfb6e100e525f42e7da21ff. Source blob hashes verified against local tested code.
- Binary data and placement batches remain local/user archives, not in GitHub. Requires original map GLB plus Stage 2 graded road JSON, original asset catalog and first-pass frontage JSON. Do not invent replacements or claim remote presence.
- Rebuild using Python 3, numpy, scipy, shapely>=2.1, matplotlib:
  - python v12_densify.py <stage2-directory> <original-map.glb> density --limit 17721
  - python v12_exact_paving.py <graded-roads.json> <original-map.glb> exact-mainland --region 9216 -32768 40960 -4096
  - python v12_paving_audit.py <graded-roads.json> exact-mainland
  - use smaller 512m-aligned region batches if execution time is limited; existing tile files skipped, corrupt files must be removed before retrying.
- User archives: Wurst_V12_Stage3_Buildkit.zip, Wurst_V12_Stage3_Gebaeude_01 through 04.zip, Wurst_V12_Stage3_Strassen_komplett.zip. All ZIP integrity tested.

Next: smooth steep triangles and verify tile seams, road markings and curb ramps, actual native engine integration with data availability and physics, secondary islands, vegetation, transit, special zones, lighting, real browser/iPad gameplay test. No merge/force push/deploy.
