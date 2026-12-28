# Organic transition reference run (2026-12-28)

The default expansion generator now uses varied, jittered Voronoi neighbourhoods,
a 1.65 km eased transition field, and checked connections into existing streets,
instead of the hard-edged rectangular 68 m lattice. Original terrain and original
catalog meshes are unchanged. Existing roads and buildings remain immutable.

**Important:** this measured run uses the available original Stage 2 graded road
graph and complete Stage 3 frontage (385,768 placements, 17,721 roads), not the
later full Stage 7 dataset. Terrain and catalog SHA-256 match the previous
expansion, but base road/frontage SHA-256 do not. This is a separate reference
candidate, not a replacement archive for the latest Stage 7 city.
The existing rectangular archive in city-expansion/data is retained unchanged.
The full organic reference archive is delivered separately with its fingerprints
in manifest.json. Do not mix the two expansions.

Rebuild the correct latest delta once the exact original unexpanded Stage 7
base (with nine-tile density overlay) is available:

    python v12_expand_city.py BASE TERRAIN.glb ORGANIC_DELTA --replace-from city-expansion/manifest.json
    python v12_apply_city_expansion.py BASE ORGANIC_DELTA MERGED

The explicit manifest guard refuses changed base hashes. The generator verifies
old and new footprint intersections, original roads, terrain, airport, road
endpoint topology, slope and graph reachability. Rebuild paving, vegetation,
grass, traffic and collision derivatives before real gameplay. No production
deployment or playtest is claimed.

Actual reference run: 81,357 road sections, 394 old-network links, 298,434
original-model placements, 769 chunks. 4,490 road section midpoints and 18,178
building centers lie beyond the former hard rectangles. Maximum new road grade
10.0071%; no unconnected geometric centerline crossings, isolated new graph
nodes, accepted building footprint overlaps or footprint/road intersections.
The existing apply script merged successfully to 684,202 placements and 99,078
sections. Four unit tests passed.

The comparison render is a real orthographic data view, not a game screenshot.
Both panels show the same available Stage 3 context with the old and new deltas.
