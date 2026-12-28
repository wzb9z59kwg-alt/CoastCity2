# City expansion: two formerly excluded zones
Source: exact original V12 mainland terrain, Stage7 full island data, and the nine-tile density update. The original source catalogue and base manifests are fingerprinted in `city-expansion/manifest.json`.

## Audited run
- 316,895 additional placements from unscaled original house/shop models, 583 chunks.
- 55,008 road sections (3,744.271 km), 64 links into existing network with corrected endpoint heights, max link slope 8.9004%.
- Merged dataset: 1,262,965 building placements, 221,669 road sections. 61,445 tree placements removed only because conservative crown envelopes intersect newly occupied land.
- 0 new building footprint overlaps; 0 new footprint/road corridor intersections; airport rectangle preserved. Peak and steep ground excluded; 190m road elevation cap used as a conservative restriction.
- 68m warped block lattice, 2-lane roads, 2.3m sidewalks, original model fronts offset 0.38m from the sidewalk, nominal lateral gap 0.55m. Some coast/terrain/junction gaps remain.

## Historical rectangular archive reproduction
With Python 3, numpy, scipy, matplotlib, shapely >=2, and the exact original terrain GLB, extract the Stage7 full-island data ZIP to `base`, then overlay the nine-tile density update's frontage data. Run from repository root:

```
python v12_expand_city_grid_legacy.py base Wurst_City_V12_Gelaende_Strassen.glb expansion
python v12_expansion_fix_links.py base expansion
python v12_expansion_stamp.py base Wurst_City_V12_Gelaende_Strassen.glb expansion
python v12_apply_city_expansion.py base expansion merged
```
The final command checks source hashes, every delta chunk hash, unique road IDs, shared endpoints, slopes, airport exclusion, and new footprint overlap; writes merged data into a new directory without changing base data. The separate ZIP contains the exact generated records.

## Limits
The offline whole-mainland preview uses distance LOD cuboids derived from true asset dimensions and surveyed placements; it is not a full-resolution game capture. The expanded areas require production paving, marking, grass, traffic, and collision streaming rebuilds before gameplay. Original pack GLBs and unchanged world layers must be supplied separately. No production deploy or main-branch merge.


## Current generator: organic neighbourhood transitions
The default `v12_expand_city.py` now delegates to the organic generator. See `city-expansion/organic-reference/README.md` for the measured reference data and the exact-base guard required to regenerate the current Stage 7 delta. The historical archive above is retained until the exact latest base is restored and the replacement independently applied.
