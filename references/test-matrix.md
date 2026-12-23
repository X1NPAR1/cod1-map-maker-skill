# Test matrix: every playtest complaint, how to prevent it, which test proves it

Two finished maps came back from the player with long lists. Each row below was one of those complaints. Use the table twice: while planning
(column "Build it like this") and before the hand-over (column "Test", "Pass"). A row without a test result goes into the report as **not verified**.

## 1. Geometry
| Complaint | Build it like this | Test | Pass |
|---|---|---|---|
| Textures flicker, a sill lies inside another board | one board per sill, one owner per plane; let the generator cut or caulk one of two coplanar faces | `coplanar_check.py x.map`, before and after the caulk repair | 0 seen from outside |
| Roads lie on top of each other at a junction | see "Junctions" | picture from eye height in the middle of every junction, all four directions, plus one from 400 above | no edge visible |
| The well / cart / crate stands in the wall of the house | a footprint (box) for every building **with** roof, steps and wheel; every prop asks the distance to it | generator prints each prop closer than 20 to a footprint | 0 lines |
| A bed stands in the wall, a stair ends at a post, no room to turn | real model bounds from `xmodel_bounds.py`; landing at least 46 deep (player is 30 wide), 68 is comfortable | walk up and down every stair with real keys; look back from the top | not stuck |
| Spawn point inside a table, guard inside the stairs after a rebuild | test all points against furniture and brushes in the generator, and again after each layout change | bake log `Spawner at ... is in solid` | 0 for spawners that are used in place |
| The stream is a ditch with separate puddles, ends in the open, jumps over the bridge | **one** water height for the whole stream, bed at least 40 below it, ends bent behind hills or bushes, real arch under the road | pictures from both banks, from the bridge, at both ends | water visible under the arch, no end visible |
| You can walk out of the map | close the border curve (append the first point), let clip pieces overlap 14 at each corner | `border_check.py x.bsp --map x.map` | `border closed 0` |
| Invisible wall in the open | hedge, wall, steep bank or fallen tree on the whole border, extra bush at every wall / hedge joint | the same command, second part | only road exits with a barrier |
| Hedge looks solid from one side only | second row turned by 180 degrees for every hedge that can be seen from both sides | one picture from each side | leaves on both |
| Flat wooden boxes as cover in a field | hay cart, log pile, sandbags, low wall, stock `haystack` (radius 92, has **no** collision: add clip) | look at them from 200 | reads as an object |
| House, chapel or barn looks black | ambient `.11`, diffuse share `.5` for foggy sunrise; `.07` / `.4` left every shadow side black | pictures of the shadow side of each building | stones can be read |

### Junctions
- Every stock road decal is drawn with an offset towards the camera, so **a plate above the road ends does not hide them**.
- Give the strips a priority order. A strip fades (vertex alpha) where it lies within 50-140 units of the middle of a road with higher priority, and
  within 110-310 units of the centre of the junction, where it also narrows to 40 %.
- Below that one plate of packed dirt: full to radius 205, faded out at 355, in one patch.
- Use at least 11 vertices across a strip, or the fade shows teeth.

## 2. Weapons and machine guns
| Complaint | Build it like this | Test | Pass |
|---|---|---|---|
| Weapon in the hands while hanging on the parachute | `takeallweapons ()` before **and** after the link; give weapons only after the landing | picture in the air | no weapon |
| Unmanned MG42 points at the sky as if somebody held it | see "Resting machine gun" | picture of every MG with nobody near, inside and outside | lies on the sill |
| MG floats over or sinks into the sill | origin of `mg42_bipod_stand` about 2 below the top of the sill, floor about 42 below the gun | picture from the side | feet touch |
| MGs in the house stay silent | one manager thread per gun: nearest free man of the current side walks there, `useturret`, `_mg42::mg42_firing`; when he dies the next one | log `MG n used by <side>` | every gun by both sides |

**Resting machine gun.** The stock turret drops its butt when free (barrel up, about 70 degrees) and `setmode ("manual")` with a target keeps it level with
the butt in the air. Both look wrong. Hide the turret while `getturretowner ()` is undefined and show `xmodel/MG42_nobipod` lying on its side
(roll 90, yaw 76 off the window direction) on the sill. Swap the two in a 0.05 s loop. The turret stays usable while it is hidden.

## 3. Vehicles
| Complaint | Build it like this | Test | Pass |
|---|---|---|---|
| Destroyed tank keeps its engine and turret sound | end aim and gun loops, `clearturrettarget`, stop every loop sound, delete the sound carriers, then the stock death that ends in `freevehicle ()`. Do **not** set `nospawning`: stock `_tank::kill` then waits forever | blow each tank up while it drives **and** while its turret turns; look for live loops | none |
| Exploding tank hangs in the air, or a tilted second tank appears | only the stock death (`init_noattack` sets it up): no second `kill`, no own model, **no solid brush moved into it**. Effects are harmless | log `origin - old origin` 3 s after the hit; drop the player on the wreck and log his height; pictures 1 and 4 s after | moved 0; player stands about 118 above; tracks on the ground |
| Tank "only dies", it does not explode or keeps its intact model | kill with `radiusDamage`, never `dodamage`; `deathmodel` = the burnt `_d` model; fireballs above the hull, then low fire every 0.2 s from a `level thread` (`pitfalls.md`) | pictures 0.5, 3 and 9 s after the hit from the player's distance | fireball larger than the tank, later a burnt wreck with flames on the deck; log shows health < 0 and the `_d` model; `too many visible models` 0 |
| Building is hit, but nothing burns | flames at the windows, `gigantor_lite` smoke column from the ruin, fire sound | picture from the place where the player stands afterwards | smoke above the trees |
| Rocket flies through a moving tank | projectile speed is about 2800: test the path of the last frame against the tank's own box | hit each tank moving and standing | every hit counts |
| Truck drives through the fence | the fence in its way is made of single `script_brushmodel` planks (spawnflags 1) that fly off when the truck is near | picture at the moment of contact | planks fly, sound plays |
| Truck stops at the wrong place | last node = wanted place; the stop log prints place and angle | compare with the wish | 40 units, 5 degrees |

## 4. Soldiers
| Complaint | Build it like this | Test | Pass |
|---|---|---|---|
| The house is passive although Germans are in it | no `pacifist` / `ignoreme` once the fight starts; each man owns one window | count shots from the house before the door breaks | more than 100 |
| Squad runs behind the player instead of fighting | modes: attack from cover, storm, hold the house, follow; only 2 escorts follow | log the mode | no one follows in the attack |
| Men freeze in front of a closed house | **cover nodes inside a closed house are unreachable.** Keep them out of the cover list until the door is open, for both sides | list of men whose place did not change in 10 s although the goal is far | 0 for longer than 20 s |
| Player goes to the door early and nothing happens | storm starts when the outside is quiet **or** when the player comes within 480 units of the door: the squad comes fighting, a random man kicks | run both ways | door broken in both |
| The man who should kick never arrives | wait as long as he makes progress (30 units in 4 s), else next man; 4 tries, then the door opens anyway | log of the tries | door always opens |
| Friends stand around in the house they should defend | own `node_cover_crouch` at each window, `node_cover_left/right` inside **each door that was kicked in**; one man owns each door, the next free man replaces him; the second door gets its guard only after it is broken; MGs manned by men who are already inside | log the distance of each guard to his node, users of each gun, men inside every 4 s; picture from inside | guards 0-15 units, all guns used, all men inside |
| Enemies run away or stop before the final barrage | attack goes on and new men arrive until two thirds of the shells; shells aim at groups of enemies, never within 230 of friends, 260 of the player or on the house; the last ones hunt the rest | log shells, killed by shells, left | exact number of shells, 0 left |
| Soldiers vanish in view | delete only when the place is reached **and** the player cannot see it | test player follows behind | 0 visible deletions |
| Men beside a chess or idle scene shoot at once | scene actors get `"stop trigger"` before they are released | alarm the scene from both sides | they stand up, then fight |

## 5. Mission text and objects
- **No filler objective.** After the bag the next objective is the thing to do ("place the beacon"), not "reach the farm".
- **An object of a later step is hidden** and its trigger is off until its step starts (`hide ()`, `triggerOff ()`).
- Objects that belong to somebody lie beside that person (the bag beside the dead soldier). A dead body as a `script_model` cannot use the
  `generic_human` tree ("Cannot dynamically use an anim tree of size greater than 32"): put the one animation in your own `animtrees/<map>.atr`.
- Ask for every wish: *what does the player see one second before and one second after?*

## 6. The automatic player
1. It starts at any phase (`+set <map>_atla N`), so that a fix is tested in 2 minutes, not in 9.
2. It waits for **variables, never for a notify alone**. A notify that came one frame earlier stopped a whole run: 9 minutes lost.
3. It has a **stall guard**: if phase, spawned enemies, live enemies and place stay the same for 150 s it prints `TEST STUCK` and the run ends.
4. It plays each important scene **in every order a human can choose**: early at the door, late at the door, inside the chapel, behind the column.
5. It kills what a human would kill, with a delay, so that the enemy has time to act. It never kills scene actors.
6. The log carries numbers for each row above (shots from the house, users of each gun, place and angle of each stop, visible deletions).
7. `developer_script 1`; stop at the first `script runtime error` and read the call stack.
8. If somebody touches mouse or keys during the test, the run does not count.
9. **Delete the old log and pictures of a test before it starts.** The summary of an earlier run looks exactly like a result of the new one.

10. **The test player must stand where the mission needs him.** Mine waited in front of the house while the next step wanted him near the beacon:
    the run stood still although the map was fine. Ask first: would a human be here now?
11. **Run the whole mission more than once.** Errors that depend on who dies when appear in one run of several.

## 7. Order of the checks (about 3 minutes in all, side by side where possible)
1. Generator: footprints, furniture, coplanar faces, vehicle routes. 2. `map_lint.py`, `gsccheck.py`. 3. Compile, light, bake.
4. Together: `caulk_check`, `float_check`, `wall_check`, `vehicle_check`, `border_check`, `path_audit`, `lightcheck`. Wait until the compile is over: q3map deletes the `.bsp` first.
5. Picture tour: every place from the complaint list from the **same** position and angle as the player's picture, then all changed places.
6. Flow test by phases, then once from the first to the last line on the file that will be delivered.

## 8. "Do it like the stock game"
The player compares everything with the original missions. Before you build an effect, a death, a door or a vehicle scene of your own:
1. Find the stock function (`grep` in the extracted scripts) and read it **to the end**, with every function it calls.
2. Use it unchanged. Stop only your own additions (sounds, aim loops) before it starts.
3. Compare in the game: same model, same sound, same duration, nothing added.
4. Add something of your own only if the player asked for it or the stock function lacks something you **measured** (for example solidity).
