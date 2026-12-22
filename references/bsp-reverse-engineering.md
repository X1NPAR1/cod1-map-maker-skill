# Reading and cutting stock .bsp files (IBSP v59)

Header: `ident(4) + version(4) + 33 x (length int32, offset int32)` = 272 bytes. **Length comes first**
(Quake 3 is the other way round). Lumps are contiguous with 4 byte alignment.

| Lump | Content | Stride |
|---|---|---|
| 0 | shader: `char[64], surfaceFlags, contentFlags` | 72 |
| 1 | lightmap pages 512x512x3 | 786432 |
| 2 | plane: `float n[3], dist` | 16 |
| 3 | brush side: `union{float dist; int planeNum}, int material` | 8 |
| 4 | brush: `u16 numSides, u16 material` | 4 |
| 6 | triangle soup: `i16 shader, i16 lightmap, i32 firstVert, i16 numVerts, i16 numIndexes, i32 firstIndex` | 16 |
| 7 | vertex: `pos[3]@0 uv[2]@12 lm[2]@20 normal[3]@28 rgba@40` | 44 |
| 8 | index: u16 | 2 |
| 27 | model: `mins[3] maxs[3] 6 x int32` (last two: firstBrush, numBrushes) | 48 |
| 28 | visibility | - |
| 29 | entity text | - |
| 31 | AI paths: `int32 version(7), u16 nodeCount`, per node `u16 linkCount, linkCount x (u16 target, f32 distance)`; node visibility data follows | - |
| 32 | fixed 3,145,728 bytes in stock maps, empty in maps without a vclog: most likely the vclog cache | - |

Rules (all verified by re-compiling a stock town):
- `firstSide` is not stored: it is the running sum of `numSides`.
- The first six sides of a brush are axial with raw distances in the order xmin, xmax, ymin, ymax,
  zmin, zmax; for a half space `n.x <= d` negate normal and distance of the min sides.
- `scripts/bsplib.py` does all this: `load(path)`, `.faces(i)`, `.triangles(soup)`, `verts_of(faces)`.

## Four separate sources of visible geometry
1. world brushes; 2. brush **entities** (`model "*N"`, roofs and breakable walls); 3. invisible but
**solid** brushes (caulk/nodraw: upper floors!); 4. triangle soups (**roofs, terrain, roads, windows**).
Miss one and the house has no roof, or soldiers hover. In pathfinder 6 of 24 roofs exist only as soups.

## Tools
- `scripts/bsp_to_map.py` rebuilds a `.map` (all four sources, texture positions solved from the drawn triangles).
- `scripts/map_cut.py` cuts a region out of any `.map` and places it rotated with locked textures.
- `Main/maps/dawnville.map` from the CoD Tools is the only original source: prefer it to anything rebuilt.
- Triangles are stored clockwise; the vertex normal points outward. Models: ints 6-7 are firstSoup, numSoups, ints 10-11
  firstBrush, numBrushes.

## Copy recipe (by hand, when the tools do not fit)
1. Take the wanted buildings as boxes; write world brushes + brush entities (local + `origin`).
2. Do **not** import `common/*` clip hulls (flare dies at 128 sides, invisible walls) or roof
   `exploder` wedges (`Degenerate triangle given to DeriveTextureVectors`).
3. Roofs from soups on a 32 u grid: for each cell the highest triangle plane becomes a sloped prism.
   Only for buildings the player enters; coarser elsewhere.
4. Roads and ground cannot be imported as brushes. Rebuild them from vertex heights
   (`normal.z > .55`).
5. Doors: brush entity + `common/origin` brush at the hinge + `spawnflags 1`.
6. Texture axes are not in the BSP. Default scale works; else solve them from vertex uv.
7. Keep original spawner/node coordinates exactly where the geometry is original.

Stock geometry is Activision content: tell the user before a map containing cuts is published.
