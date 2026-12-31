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
