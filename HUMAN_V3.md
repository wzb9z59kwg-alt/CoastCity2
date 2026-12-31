# Wurst City Human V3
- Two selectable main characters: original Jannick and Milo; 51 female and 51 male civilian variants.
- 37 motion clips, shared 18-joint skinning palette, vertex normals, UVs and texture maps.
- Original procedural bodies remain for distant NPCs, police uniforms, and failed/unfinished asset requests. Existing collisions, input, weapon restrictions, vehicle authority and game logic are unchanged.
- Near NPCs load on demand (two concurrent requests); GPU model cache is bounded. Assets are compressed and cached under versioned URLs. Milo's gzip stream is split into eight repository parts, joined by the existing Python server.
- Motion source: The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217. BVH conversion by Bruce Hahne (una-dinosauria/cmu-mocap mirror). Human mesh/texture source: MakeHuman community CC0 assets. Additional human action motions authored for the project.
- Tests: Asset geometry/index/animation ranges; 103 actors, 37 clips, HTTP serving and server state validation; generated main/peaceful JavaScript syntax; real offscreen Mesa GLSL compile/link and draw of Milo/NPC. Full browser gameplay / iPad FPS and multiplayer client visual integration still require a device test.
