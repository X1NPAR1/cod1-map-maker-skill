# Pitfalls: symptom -> cause -> fix

## Loading and compiling
| Symptom | Cause | Fix |
|---|---|---|
| map drops to the menu while loading | `misc_mg42` without `weaponinfo`; `script_vehicle` without `vehicletype` | add the key |
| compile "succeeded", old bugs still there | batch did not check exit codes, stale `.bsp` | delete outputs first, check each stage |
| everything is bright at night | lightmap lump is empty: flare failed | `lightcheck.py`; pass the `.bsp` to flare |
| black blotches on terrain | `-samplesize` too coarse, surfaces without a page | 32; compare pages per 1000 surfaces with stock |
| sky visible through ground/walls from far | `-vis -fast` culls too much | full `-vis` |
| `leaked` | alpha cards (facade, tree line) as border, player start outside | caulk shell behind the cards |
| `Duplicate linking nodes` after a clean bake | bake mode only warns | one normal load after each bake |
| "Map does not have paths generated", nobody moves | bake did not write | check `Saving paths done` and file size |
| "safe mode?" dialog at start | `__CoDSP` left from a crash | delete it |

## AI
| Symptom | Cause | Fix |
|---|---|---|
| soldier stands for ever, console silent | goal unreachable and re-issued by a loop | progress check, blacklist the goal for 20 s |
| walks 10 m, stops, walks | node spacing over 160 | 64-128 spacing |
| whole squad freezes on a road | `badplace_cylinder` renewed by a loop | stop the loop, not only the badplace |
| reinforcements never appear | actor pool full | cap the men alive; delete old corpses only when unseen |
| level dies: "following the sentient player" | no friendly chain | `SetFriendlyChain` before `setgoalentity(player)` |
| `Teleport failed because player could see` | visible target or actor | retry with a deadline |
| MG42 gunner never comes back | spawner `count` used up | raise `count` |
| tank silent | `killcomit` unset, empty `enemyque`, sight clip in the line of fire | see `scripted-scenes.md` |
| tank dies and three crewmen appear / do not appear | `tankspawner` x3 missing, or more than 10 axis alive | place them, or `nospawning = true` |

## Script
| Symptom | Cause | Fix |
|---|---|---|
| "unknown sound alias", rest of the phase never runs | loadspec | own global row |
| bomb icon does nothing | `_bombs::main` started late, no origin brush in the trigger | thread it in `main()` |
| huge frying pan after the explosion | no `script_flaktype`: default wreck is `panlarge` | set the key |
| waits for ever | notify came before `waittill` | flags |
| "potential infinite loop" | branch without `wait` | wait on every branch |
| function "exists" but is called unknown | pasted into the middle of another function | `gsccheck.py` finds nested definitions |
| file is 0 bytes after a script edit | encoding error while writing | encode first, write bytes, then replace |

## Looks
| Symptom | Cause | Fix |
|---|---|---|
| black planes | caulk/nodraw on a brush entity | `common/clipplayer` |
| trees float on slopes | placed on the bounding box top | height of the real triangle |
| terraced hills | flat prisms | sloped triangular prisms or meshes |
| MG42 beside its sandbags | origin is the bipod foot; bag body is offset from the prop origin | measure bag height and offset, put the gun on top |
| indoor lamps blue | copied the night colour | warm tungsten lamps |
| houses with holes in the roof | roofs exist only as triangle soup | rebuild from soup |
| map feels like a box | axis-parallel border | bend the border, narrow the passages |
| empty big rooms | furniture only along one wall | partitions, wallpaper, furniture against walls, lamp per room |
| Finale never starts, script alive | one man can not reach his place and the ring waits for all | teleport after 8 s, after 25 s ask only for speaker + player (`gameplay-patterns.md` 3) |
| Rooms cut off after covers were added | the spacing filter dropped the door or stair node | connector nodes are protected; move the cover instead |
| No AI walks, bake log looks fine | many node boxes overlap (proven in CoD2, same family) | `path_audit.py`, keep 33 u |
| Dark room although it has a lamp | the light entity sits in a wall or stair | test the point against the brushes, move it to free space |
| House has a hole where a wall was | that wall is a `script_brushmodel` (`exploder`) | cut the brush entities too |
| Texture jumps on a rotated wall | exact 45 degree wall: projection flips axis | rotate by another angle |

## Measured while building a night city map (second release)

### q3map
- Brushes recovered from a .bsp often carry two planes that are almost equal: q3map loops for ever or drops the brush. Run
  `map_cut.clean()` on every cut.
- q3map stops without a message (0xC0000005, after the .prt is written) when the map has too many draw indices. Crashes were
  seen above about 262,000; keep a generated map below 255,000 and count after each build. Make detail brushes detail.
- Order of the build: q3map -> vis -> flare -> **then** the path bake. flare throws the baked paths away.
- Any entity outside the hull is a leak: clamp trees and light entities to the hull in the generator.

### Path nodes
- Write a node origin 30 u above the floor. At +4 many are reported "in solid".
- Measure floor heights with a ray in the stock bsp. The z of a stock node is about 40 u above the floor.
- Cover nodes that stay unreachable after two clean-up rounds: give them another targetname so that no script sends a man there.

### Vehicles and the player
- `spawnVehicle` trucks are not solid for the player. For "I climb down myself": build a script_brushmodel from `common/clipplayer`
  (bed floor z 46, side boards to 88, cab box, a step behind the open tail) with a `common/origin` brush, put it on the truck when
  it has stopped, `rotateyaw`, wait half a second, and only then `unlink()` the player.
- Full health: `level.player setnormalhealth (1)`. Do not write a number: full was 600 on the easy skill, and 100 shows as a bar that
  is almost empty. `givemaxammo` after `giveweapon` fills the ammunition.
- A flak crew is hit long before its scene when it starts early. Set `.ignoreme` on the three men until the player gets there.

### Foliage that looks flat
- `brush_HedgrowWall1` is a wall. Its long axis is the local Y axis: yaw = direction of the row **+ 90**. In 101 stock pairs
  88% stand between 75 and 105 degrees to their row, about 218 u apart. A random yaw shows it edge-on, as a 2D card.
- A hedge = a row of these models each 150 u, plus one `bushwall1agrnd` card 34 u behind them; let both ends run 70 u into the
  wall next to it.
- Tree line cards: one shader for the whole row, joined corners, `s` from 0 to 1 on each card. Two shaders in turn give steps in
  the skyline. Hide each end near a road with a big tree and two shrubs.
- The road the player comes from must turn behind a hedge within 500-700 u, with two rows of tree cards behind the turn.

### Night (burnville)
- `textures/sky/burnville` is the night version of `burnvilledawn`; copy `scripts/burnville.sun` to `scripts/<map>.sun` for the moon.
- Worldspawn: `ambient .1  sunlight .7  suncolor .9 .9 1  sundirection -30 160 0  sundiffusecolor .27 .26 .56  diffusefraction .6`.

## Hard rules from playtests (check every one before handing a map over)
**Nothing floats.** Run `python scripts/float_check.py map.bsp --json out.json` after every geometry change. Gate: 0 hanging edges over terrain, 0
islands, 0 props in the air (edges marked "over a floor" are attics and stairs, normal in stock maps too).
- Houses cut from a stock map were built on other ground: their wall bottoms and door steps hang 5-40 units above yours (52 edges in one
  town). The json has `feet`: every wall edge over terrain with its gap. Let the generator put a foundation brush under each one, from
  the edge down to 24 units below ground, and run the check again.
- Walls along a slope: the bottom is the LOWEST ground under the segment minus 60, never the average of the two ends.
- Tree cards and hedges: sample the ground at 10 points along the card. The bottom goes below the lowest one, streams included.
- Second pass for foliage: `--gap 5 420 --skip "common/|sky|decal|light"`.

**No dents in the road.** A stream bed or ditch may only start outside the road walls: road half width + wall + one terrain cell (with a 128 grid:
260 units from the centre line). Measure the cross section of the whole road at +-90, 140 and 176 units; more than 16 units off the centre is a dent.

**The way back is closed.** Behind the place where the player leaves the truck, put `common/clipplayer` across the road (420 high) and along both
sides, joined to the map border clip. Keep it at least 250 units behind the parked truck: a border clip right behind the tailgate traps the
player. A linked player rides through `clipplayer`, so it can stand there from the start.

**Ambush stop.** End the vehicle path with 3 short nodes that bend to one side (95/16, 175/58, 235/108 units forward/side). At 235 units before the
end play the explosion 390 units in front of the truck with `earthquake (0.9, 1.8, ...)`, let it slide along the bend, then `setspeed (0, 60)`. It
reads as a driver losing control.
