# Modular urban facade detail
The near facade pass uses simplified source mesh geometry from two CC0 Poly Haven
model kits: [Modular Urban Apartments Facade](https://polyhaven.com/a/modular_urban_apartments_facade)
and [Modular Factory Facade](https://polyhaven.com/a/modular_factory_facade).
[Poly Haven license](https://polyhaven.com/license). Source diffuse texture UV
samples were baked into vertex colors; the existing photographic material shader
provides close masonry response. This is not a full-resolution copy of every
source GLTF texture. Doors, window frames and glazing use actual source geometry.
The existing building footprint, room entrance identity and collision remain.
The detail pass is restricted to near urban lots; distant shells remain cheap.
Both modes are syntax-tested and their shaders compile on headless GLES;
in-game performance and visual validation remain outstanding.

## Source photo UV upgrade
Four real Poly Haven 1K diffuse, normal and roughness material groups (urban plaster, objects, factory brick and windows) are added to the existing road/concrete/brick/grass atlas. UV coordinates are carried in the existing color attribute only for dedicated negative source-material tags and actual geometry glass retains opaque day/night material 4.35. Vertex-color sampled texture patches are no longer used for these components. The 2048×4096 atlas uses the original two texture units and automatically falls back to the existing 2048×2048 atlas on older or memory-constrained hardware. One flat surface per wall bay removes overlapping brick faces, real facade glazing and frames are inset, and near new-city building backing has no competing procedural window pattern. For exact sources and digests see wc_facade_texture_manifest.json. Offline texture and source geometry checks do not certify live FPS.
