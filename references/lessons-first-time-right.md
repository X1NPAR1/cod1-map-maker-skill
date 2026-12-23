# First time right: what a finished city map taught

Read this before planning a new map. Every row was a mistake that a player or a test found late. "Do it at" says when it is cheap.

## 1. Mistakes and what should have been there from the start
| What went wrong | What to do instead | Do it at |
|---|---|---|
| Houses with missing walls, open sheds in a town | choose closed houses; `wall_check.py` on every cut part before placing it | parts store |
| Floating walls, steps, props and trees | foundations and measured model feet in the generator, `float_check.py` + `prop_drop.py` | first compile |
| Bare brown ground inside and outside the border | planting pass as in `quality-gates.md` 2 | dressing, not after the playtest |
| Added plants and details no longer fit in the index limit | keep a budget: town at most 85 % before planting | plan |
| Player and soldiers walked through trucks, tanks, wrecks | collision map + cut path links for every vehicle and wreck | when the vehicle is placed |
| Dent in the road, player stuck on the truck, invisible wall on a bridge | drive and walk the whole route with real keys | first script test |
| Germans ran straight at the player, few men in the houses | cover-to-cover brain and 1-3 men per house as the base system | first enemy |
| Friends changed cover all the time (65 changes in the finale) | change only when hurt or flanked, 12 s minimum (15-24 changes) | first friend |
| Bomb and use area on the flak panzer stood crooked | copy the stock offsets in the vehicle's own axes | when the flak is placed |
| Tank hunters stood still, died in the blast or were out of step | section 3 | scene script |
| Listeners looked past the speaker, one line had no subtitle | face the speaker on arrival; test every line for sound and text | scene script |
| Player could leave the last fight | arena walls that turn solid | finale script |
| Pictures were taken from bad angles or by a drifting camera | section 4 | first tour |

## 2. Compile facts
- **Draw indices:** q3map stops near 262,144. A town at 261,500 still compiled, but then every new plant needs something else removed.
  Plan for 220,000 before planting and never pass 255,000 on purpose.
- **Final light:** `flare -Fast -sundiffusesamples 12` took about 2 minutes on a town and passed every picture. The same town without `-Fast`
  needed 30 minutes for stage 1 and stood at 0 % of stage 2 minutes later. Time the slow version on a copy first; do not start it near a deadline.
- **Light on a copy.** Compile the light on `<map>_v`, run `lightcheck.py`, then replace the real file. One "finished" run had 0 light pages.
- **Moving a prop after the light:** flare writes `lightingPrecalc` into each `misc_model`. Change only `origin` in the text of the lit entity list,
  then bake the paths again. An entity list from an unlit compile loses the light.
- **Overlay brushes** on the plane of a wall crash q3map ("triangulation failed"): offset 0.1-0.5 and merge neighbours.
- Give random plants their own seed. With a shared generator one new tuft moves every later object.
- Bake paths last, after every other change to the file, and audit the file that will be delivered.

## 3. Script facts
- **One spawner, one man per frame.** Scripts that share a spawner take a lock and wait a frame. Two MG gunners were missing because of this.
- **`dodamage (n)` costs a soldier 4 x n health.** Two hunters 400 units from the blast died until the value was multiplied by 0.25.
- **Every goal has a second choice.** A hunter whose cover could not be reached froze the finale: after a few seconds without progress take
  the next cover, then a free point, then go on with the scene.
- **Blast curve that felt right for a tank:** deadly inside 230 units, `380 * (750 - d) / 520` up to 750, nothing beyond.
- **Crew count:** in a timed defence count truck crews in the total.
- Disable covers that `path_audit.py` calls unreachable (other targetname), so that no script picks them.

## 4. Test facts
- **`noclip` drifts:** put the tester back on the spot in a loop, or he leaves the map and the test proves nothing.
- **Move the tester past scripted obstacles** (a road block) as a player would go, or the flow test stops there.
- **The use key, not a notify.** Only a real key press shows that a trigger can be reached.
- **Camera:** 200-400 units from the subject, eye height or slightly above, free line of sight, subject in the middle third. Look at each picture and
  take a bad one again.
- **Silence:** mute only the game process in the Windows mixer; do not touch the system volume. Windows remembers this for each program, so turn
  the sound back on (volume 1, mute off) when you open the game for the user.
- **After the last change:** the flow test belongs to a file. If the file changes later, run it again or write in the report that it was not run.

## 5. Order for the next map
1. Interview, plan with an index, entity and node budget.
2. Closed houses, wall check. Ground, roads, border, foundations.
3. First compile and all geometry gates. Fix now, not after dressing.
4. Vehicles with collision; drive and walk every route.
5. Planting inside and outside, gates again.
6. Nodes, covers, bake, audit.
7. Base systems: cover brain, garrisons, reinforcements, medkits, blast damage. Then the missions.
8. Scenes with fallbacks; one picture for each step.
9. Final light on a copy, bake, audit, flow test on that exact file, full picture tour.
10. Hand over with a list of what was measured and what was not.

## 6. What the second map (farm at a foggy dawn) added
Two maps, about sixty complaints from the player. These habits would have prevented most of them.

| Habit | Why | Do it at |
|---|---|---|
| Write a **scene card** for each event: place, trigger, who, what the player sees 1 s before and after, sound, what happens if he comes early, late or not at all | early arrival, hidden objects, objectives without a task and passive squads were all missing cards | plan |
| Name the **stock scene** each event copies and read its functions to the end | own versions of tank deaths, MGs, doors and mortars were replaced by the stock ones later | plan |
| Draw all **routes first**: player, squad, trucks, tanks, planes, stream; then place houses and props beside them | truck through fences, well inside the house, roads on top of each other | ground |
| Give every building a **footprint with roof, steps and wheel**, every room a list of furniture boxes | beds in walls, spawns in tables, stairs that end at a post | buildings |
| Decide for every wall opening: **open, glass, shutter or door**, and who shoots from it | windows beside a door or behind a stair made no sense | buildings |
| Hide the end of everything: roads, stream, hedges and flight paths bend or end behind trees; the sky box is taller than the planes fly | planes and soldiers vanished in view | border |
| Tune **light on one house, one tree and one patch of grass** before dressing the map; check shadow sides and grass against the ground | black houses, glowing grass | first light |
| Give the squad **modes** with a log line: attack, storm, hold, follow | men trailed the player or stood still | squad script |
| Build the **automatic player together with each scene** and let it start at any phase | late tests found blockers late | each scene |
| Keep a **request list** with the player's exact words and coordinates; tick a line only with a number or a picture from the same place | nothing gets lost in long lists | feedback |

### What makes a mission feel professional
- **Rhythm:** quiet, contact, fight, breath, bigger fight, release. No two loud scenes without 20-40 s between them.
- **A reason for every object.** The bag lies beside its owner, the rifle leans on the tree of the man who relieves himself, the crate stands where men would carry it.
- **Things react:** hit buildings burn, fences break, mortar holes stay, doors are kicked by a man and not opened by a script.
- **Nothing is empty and nothing is loud without a cause:** each house has a use, each sound has a source, and the source stops when it is destroyed.
- **The squad is seen doing its job.** It fights from cover toward the enemy, takes free machine guns, holds the house while two men go with the player.
- **The end is a scene:** the leader turns first, then speaks; men walk to the real end of the road; the fade starts before anything can look unfinished.

### Order of repairs in a correction round
1. Copy all sources to a backup. 2. Sort the list: geometry, light, paths, script, sound. 3. Geometry once for all points, then one compile, one light,
one bake. 4. Script points one by one, each with its short test. 5. Pictures from the player's coordinates. 6. The whole mission from the start on the final file.
7. Lessons into this skill, before the next map starts.

## 7. What the third map (moonlit prison camp, truck in, truck out) added
**Copy scenes from the stock level by measuring them, not from memory.**
- Read the stock scene's brush models before building your own door: the entity gives `"model" "*N"`, the models lump gives its brushes
  and surfaces (extents, shaders). The powcamp gate leaf is 89 wide with a wood frame, hog wire and a barbed strip, the cell door is a
  bar grille 64 x 108. A solid cell door lets the major's arm stick out of the steel: he chokes the guard *between the bars*.
- `gate_doorleft/right` open with `rotateyaw (150,.5,.3,0)` / `(-135,...)`, then swing back 15 / 10 degrees.
- Weapon from the floor: set `guy.weapon`, 1 s after the loop `guy maps\_anim::gun_leave_behind (guy, notetrack)`; the notetrack with
  `"attach gun right"` picks it up. Do not call `PutGunInHand` yourself in between.

**Men in a truck**
- `handle_attached_guys` links with the offset of that moment (`teleport` acts a frame later). Half a second later link every man again:
  `unlink`, `linkto (truck, guy.exittag, (0,0,0), (0,0,0))`. Without it the second boarding leaves them on the road.
- The driver never leaves: pass `nodriverunload = 1`, never hand him over a second time. After a talking animation give him back to the
  driver loop with `notify ("idlestop")`, then `notify ("idlereturn")`.
- Boarding while the fight goes on: walk to `getstartorigin (tag_climbnode ..., %germantruck_guyC_climbin)`, `linkto`, `animscripted`,
  wait for "end", then link to the seat tag. Only the named men board; everybody else keeps his squad brain.
- Turn the parked truck round only while the player is out of sight, and early (when he enters the target building), so that it stands
  ready on the way back.
- Before a chase remove everybody who is far away and unseen: the actor limit leaves the pursuers' truck empty otherwise.

**Doors and rooms**
- Put path nodes by construction in the middle of every inner doorway (threshold, 38 before, 38 behind) and of every outer door.
  A 30 u grid misses them and the room becomes an island. Draw the walkable area of each room once; a table across the aisle or a stove
  beside the doorway shows at a glance.
- One lock for "who kicks the door" must always be released: choose the man first, take the lock after.
- No spawn points inside buildings with closed doors.

**View**
- A forest road needs `setCullFog` as well at night: 2856 models, limit 2045 in view, far 5600 stays below 1700.
- The last ride: the road goes on for at least 3000 u after the fade begins, with two bends.
- Wheeled searchlights stand on the ground, never on a tower platform.
- Unlit bsp = full bright. Judge no picture before `flare` has run on that file.

**Testing beside a user who plays**
- Test window on the second monitor: `r_fullscreen 0`, moved by `SetWindowPos` with NOACTIVATE, focus handed back, low priority, muted.
- Take a picture only when the game window is on top at nine points of the screen (`WindowFromPoint`); otherwise private windows end up
  in the picture. Delete such a picture at once.
- `sed -i` on Windows turns CRLF into LF: change one line of a finished script in Python with `rb`/`wb`.

## 8. The big camp and the truck chase (what cost time, what worked)
**Limits that fail silently**
- `PATH_MAX_NODES` 2048 counts path, cover *and* scripted nodes. Above it the engine saves **no paths at all**, and an audit that only
  counts "no connections" reports 0 and looks perfect. Search the bake log for `PATH_MAX_NODES` and stop. Thin the grid by graph: drop a
  node only when its neighbours stay linked among themselves and another node stands within 125 u.
- Find interior nodes on a bsp *without* door models. With closed doors every room is an island.
- q3map crashes when the terrain is longer than 19,456 u on one axis (20,480 fails). Bend the road instead of lengthening it.
- A recompiled bsp has an empty lightmap lump and shows full bright. `-onlyents` keeps it. After a full compile run `flare`, or put the
  entities on the last lit bsp. Check the length of lump 1 before you judge a picture.

**Night outdoors**
- powcamp: ambient .09, sunlight .8, blue moon colour, pole lamps 300 `1 .8 .5`, fog `setCullFog (0, 4000, .115, .14, .185, 0)`.
- Trees keep the moon off the road, which turns black. Put a weak blue light (235, `.5 .66 1`) every 360 u over the road, 215 u up.

- Black walls behind the trees are tree curtains without light: one weak light (300) 230 u in front of each curtain near the road.
- `hurtgentallpine` and `hurtgendeadtree` have trunks that glow blue at night; use `tree_tallfir` and `pine`.
- Changing a model name in the generator shifts every later random position, nodes too. Rename at the very end, after all placing.

**Actors that slide across the map**
- `animscripted` moves an actor from where he stands to the anim origin over seconds. A man spawned 2000 u away was missing for 7 s while
  his voice was already playing. Set `spawner.origin` to the seat tag before `stalingradspawn`.
- **Gunner standing in a truck bed (stock truckride):** spawn him at the seat tag, `linkto (truck, tag, 0, 0)`, one `%crouchhide2stand`, then every
  0.1 s `animscripted (name, truck gettagorigin (tag), (0, yaw to target, 0), %stand_aim_straight)`. That holds him upright and turns him.
  - Never pass `self.angles`: the anim changes them, they feed back and he lies on his side (90, 0, -90).
  - Never pass `self.origin`: he stays where he spawned, two men end up in one spot with their legs in the cab.
  - `%crouch_aim_straight` and `%panzerfaust_crouchaim_straight` are upper-body aims, not whole poses. A carrier `script_origin` lags behind.
  - Seats: `tag_player` centre behind the cab, `tag_guy05/07` left row +27, `tag_guy06/08` right row -32.
- **Passenger who bobs up and down (Kubelwagen):** stock mixes `%wagon_passenger_idle` and `%wagon_passenger_idle_look`; at every change the head
  jumps 20 u up or down (measured with `geteye ()`). `notify ("jumpingout")` ends the stock loop; then loop `%wagon_passenger_idle` alone: 20-22 u, no jump.
- **Unarmed prisoner:** `PutGunInHand ("none")` alone is undone by the animscripts. Set `hasWeapon = false` before it and `true` at the pick-up.

**Doors that burst open (powcamp)**
- Two 56 wide leaves on the outer face, the German 24 behind and 24 beside the middle, `%chateau_kickdoor1/2`, leaves 178 degrees out in
  0.5 s and 20 back in 0.4 s. Not every house: some never open, some on the way in, some on the way back.
  Read section 9 before you write any door.

**A truck that chases the player's truck**
- Start hidden behind a bend and drive by distance: 52 mph beyond 1700 u, 38 beyond 1100, 28 beyond 760, 21, then 15 below 560.
- `notsolid ()` is a script error on a `script_vehicle`; `hide ()` works. For the crash show a `script_model` and hide the vehicle.
- Stock order when it is hit: engine smoke, `%germantruck_truck_losecontrol`, then the roll with the sound `car_roll`, then the wreck.
- Own passengers must not stand between the player and the pursuer: seats `tag_guy05/06` beside him, `allowedstances ("crouch")`.
- A target that only the player may kill: large health, wait for `damage`, subtract only when the attacker is `level.player`.
- Headlights are a small own `.efx` (sprite and light, life 110) played every 0.05 s. They make the pursuer visible at night.
- Save the game at the moment the player sits in the truck; the fatal shot comes seconds later.

**Automatic pictures without key presses**
- `setcvar ("cl_avidemo", "20"); wait (0.05); setcvar ("cl_avidemo", "0");` makes the engine write one TGA by itself, also without focus.
- The "click to start" screen: click while the last `cl_paused` in the log is 1, stop when it is 0. Never a fixed number of clicks.
- An automatic player that is shown as "OK" proves nothing about the player's bullet. Test one real shot with the attack key.

## 9. Houses, doors, follower, stars (from the player's own run of the camp)
**A door never opens because somebody came near.** This was the worst complaint: "every door I walk up to opens".
- Only a German inside breaks a door, and always outwards. No distance test may call the "open" function directly. No friend kicks doors by himself.
- Stock powcamp measured: the trigger lies 550-1320 u away from the door. The kicker is spawned at that moment behind the closed door,
  exactly on the kick node, and starts `kick door 1/2` at once; he does not walk to it. Use 900 u on the way in, 1200 on the way back.
- The kick position for one leaf: 45 u behind the door, facing out. For two leaves: 41 behind and 24 beside the middle.
- A door that opens outwards has leaf and hinge on the OUTER wall face. With the hinge on the inner face it swings through the wall.
- Fix the list before coding: which houses on the way in, which on the way back, which never. Test: log "door, distance, group" and count.
- Houses that never open get no Germans (they would fill the actor limit) and no cover nodes (friends would try to reach them and stand still).
- Everybody from the house comes out and hunts the player (`setgoalentity (level.player)`); he does not guard the house front.
- The prison door on the mission path obeys the same rule. A building the player must enter may also simply stand open from the start (user's choice for Ingram's cell block).

**Rooms and door fronts**: check with a script, not by eye. The camp had 55 faults.
- Keep free: the door width plus 6 u, 112 u deep behind double doors, 80 behind single ones, 70 on both sides of inner doors, 130 in front outside
  (lamp posts and sandbags stood there). Flood fill with a 17 u body must reach every door and room.
- Nothing stands free in the middle of a barrack; no kitchen stove in a bunk room.
- Beds: the pillow end belongs to the wall. `bed_bunk`: yaw 270 at the south wall, 90 at the north wall.
- Windows of closed houses are glazed or shuttered, never open holes.
- Nothing floats: a road barrier needs feet on the ground, posts and boards that touch them. Pieces that a truck breaks fall and stay on the road.
  `rotateto` is lost during `movegravity`: use `rotatevelocity` and set `.angles` after landing. Keep the tilt axis along the long side of the piece.

**A named companion follows smoothly** (measured: 48 of 52 s running at 190-223 u/s; before: far behind and stopping)
- Not with the cover-to-cover brain of the squad: it makes him stop and go.
- An ally with `setgoalentity (level.player)` ends the game ("following the sentient player ... not on a friendly chain") when the map has no
  friendly chain. Germans may do it. For allies: `setgoalpos (player)` again whenever the player moved 70 u, checked every 0.2 s, goalradius 130.
- `animplaybackrate = 1.2` (the engine gives each man a random 0.8-1.2; a slow one never catches up).
- `playPainAnim = false`: a man with the bullet shield otherwise falls and crawls (`run2crawl`) at every hit. That is the "stutter" the player sees.
- More than 420 u behind: `pacifist` and `ignoreme` true, he only runs. Closer than 260 u: both false, he fights. `pacifistwait = 0.05`.
- Log position, speed and distance every 2 s while the test player walks the real route.

**Stars on the compass**
- Only the objective given to `objective_current (n)` shows a star. With a side goal on the way, make it current first and the main goal afterwards.
- A brush trigger without an origin key reports (0,0,0): never use it as an objective position. Take the origin of the door model.

**After geometry changes** the light takes about 4 minutes. A time limit on `flare` leaves an unlit file: light a copy (`sa_gece`), carry it over, then bake.

**Cell doors** stay `notsolid ()` after opening. Making them solid again after some seconds traps whoever stands in the doorway.
