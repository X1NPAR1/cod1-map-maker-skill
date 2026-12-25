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

### Measured in `corvelle` (2026-12)
- `println` and script errors appear only with `+set developer_script 1`. A test without it proves nothing.
- "too many visible models (more than 2045)": thousands of grass models. `setCullFog` with a far distance (4700) removes everything behind it.
- A tank MG whose muzzle lies inside the tank's own collmap box never fires. Shorten the box in front of the muzzle.
- `self.enemy` is filled at spawn from 5000 u away. Stealth needs its own test: distance by stance, view cone, `bullettrace`, shots heard.
- Actors of stock scenes (chess, pissing) must not be deleted or killed in the loop: notify the scene's stop trigger first.
- `giveweapon` with both slots full stops the game. The use key can pick up a gun from the ground in the same moment: check the slot in the
  same frame as `giveweapon`.
- More than ~40 traces in one frame gives "potential infinite loop": add `wait (0.05)`.
- `getsubstr` and `array_combine` do not exist in CoD1. `getweaponslotclipammo` does.
- Panzerfaust fires only when aimed: in a key test `cl_run 0` is aiming.
- Corner stones must be deeper than the wall is thick, otherwise a see-through slit stays between them (`caulk_check` missed it; pictures showed it).
- A car wreck with clip brushes still had 11 path links through it. Add a `script_brushmodel` (`spawnflags 1`) and `disconnectpaths()` at start.
- An MG on a window needs an OPEN window and 60 u of free floor behind it: no curtain, no bed.
- A check that can never fail is worthless (`bulletsInClip < 0`): provoke each check once.

### Measured in the correction round of `corvelle`
- **Built-in entity keys do not accept `undefined`**: `targetname = undefined` and `favoriteenemy = undefined` stop the script ("cannot set entity
  builtin key/value to undefined"). Use another name; do not set `favoriteenemy` when you must clear it later.
- `getplayerangles ()` does not exist in single player. `level.player.angles` holds the view direction.
- Comparing with a variable that another thread sets to `undefined` fails ("pair has unmatching types"): `isdefined (x) && x == y`.
- `disconnectpaths ()` on a `script_brushmodel` without `spawnflags 1` stops the script. This holds for fences, ruins and wrecks too.
- `useanimtree` from a script works only for trees up to 32 entries. A small `animtrees/<name>.atr` with one animation name per line is enough.
- **A truck's body follows its path about 200 units behind.** For an exact final direction end the path with a counter-curve, then read place and
  angle from the log. A longer straight or a slower speed did not change the angle.
- A stop that starts 150 units before the last node ends about 30 units short of it: slow down to 9 at 250 units, stop at 48.
- Resampling a path with a fixed step drops the last point. Append the wanted end point yourself.
- Some effect names mislead: `fx/cannon/woodplank.efx` is a ball of fire. `fx/impacts/woodhit_small.efx` + `fx/impacts/dusty_emlite.efx` fit a broken
  fence. Look at each effect in a picture before you keep it.
- A man who must reach a spot under fire needs `pathenemyfightdist 0`, or he stops half-way and fights. Give the old value back afterwards.
- Never read the `.bsp` while a compile runs: q3map deletes it first, and the light and the paths come later.
- Widening a stair or moving a table invalidates guard positions that were right before. Read the bake log's `in solid` lines after each layout change.
- **A destroyed tank hung 80 units in the air. The cause was my own solid brush, not the stock animation.** Moving a solid `script_brushmodel`
  into a vehicle makes the engine push the vehicle on top of it, even after `freevehicle ()`. `linkto` and `notsolid` do not work on vehicles.
  The stock wreck needs no brush: measured, a player dropped on it stands 118 above its origin and the wreck moves 0.
- **`_panzeriv::init_noattack ()` already calls `_panzeriv::kill ()`.** A second call runs the death twice. Its `shoot ()` never starts,
  because `kill ()` blocks before it: thread `_panzeriv::shoot ()` yourself.
- Stock look of a Panzer IV death: `metal_b`, `explo_metal_rand`, a small quake, `%PanzerIV_d` on the `_d` model, one black smoke puff.
  **It is not enough on a camouflage tank** (corrected after a playtest, see "A tank must be seen to explode" below).
  End your own loops first (engine sound carrier, aim threads, tank MG).
- **Measure before you blame.** I first blamed the animation from a picture and "fixed" the wrong thing twice. One log line,
  `self.origin - old origin`, 3 s after the event found the real cause. Log the number first, then change one thing at a time.
- **A list from `getaiarray ()` is old after every `wait`.** A man who died meanwhile stops the script ("dead entity is not an object"). It
  shows up once in several runs. Read the list again after the `wait`, or test `isalive (ai[i])` before you use him.
- **A burning building needs smoke that is seen from the next yard.** Small fire effects vanish behind trees. Loop
  `fx/smoke/gigantor_lite.efx` (0.5 s) low inside the ruin, plus flames at the windows. Take the picture from where the player stands afterwards.
- `obstacle_woodcord` has its foot 29 below its origin. Take the seat height of every model from its bounds, not from its origin.
- A picture taken in the first second after an explosion shows only fire. Take another 3-4 s later and log how far the wreck moved.

### Measured in the last-stand round of `corvelle`
- **"The tank burns but never becomes a wreck": it never died.** `dodamage (200000, origin)` hardly touches a `script_vehicle` (measured: health
  100000 -> 99000), so `"death"` never comes and stock `_tank::kill` waits for ever: no wreck model, no death animation. Kill it like dawnville:
  `radiusDamage (tank.origin, 2, tank.health + 5000, tank.health + 5000)`. Check with a log line: health below 0 **and** `self.model` is the `_d` model.
- **Wreck model:** `vehicle_tank_PanzerIV_camo_d` has almost the same skin as the live camouflage tank. `vehicle_tank_PanzerIV_d` is the burnt one:
  precache it and set `self.deathmodel` before the kill.
- **Stock kill ends in `freevehicle ()`, about 0.4 s later. That ends every thread that runs on the vehicle** and script references become
  undefined; the wreck stays visible and solid (top 128 above its origin). Start fire, damage and later steps with `level thread`, and pass the
  place and angles, not the vehicle.
- **Look of the explosion:** `explosion1.efx` at +78 and `tank_explosion.efx` at +104 at once, a second `explosion1` over the engine 0.35 s later,
  `earthquake`, sound. Then `fx/fire/fireheavysmoke.efx` over the engine (+58) every 0.2 s and behind the hatch (+96) every 0.4 s,
  `firesmoke_col2.efx` every 0.6 s. Effects never move the wreck; only a solid brush does.
- **A tank gun that destroys a building:** stop the tank, `setturrettargetent`, wait for `"turret_on_target"` (with a time limit), 1-2 s of aiming,
  `notify ("turret_fire")`. The building goes down after `distance / projectileSpeed` (`weapons/sp/PanzerIV_Turret`: 10000), with fireballs at the
  hit point of a `bullettrace` from `tag_flash`. A fixed delay while the tank drives looks unrelated to the shot.
- **Fire played every 0.5 s and high above the deck floats in the air as separate balls.** Play it low and every 0.2 s.
- `metal_b.efx` throws `xmodel` chunks. In a dense map it went over the limit of 2045 visible models: set `self.deathfx` to an effect
  without models before the kill.
- Read the `.efx` (it is text: count, life, size, model) before choosing an effect by its name.
- **`allowstand (false)` + `allowcrouch (false)` on a linked player ends the game**: "All stances disallowed for linked player". Before you throw the
  player to the ground, check that no scene or camera has linked him.
- `++` works on an int only. `n = 1 + randomfloat (1); n++;` stops the script. Write `n += 1`.
- A cover node needs its centre about 35 units from the outer wall plane. 7 units closer and the bake says `in solid`, and nobody ever
  stands there. Read those lines: the audit tool only calls the node "unlinked".
- **Run home under fire:** `pathenemyfightdist 0` until the man is inside, then the old value. Without it 1 of 6 was in the house after 14 s, with it
  3 were in after 14 s and all 6 before the last shells fell.
- `gsccheck.py` takes the `Main` folder first. "0 files, 0 errors" means that it checked nothing.

### Measured in `beaurepaire` (chateau-style rescue)
- **Own truck kills friends.** A `script_vehicle` on a path crushes whoever stands on its lane: `onunde` test (forward < 215, side < 85) for the
  player AND for friendlies, stop, push the men sideways with `setgoalpos`. Near the truck give friendlies a health bonus and take it back later, or a
  mortal hero dies in one hit and the mission fails for no visible reason.
- **A vehicle does not drive on its nodes.** It cuts corners by 40-70 units. Log `origin` and `angles` every 0.1 s in the test, then test the hull
  (258 x 92) against the solid brushes of the .bsp. A check on the node polyline passed while the truck went through the gate wall.
- **Mission end:** `cinematic` + `missionSuccess (next)` can leave a black screen. The last map of a chain calls `missionSuccess ("credits", false)`.
- **Every `&"MAP_..."` string needs `precacheString`** in `main ()`; without it the game stops when the text is first shown. Let the build script fail on it.
- **`teleport` is refused** while the player sees the man or the goal. A scripted scene that waits for an arrival needs a second way: link the man to a
  `script_origin` and `moveto` his start point, then `unlink`.
- **A hero with a "scene" flag never follows again** when nobody clears the flag at the end of the scene. Clear it in the last line of every scene.
- **Nodes:** a node that overlaps more than two others, or sits twice on one point, stops the map from opening. Test the distance in the generator.
- **Small undersides (arch, lintel) bake black.** Put a weak light near the floor in front of them. A door texture that contains an arch needs a leaf cut
  along the arch and fixed stone in the corners; a square leaf looks half open.
- **Unarmed man:** `hasWeapon = false`, `weapon = "none"`, `PutGunInHand ("none")` is not enough: he runs as if he held a rifle. Stock `ship` also sets
  `run_noncombatanim` / `walk_noncombatanim` to `%unarmed_run_officer` and `standanim` to `%unarmed_standidle_officer`. In combat state set
  `anim_combatrunanim` too, save the old value, and put it back when he takes the weapon.
- **Coplanar pairs:** faces that look down under the ground are harmless. Read only the pairs with another normal or two different textures.
- **Men stuck on a stair when a fight starts:** they stop to look for cover there and block everybody behind them. A man who is not on the player's
  floor (z difference > 75) keeps following and takes cover only after he arrives.
- **A gap without a node splits the yard:** a 140 unit passage between a hedge and sandbags had no node; soldiers walked 900 units round it. Compare the
  network distance with the straight distance for all node pairs closer than 330 (`gecis.py`, `gecis_dis.py`).
- **"Catch up" points must be on the right side of the building**, or the man is sent back into the house again and again.
- **The game takes at most 32 `+` commands.** The rest is dropped without a message, `devmap` too. Put extra `set` lines into the exec'd cfg.
- **PowerShell names ignore case:** a new parameter `$Cfg` destroyed the `$cfg` backup of the player's config. Compare the hash of `config.cfg` before and after.
- One unexplained start error remains (`getent (...) disconnectpaths ()` undefined twice after a full build, then 0 in all later starts): guard such calls.

## Picture defects that no source file shows (measured in `valmont`)
- **One stretched ground triangle with the wrong material.** Nothing is wrong in the `.map`: q3map rotated the vertex data of a split terrain triangle.
  Two cells of a whole map were hit and had been there for several versions. `terrain_uv_fix.py map.bsp --fix` between q3map and flare.
- **A thin bright slit at the foot of a house wall.** The foundation under the wall is a brush that is all `common/caulk` and its top is 1-8 units above
  the soil, so the player sees through it. `caulk_check.py` misses strips that thin. Give every side face of a foundation whose top edge is above the soil a
  real material (123 faces on one map), and look at wall feet from 80 units away.
- **"The test passed" on a map without paths.** The bake step was refused because another copy of the game was open, and the scene tests still ended
  without script errors (the finale took 321 s instead of 177 s). The bake script must retry and print a loud line when it did not run; read that line before any test.

### Measured in the correction round of `beaurepaire`

- After a scripted animation an AI can stand 0.3 units inside the floor and never walk again. Trace down after every `anim_single` and lift him 0.5 units.
- A goal point that cannot be reached gives no error: the man simply stays. If the same index fails in every run, the point is wrong, not the man. Use only points that were reached in a test.
- Random trees move when any road point changes (the generator rejects different samples). Keep escape routes, spawn points and the player's opening view as explicit "no tree / no bush" zones, and repeat the opening picture after every road change.
- `stand_shoot_auto` is a blend node of the animation tree, not a file; play `stand_shoot_auto_straight`.
