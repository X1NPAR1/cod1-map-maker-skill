# Gameplay patterns that hold up in a playthrough

Code is GSC for CoD1. Every loop has a wait, every wait has a way out.

## 1. Zone spawning on approach
A zone = one trigger, its spawners, a leave condition. Spawn when the player is 900-1500 u away and can not see the
spots, delete the spawners afterwards, count kills yourself.
```c
zone(name, need)                                  // need: dead men before the zone counts as clear
{
	trig = getent(name + "_trig", "targetname");
	trig waittill("trigger");
	level.zone_dead[name] = 0;
	sp = getentarray(name, "targetname");
	for (i = 0; i < sp.size; i++)
	{
		while (getaiarray("axis").size >= 14)     // live budget
			wait 0.5;
		guy = sp[i] dospawn();
		if (isdefined(guy))
			guy thread zone_death(name);
		wait 0.1;                                  // never spawn a whole zone in one frame
	}
	end = gettime() + 150000;                     // way out: nobody can hide for ever
	while (level.zone_dead[name] < need && gettime() < end)
		wait 0.5;
	level.flag[name + "_clear"] = true;
	level notify(name + "_clear");
}
```
- `dospawn()` returns undefined when the player sees the spot or something stands there. Retry later, from another spot,
  at most a few times. `stalingradspawn()` ignores sight: only for places the player can not see.
- The stock `flood_spawner` trigger refills by itself (`count` on the spawner, `script_delay_min/max`), 5-9 s after a
  death. Good for a street that has to feel busy until the player crosses it.

## 2. Timed defence ("hold for 90 seconds")
1. Announce it by voice, then start the HUD clock. 2. Refill to 10-12 live men from at least three directions, spots
sorted by distance to the player and out of sight. 3. Give each man a goal inside the ring, not the player himself; one
in three gets `setgoalentity(level.player)`. 4. Clock at zero: set the stop flag **first**, then remove spawners. 5. Kill
count loop with a deadline: after 60 s send the rest to the player, after 120 s remove men that have not moved.
6. Only then start the next scene. Check afterwards: no spawn after zero.

## 3. Regroup / speech ring that can not lock
One man who can not reach his place stops the ending of the mission. The ring therefore:
- gives each man his own node; stops every other thread that hands out goals (use one notify that all of them `endon`);
- after 8 s without progress teleports a man the player can not see; repeats that every 2 s;
- after 25 s only asks for two things: the speaker is there, the player is within 300 u;
- shields everybody (`magic_bullet_shield`) and clears the area of enemies first.

## 4. Stuck watchdog
Every 5 s compare the positions of friendlies with a goal. Less than 24 u in 15 s and more than 200 u to go: new goal
(nearest free node), then teleport out of sight. Without it a mission is one bad node away from a dead end.

## 5. Squad behaviour
- Friendly chain for walking with the player, `setgoalnode` for assaults. Never both at once.
- Bounding: half of the squad moves, half fires; swap when the movers arrive or after 6 s.
- Immortal men: at most two (the leader and one more). Everybody immortal looks wrong, everybody mortal empties the map.

## 6. Pacing of a 20 minute mission (a planning guide, not a measurement)
| Part | Share | Content |
|---|---|---|
| entry | 8% | ride or walk with dialogue, no fight, view over the goal |
| first contact | 12% | one MG, one flank route |
| three objectives | 50% | each with its own shape: yard, building floor by floor, open square |
| breathers | 5% | 15-20 s without enemies after every objective: ammo, health, one line of dialogue |
| finale | 20% | armour, clock, waves |
| ending | 5% | regroup, speech, music, fade |
Plan about 80-110 enemies in total, never more than 14 alive. Autosave after each breather, not in a fight.

## Soldier loop / asker dongusu (`templates/reinforcement_loop.gsc`)
When the brief says "soldier loop", "asker dongusu", "reinforcements" or "never fewer than 4 of us", use this without asking:
- 7 friendly soldiers at the start (leader included), minimum 4 alive, one new man every 2 s until 4 are alive again, for the whole mission.
- He spawns 350-1500 u from the player at a point the player cannot see (three traces: feet, chest, head) and with no German within 450 u, then RUNS to a
  free cover node 90-480 u around the player. If no hidden point is free, the loop waits and tries again; it never spawns in view.
- Scene actors (tank hunters) get `.sayilmaz = true` so they do not count. Stop it with `level notify ("asker_dongusu_dur")` before the ending.
- The generator writes the points: every ~400 u behind houses and walls, on ground that belongs to the main path network.

## Medkit drops (user rule: apply on every map unless told otherwise)
Every German that dies has a **25 %** chance to drop **medium** health (`item_health`, not `_small` / `_large`). Of those that drop,
**20 %** drop two and **80 %** drop one. `precacheItem ("item_health")`; start on every spawned man, MG gunners too:
```
health_drop ()
{
	self waittill ("death");
	if (!isdefined (self) || randomint (100) >= 25)
		return;
	count = 1;
	if (randomint (100) < 20)
		count = 2;
	for (k = 0; k < count; k++)
		spawn ("item_health", self.origin + (k * 22, k * 14, 12));
}
```
The player starts with full health and ammunition: `setnormalhealth (1)` and `givemaxammo`.

## Vehicle collision: `script_vehicle_collmap` (stock method, measured in 21 stock maps)
A `script_vehicle` is NOT solid by itself: the player walks through it. Never hide clip brushes under a parked truck and move them in by
script; that traps or launches the player. Every stock map that uses a vehicle model has one extra brush entity per **model**:
```
{ "classname" "script_vehicle_collmap"   "targetname" "xmodel/vehicle_german_truck"   <brushes around the world origin> }
```
The engine attaches it to every vehicle with that model, moving or parked. Brushes are in the model's own axes (x forward, origin 0 0 0).
- `vehicle_german_truck` (chateau `*143`), as `x0 y0 z0  x1 y1 z1`: bed floor `-145 -44 24  4 45 47`, sides `-145 40 45  4 45 90` and
  `-145 -44 47  4 -39 90`, cab `1 -44 4  51 45 92`, engine `51 -44 4  121 45 72`, axle `-105 -44 1  -61 45 24`, tailgate
  `-147 -39 40  -145 40 70`. Texture `common/clip_nosight` (bed) and `common/clip_nosight_metal` (cab). Leave the tailgate out when the
  player must walk out of the bed; with it a jump is needed.
- `vehicle_tank_tiger_camo` (dawnville `*137`): hull `-120 -88 0  136 88 64`, deck `-120 -72 64  104 74 86`, turret `-66 -52 86  78 54 124`,
  barrel `78 -6 96  252 10 114`.
- Place the vehicle in the map (`script_vehicle` + `vehicletype` + `model`) and `getent` it, as stock does. When it has parked and the riders are
  out, call `truck disconnectpaths();`.
- `tag_player` sits a few units BELOW the bed floor. Before `unlink`, compute the point on the floor (local z 50) and set the player there, or the
  player is stuck in the brush. Test it with real key input: stand, walk back, drop off, then try to walk in from outside.

## Intro text (stock `maps\_introscreen`)
Not `iprintlnbold`. Three `newHudElem` lines on black: x 320, y 260 / 290 / 320, `alignX "center"`, `alignY "middle"`, `fontScale 1.75`, `sort`
above the black one, controls frozen. Stock: text fades in 1.2 s, waits 1 s, black fades 1.5 s, then the text fades 1.5 s. Lines: place, date, time or name.

## Closed house, door kick and squad rush (stock `pathfinder::kickOpenDoor`, tested in `corvelle`)
The house door is shut until the squad arrives. When the player comes within ~380 u of it, the nearest squad member kicks it in and everybody rushes in.
- Door: `script_brushmodel`, `spawnflags 1`, `common/origin` brush on the ROOM-SIDE corner of the opening. Script: `disconnectpaths()` at level start;
  on the kick `connectpaths()`, `playsound ("wood_door_kick")`, `rotateyaw (+-170, 0.8)`. The leaf ends flat against the inside wall.
- Scene spot: `node_scripted` in front of the door, 16 u outside the leaf, on the door's centre line, looking at the door (stock distance).
- `%chateau_kickdoor1` / `%chateau_kickdoor2` (animname `generic`): `anim_reach`, `anim_single_solo`, then `waittillmatch ("single anim", "kick")`.
  Give the kicker `magic_bullet_shield` and a 15 s limit; after it the next nearest man tries. The door must open in the end in every case.
- Every other way in is shut too: the back door (opens at the same moment) and the ground-floor windows (a 38 u sill can be jumped): one
  `script_brushmodel` of `common/clipplayer`, deleted on the kick. Bullets still pass.
- The others line up left and right of the door, then each gets his OWN room (hall, kitchen, living room, store, two upstairs).
- 3-4 Germans wait inside, spawned unseen, `pacifist` + `ignoreme` until the kick or until one is hit.
- **Path bake:** the baked links must go through the doorway. Hide closed doors during the bake: change the class name in the .bsp entity text
  to another word of the SAME length (`scrapt_brushmodel`), bake, change it back. The path data stays.
- No shrub or tall weed within 140 u of the door: it hides the scene.

## Tank cannon: rare and fair
`init_noattack()` never starts the gun loop: `thread maps\_panzeriv::shoot()`. Every 13-21 s: aim at a `script_origin` 270-390 u beside the player
(`setturrettargetent`), check with a trace that the shell lands more than 235 u from the player and 215 u from friends (blast radius 200), wait 3.5 s for the
turret, `notify ("turret_fire")`, then aim at the player again. No shot from beyond ~2300 u (it would come out of the fog).

## Vehicles arrive by road
A truck uses the same road as the tanks, from the far end to its stop, and stops ON the road. Two stops on one road need 800 u between them.

## Patterns from `beaurepaire`
- **Follow brain (squad behind the player):** the player drops a breadcrumb every ~50 units; man *n* aims at the crumb *n* places back, so the file goes
  through doors instead of pushing into walls. In combat each man takes a cover node near the player that no one else holds. Measured: six men stay with
  the player and stand 50-250 units away 3 s after he stops. In a narrow scene (cells) hold the squad back until the scene is over.
- **Mortal hero (Price):** 1000 health, no regeneration, one hit capped at 150, `ignoreme` + `pacifist` while he moves or hides, short fire from cover only.
  Test both ends: he survives the defence, and his death fails the mission.
- **Stock bomb door (chateau):** needs its geometry. Wall 32 thick beside the door for the man on the right, and a second arch 92 units behind it for the
  other man. Without them one stands in the wall and one hides behind nothing.
- **Prisoners:** they sit in the stock idle, the player opens the inward door, 2 s later they stand up with the stock "get up", run unarmed to the weapons at the
  wall, then join. Scene pictures: empty hands, weapon still at the wall.
- **Truck finale:** use trigger on the bed -> player first -> heroes climb in -> drive. Riders fire while they see an enemy and crouch 2.5 s after the last one.
  Everyone else falls back along the road and leaves in four directions into the forest.
- **Camera and scene tests always start with god + noclip + notarget.**

## One closed district per objective (measured in `valmont`)
Playtest complaint: "I do not know where to go or whom to kill; I reached the third flak early, blew it up, and got its objective afterwards."
Cause: every area was open to every other one, all bomb triggers were live from the start, and garrisons spawned in every house near the player.
- Close each objective area with straight, full-height, unbroken walls and give it ONE gate. Put a player clip above the wall. Keep houses off the wall line:
  a house on the line is a passage (a school front had doors on both sides), so run the wall in front of it.
- Prove it: links between zones with the gates shut must be 0. Test node pairs across the zone border, not only a picture.
- The gate is the first half of the objective: star on the gate + "go to the gate" text, a squad man kicks it (`chateau_kickdoor1`, 14 s fallback), then
  `objective_string` / `objective_position` move to the real target. Later bomb triggers stay `triggerOff()` until then.
- One function `zone(origin)` in GSC and the same in Python. Germans, garrisons, reinforcements and covers are all filtered by it.
  Otherwise men spawn behind closed gates or take cover on the wrong side of a wall.
- "Kill everybody" objectives: move the star to the nearest living enemy of the zone and change the text when under six are left.
- Bake paths with the gate leaves hidden (rename the class in the entity text) and place five nodes through each gate opening.
- Stock flak crews have 1 health: keep them ignored and at high health until their gate is open.
- When a rework removes old walls, diff old and new geometry by area. Cover walls next to a vehicle finale were lost that way and the user noticed.

## Roads, walls and gates must agree (measured in `valmont`)
Playtest complaint: "the road curves or runs straight, but a wall stands on it, and the road lies diagonal". Walls were added after the road was drawn.
- When a wall line crosses a road, move the ROAD points and the gate together: the road passes the opening at 90 degrees (+-10) through its middle
  (+-20 units), straight for at least 150 units on both sides.
- The drawn road strip is narrower than the opening at the gate (half width 150 -> 124 for a 136 half opening). Otherwise it runs under the piers.
- Several road points per bend. Two long segments that meet at a corner look broken from every angle.
- Check in code, on the real strip width: road against walls, piers, houses, rubble and props (sandbags, lanterns, crates). Gate: 0 hits,
  except a barricade that is meant to stand there. Then take one top view per 500 units of road and look at every picture.

## Correction round of `beaurepaire` (measured)

- **Men in a moving truck bed must not run normal AI combat.** The aim/turn script fights the link and the man shakes. Link him to the seat tag, `pacifist`, and play only `animscripted` poses from the tag (`crouch_alert_A_idle`, `stand_aim_straight`, `stand_shoot_auto_straight`) with `shoot ()` calls. Keep one target up to 5 s, turn at most every 2.5 s and only above 25 degrees. Measured movement against the bed: 0.001 units. Do not use `crouchhide2stand` there, its root moves 15 units.
- **A pick-up truck drives straight in and turns when it leaves.** One continuous path (in, park marker, loop, out). The engine steers about 300 units ahead of a bend, so keep 350+ straight units after the park marker, or it parks crooked. Log the track and test the hull.
- **Sentries stay asleep until seen:** `pacifist` + `ignoreme`, MG on `manual`. Wake them when the player has a clear trace inside 1300 units and looks at them for 0.6 s, is closer than 600 with a clear trace, or one of them is hit.
- **Yard defence:** friends stop following. Each one holds a cover node that faces the attack and is at least 190 units from the player; new node only when flanked or hurt.
- **No friend left in the house:** if a follower is on another floor or far away and gets no closer for 7 s, move him unseen to the last trail point the player cannot see; if none exists, to the exit hall. One man per 0.5 s, or two land on one spot.
- **Order gates:** switch triggers off (`triggerOff`) until their objective is active; spawn hostages at the blast, not at the first door.
- A man who must leave a cover node under fire needs `pacifist` until he arrives, otherwise he keeps fighting from the node.
