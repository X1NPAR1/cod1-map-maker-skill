# Light, fog and sky: the stock values

Worldspawn sun keys are in `map-format.md`. Here is what completes the mood.

## Fog (set in the level script after `_load`)
| Map | Call | Look |
|---|---|---|
| dawnville | `setCullFog(0, 16500, .7, .85, 1, 0)` | clear morning, blue distance |
| brecourt | `setCullFog(0, 9500, 1, 1, 1, 0)` | white haze |
| pathfinder | `setCullFog(0, 15000, .1, .1, .13, 0)` | night |
| training | `setCullFog(0, 11000, .42, .46, .50, 0)` | overcast |
| trainstation | `setCullFog(0, 7000, .47, .47, .48, 0)` | grey winter |
| pavlov | `setCullFog(0, 8000, .8, .8, .8, 0)` | snow |
| hurtgen | `setCullFog(0, 2000, .32, .36, .40, 0)` | dense forest |
| factory, railyard | `setExpFog(.000162, .78, .79, .80, 0)` | industrial haze |
| burnville | none | the night sky hides the distance |

- The fog colour must equal the colour of the sky just above the horizon, or the edge of the world shows as a band.
- Cull fog hides everything beyond its far distance; it also saves drawing. Choose the far distance larger than the longest street.

## Lamps
| Map | Lamps | Median `light` | Colours |
|---|---|---|---|
| burnville | 84 | 85 | fire `1 .65 .004` (31), moon white `.9 .9 1`, bulb `1 .98 .70` |
| dawnville | 33 | 55 | `1 .91 .72`, `1 .98 .70` |
| chateau | 182 | 50 | `1 .98 .93`, `1 .95 .86` |
| pathfinder | 80 | 450 | `1 .89 .77` |
| railyard | 27 | 135 | `1 .95 .85` |

- Lamps are small (25-100) and many; one 1000 lamp in the middle of a room looks like a stage.
- Put the entity 12-24 u away from the lamp model and in **free space**. A light inside a wall or a stair does nothing: a generator
  must test the point against the solid brushes and move it to the nearest free spot of the room.
- Fires: an orange light (200-400) 40 u above the flame plus the effect; two or three per view are enough.
- Look at every room once in a picture. A room the player enters must show its floor, its door and its enemies.

## Shadows
- The sun angle does the work: -24 to -30 degrees pitch gives the long stock shadows over the streets.
- `shadow_*` models (`xmodel/shadow_crate`, ...) are flat blobs that ground a prop. Stock maps use them under crates and trees.

## vclog (prevents hitches)
Models are lit by the lamps around them, worked out when they first come into view. Without a cache the game stutters at each new
area. Record it when the geometry is final: `CoDSP.exe +set r_vc_makelog 2 +set r_vc_showlog 4 +devmap <map>`, walk
everywhere, then compile it in: `CoDSP.exe +set r_vc_compile 2 +devmap <map>` (from the tool docs, `Compiling Maps.htm`).
