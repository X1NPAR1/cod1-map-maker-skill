# Scripted scenes taken apart (burnville, dawnville, carride, truckride)

## 1. Flak panzer with a living crew (burnville, `_panzer.gsc` + `_scripted_turrets.gsc`)
Map entities:
```
script_model   model xmodel/vehicle_tank_flakpanzer   target flak1_set   script_objective flak1
actor_axis_* x3 (spawners)   targetname flak1_set      target <pathnode they defend later>
script_model   targetname flak1_set  model xmodel/bomb_objective_incomplete  target flak1_use
trigger_use    targetname flak1_use  (with common/origin brush)
trigger_multiple targetname flak1_set                    (optional: crew starts here)
```
Script: `maps\_panzer::main()` after `_load`. It precaches, spawns **exactly three** crewmen and loops
`fireA/fireB` with ammo clips, muzzle flashes (`tag_flash_1/11/2/22`) and the blended loop sound.
- **Crew behaviour is built in:** every crewman has health 1 at the gun; the first one hit dies, the
  animation stops, the others get 250 health, drop the clip and fight at their `target` node.
- Bomb: F -> hint `SCRIPT_HINTSTR_PLANTEXPLOSIVES`, model becomes `xmodel/bomb`, 5 s stopwatch, flag
  `<script_objective>bomb placed`, explosion, dead model `_d`, `level notify(<script_objective>)`.
- Wait for the objective name, not for the crew. Declare `level.flag["flak1bomb placed"] = false` first.
- The guns fire upwards on their own. If they shall hit the street too, add your own tracer + damage loop.

## 2. Tiger that is blown up by two soldiers (dawnville)
```c
tank = spawnVehicle("xmodel/vehicle_tank_tiger_camo", "tiger1", "tiger", (0,0,0), (0,0,0));
tank attachPath(getvehiclenode("tiger_path", "targetname"));
tank maps\_panzerIV::init("mg42_tiger_tank");   tank startPath();
```
Precache first: `maps\_tiger::main_camo()`, `maps\_panzerIV::main_camo()`, `precacheturret("mg42_tiger_tank")`.
- **Machine gun only:** the main gun fires only at `tank.enemyque`. `turret_attack_think` leaves it empty
  without a `level.playertank`; never call `queadd`, never `notify("turret_fire")`. The coaxial MG is a separate
  `mgturret` in mode `auto_nonai`: `maps\_tankgun::mgon()/mgoff()`.
- `tank.nospawning = true` keeps the crew from climbing out; needed because the soldiers use the hatch.
- Anims (`dawnville_anim.gsc`): `gun guy`: run `tigertank_runup_gunguy`, idle `tigertank_waitloop_gunguy`,
  attack `tigertank_hatchopencloseandrun_gunguy`; `grenade guy`: `tigertank_runup_grenadeguy`,
  `tigertank_hatchopencloseandrun_grenadeguy`; tank: `tigertank_hatchopencloseandrun_hatch`. All on `tag_hatch`.
- Order: `anim_reach(run)` -> both `anim_single(run)`; the gun guy waits in `idle` -> `anim_reach(attack)` -> tank
  `setFlaggedAnim` + `anim_single(attack)` -> `badplace_cylinder` 3 s for allies -> run away -> `wait 3` ->
  `radiusDamage(tank.origin, 2, health+5000, health+5000)`.
- Shield both men (`magic_bullet_shield`), tank must stand still, no wreck or wall within ~200 u of the hatch.
- Keep a fallback: when the scene does not finish in N seconds, kill the tank by script.

## 3. Player rides in a truck (truckride, carride)
```c
truck maps\_truck::init();
level.player setorigin(truck getTagOrigin("tag_player"));
level.player playerlinkto(truck, "tag_player", (.1, .6, .9));     // view freedom per axis
truck notify("guyenters", driver);                                  // first guy is the DRIVER (tag_driver)
```
- Seats: 0 driver, 1-8 `tag_guy01..07`. `handle_attached_guys` uses `teleport`: fill the truck while the
  screen is black or before the player is linked.
- Driver animation `germantruck_driver_drive_loop` / `_sitidle_loop`; unload: `truck notify("unload")`.
- With real passengers do it by hand when seats must be exact: spawn, teleport to the tag, `linkto(truck, tag)`,
  loop the idle animation, on arrival `unlink` + jump-out animation.
- `_truck::kill` gives the truck 600 health and explodes it at the player's tag: use
  `life("nodeath")` or your own regen loop for the player's truck.
- Moving vehicles have no player collision. When it has parked for good, replace it by a static model + clip.
- Vehicle node chain ends in a node without `target`; departure is a second chain.

## 4. Talking scenes
`<map>_anim.gsc` fills `level.scr_anim[name][scene]`, `level.scr_face[...]`, `level.scrsound[...]`,
`level.scr_notetrack[name][n]["anime"|"notetrack"|...]`.
- Whole body + face + sound: `maps\_anim::anim_reach(guys, "finale", undefined, node)` then
  `foley maps\_anim::anim_single_solo(foley, "finale", undefined, node)`.
- burnville finale: `fullbody_foley28` with notetracks that start `burnville_foley_29a/b/c`, music
  `musicPlay("burnville_speech")`.
- One line while fighting: `guy animscripts\face::SaySpecificDialogue(undefined, "alias", 1.0)`.
- Pick lines from the subtitle column of `iw_voiceovers.csv`: the words must fit the situation. Copy the row
  under your own alias name with an empty loadspec (see `assets-sound-strings.md`).

## 5. Survive a timer, then clean up
1. HUD clock: `newHudElem()` + `setTimer(90)`. 2. Refill loop while the time runs (max 12-14 alive, spawn points
out of sight). 3. Time over: stop flag, delete spawners. 4. Loop until `getaiarray("axis").size == 0`; after 60 s
send the last men to the player, after 120 s kill stuck men. 5. Only then the next scene.
