# .map format, materials, entities

## Syntax
- Plain text, **CRLF**, ASCII. Entity 0 is `worldspawn`; all static brushes live in it.
- Brush face: `( x y z ) ( x y z ) ( x y z ) shader 0 0 0 0.25 0.25 0 0 0 0`:
  three points + shader + **nine** numbers. With eight, q3map misreads the texture and buildings look
  broken.
- Winding: `normal = cross(p3-p1, p2-p1)` points **outward**. Pick the three points near the
  brush centre (precision).
- Every brush must be convex. A quad with four different heights is not: split it into two
  triangular prisms.
- Never write the same plane twice in a brush (`duplicate plane`).
- `// entity N` comments are unreliable. Parse by brace depth.
- Terrain can also be `patchTerrainDef3` meshes; stock ground and roads are **never brushes**, they are
  meshes (triangle soup in the BSP).

## Shaders with a job
| Shader | Use |
|---|---|
| `common/caulk` | hidden faces of **world** brushes. In a brush entity it renders black |
| `common/clipplayer` | invisible wall for the player only. AI, bullets and sight pass |
| `common/clip` | small inner blockers (roof edges), not the border |
| `common/clip_nosight`, `common/nodraw` | also stop AI |
| `common/clip_nosight_novehicle` | blocks sight and shots: never put it in a tank's line of fire |
| `common/clipmonster` | keeps AI off (vehicle road) |
| `common/nosight_noclip` | inside foliage so that AI cannot see through it |
| `common/hint` | vis split; a 512 grid over the playable footprint only |
| `common/origin` | pivot of a brush entity; required inside a `trigger_use` for the F icon |
| `common/trigger` | trigger volumes |
| `sfx/facade*`, `foliage_clamp@treeline*` | alpha cards: they do **not** seal the map. Put a caulk shell behind them |

## Entities that crash or stay silent without a key
| Entity | Needs | Otherwise |
|---|---|---|
| `misc_mg42` | `weaponinfo mg42_bipod_stand`, `model xmodel/mg42_bipod`, `convergencetime`, `script_delay_min/max`, `script_burst_min/max` | map drops to the menu while loading |
| `script_vehicle` | `vehicletype`, `targetname`, `model`, `target` (first node) | fatal at load |
| first `info_vehicle_node` | `spawnflags 1`, `lookahead 1`, `speed` on every node | vehicle does not move |
| `script_brushmodel` used with `connectpaths()` | `spawnflags 1` (DYNAMICPATH) | fatal when that line runs |
| `trigger_use` | an `origin` brush inside | icon never appears or never leaves |
| `light` | `light`, `_color "r g b"`, `overbrightShift 0.9`, `exponent 2`. There is no `radius` key | wrong colours |
| `light` colours | stock interiors are warm tungsten `1 .886 .769`; the cold night comes from worldspawn | night looks flat |

- `misc_model` is baked into the BSP: no `getent`, no tags. Use `script_model` for anything scripted.
- Prefer real collision brushes (clip) over model collision. Script models do not stop the player.
- Lights: also `script_vehicle_collmap` per vehicle model, or `attachPath` collides wrongly.

## Worldspawn keys (stock values)
| Map | Mood | `ambient` | `sunlight` | `suncolor` | `sundirection` | `sundiffusecolor` | `diffusefraction` | `_color` |
|---|---|---|---|---|---|---|---|---|
| dawnville | golden morning | .06 | 2 | 1 .73 .42 | -24 230 0 | .75 .84 1 | .35 | 1 .57 .42 |
| burnville | night | .1 | .7 | .9 .9 1 | -30 160 0 | .269 .26 .562 | .6 | .5 .4 .8 |
| carride | sunny | .10 | 1.8 | 1 .76 .41 | -30 55 0 | .81 .9 1 | .45 | .81 .91 1 |
| brecourt | late sun | .1 | 1.3 | 1 .73 .42 | -35 45 0 | .75 .84 1 | .6 | .75 .84 1 |
| pavlov | grey winter | .18 | .95 | 100 100 105 | -30 40 0 | 100 100 100 | .65 | 100 105 105 |

There is **no sky key**: the sky is the shader on the hull (`sky/burnville`, `sky/burnvilledawn`, ...).
