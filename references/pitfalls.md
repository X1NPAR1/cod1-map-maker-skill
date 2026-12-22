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
