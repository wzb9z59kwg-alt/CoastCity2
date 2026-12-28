# V12 marked district expansion (2026-12-28)

The two marked blank areas are mapped to the original road generator's mountain-surroundings and military exclusion zones. The actual Mount Theo core (1600 m radius and terrain >=200 m) and the unmarked airport exclusion remain protected. The screenshot does not establish precise surveyed boundaries.

Run with Python, NumPy, SciPy, Shapely 2 and Matplotlib:

    python v12_marked_infill.py v12-terrain-only.glb STAGE2_DIR OUTPUT_DIR

Inputs: the original terrain and the Stage 2 archive's graded roads, frontage and 500-entry original catalog. The generator reconstructs the original Voronoi network, checks existing node positions, extends only connected roads, preserves original road/parcel records, and emits combined road and frontage JSON with the original catalog indices. No simplified building meshes.

Measured actual-source generation: 4,273 new road sections (807.436 km), 117,175 additional building placement records (108,084 houses, 9,091 shops). Five conflicting candidate roads were rejected to avoid existing parcels. Zero accepted new road/old building and new parcel overlap intersections in the footprint audit. Maximum sampled longitudinal grade 10.164%. This is a plan/placement audit, not full triangle-level collision or a live game test. The 18 transition roads not included in the two midpoint counts cross district boundaries.

The generated full documents and original GLBs are not committed here: GitHub contains the reproducible generator and its measured audit. The original source archives are external to this repository. Before production use, reconcile with later local density updates, regenerate paving/junctions, markings, frontage chunks, vegetation/grass, traffic and collision, and validate actual gameplay. No merge or deployment.
