# New city living streets and physical road detailing (31 December 2026)

Scope: only opted-in new city; existing geographic/classic layouts and online mode retain their previous population algorithm. Uses already integrated source NPC and vehicle assets.

- Deterministic 32 m spatial buckets distribute pedestrians and traffic across road blocks instead of repeatedly selecting the first segments. Each block represented before further allocations.
- Both sidewalk sides considered when walkable, with physical land/road/building checks, spacing and stable identity seeds. 140 pedestrians and 78 vehicles maximum per tile. Whole vehicle footprint checked against actual roadway and world colliders before initial spawn.
- High/medium/low new-city traffic simulation distance 240/195/150 m, pedestrian simulation distance 160/145/125 m. Existing model LOD unaffected.
- Intersections blend into the next lane instead of abruptly shifting laterally. Recovery restores join state if blocked.
- True 15.5 cm scanned-concrete curb caps on safe existing sidewalk panels; thin painted edge lines on 10 m+ ordinary road approaches.

## Verified CPU tests
The actual generated game script plus actual tile data were used with stub graphics, not browser gameplay or measured FPS.

Across four populated tiles:
| Metric | Previous | Candidate |
|---|---:|---:|
| Pedestrians | 410 | 558 |
| Traffic vehicles | 216 | 312 |
| 32 m pedestrian occupied cells (sum) | 242 | 281 |
| 32 m traffic occupied cells (sum) | 166 | 251 |
| Pedestrians within 120 m of actual spawn | 28 | 37 |
| Cars within 150 m of actual spawn | 21 | 25 |

8-second compiled geographic tick CPU exercise near spawn: 22/23 nearby cars and 29/31 nearby pedestrians moved. Maximum position delta per 50 ms step reduced from 3.44 m without lane join blend to 1.20 m; zero samples of car center >0.10 m outside the carriageway within tile boundaries. NPC social authority disabled in this isolated movement test; not claiming complete gameplay verification.

All 1,260 lot identities and entrance checks retained. All 102 source hydrants/17 source benches retained. No tested traffic spawn overlaps; actual full vehicle spawn envelope checks. 19,834 curb cap triangles and 6,212 total paint triangles checked; 110,614/110,646 valid sidewalk samples covered (99.97%), zero tested road overlaps/grass leaks. The original asphalt triangle hashes are identical for all four populated tiles.

No new city multiplayer, real device FPS, or live screenshot tested in this batch.
