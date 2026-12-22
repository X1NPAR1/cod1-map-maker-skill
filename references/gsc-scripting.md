# GSC level scripting (CoD1)

## main() order (the same in eight stock levels)
```c
main()
{
    // 1. view and cvars, before _load
    setCullFog(0, 9500, .55, .58, .62, 0);        // night: setExpFog(.000005, .19, .15, .19, 0)
    // 2. level variables that modules read
    level.campaign = "american";
    level.mortar = loadfx("fx/impacts/newimps/dirthit_mortar2daymarked.efx");
    level.ambient_track["exterior"] = "ambient_dawnville";
    level.ambient_track["interior"] = "ambient_dawnville_int";
    // 3. characters
    character\foley::precache();
    // 4. load: level.player exists only after this
    maps\_load::main();
    // 5. modules that _load does NOT start
    maps\_panzer::main();   maps\_mg42::main();   maps\_treadfx::main();   maps\_truck::main();
    // 6. own tables
    maps\mymap_fx::main();   maps\mymap_anim::main();
    // 7. precache (models, items, turrets, strings)
    precacheturret("mg42_tiger_tank");
    precacheString(&"MYMAP_INTRO_PLACE");
    // 8. friendly chain BEFORE any friendly follows the player
    level.player SetFriendlyChain(maps\_utility::get_friendly_chain_node("10"));
    // 9. flags, then flow
    level.flag["flak1"] = false;
    thread flow();
}
flag_set(m)  { level.flag[m] = true; level notify(m); }
flag_wait(m) { if (!level.flag[m]) level waittill(m); }
```
`flag_wait` checks first because a notify is not stored: if it came earlier a bare `waittill` hangs.

## Language traps
- ASCII only, also in comments. Vector negation: `(0,0,0) - v`, not `(-v)`.
- Do not exist: `int()`, `foreach`, `ammoCount`, `bulletTracePassed`, `forceteleport`, `exitLevel` in SP,
  a point `trigger_radius`. `switch` works in stock modules.
- `waittill` in a loop needs a `wait` on **every** branch: "potential infinite loop" is fatal.
- `ai.angles = x` does nothing for actors: `ai teleport(org, ang)`.
- `ai.health = 0` is refused: `ai dodamage(ai.health + 50, org)`.
- `solid()/notsolid()` only on `script_brushmodel`; turning a brush needs `rotateyaw` + origin brush.
- `node.classname` and `self.name` are not usable at run time. Mark nodes with `script_noteworthy`.
- A `%anim` needs `#using_animtree("generic_human")` above the function.
- Strings for `setText`, objectives and `iPrintLnBold(&"X")` must be precached.

## Spawning
```c
spawners[i].count = 1;
guy = spawners[i] dospawn();                 // refused when the player sees the spot
if (maps\_utility::spawn_failed(guy)) continue;   // waits until the actor is ready
```
- `stalingradspawn()` ignores visibility. Use it only for spots you proved to be hidden.
- Actor pool about 48. `Actor allocation failed` makes **all** later spawns fail. Keep 12-16 enemies
  alive, refill from a queue, count **kills** and not living men.
- The spawner's `targetname` is copied to the soldier: `getentarray(name)` later returns both.
- `goalradius` and goals set in the spawn frame are overwritten: wait for `spawn_failed`.

## Friendlies
- `setgoalentity(level.player)` on an ally is **fatal** when the player is not on a friendly chain
  ("is following the sentient player that is not on a friendly chain").
- Chains: `trigger_friendlychain` (`script_chain`, `target`) at the player start and at every section,
  at least two linked nodes, never crossing a wall. `maps\_utility::chain_on/chain_off("20")`.
- Hero: `guy thread maps\_utility::magic_bullet_shield();`, end with
  `guy notify("stop magic bullet shield")`.
- `character\foley::precache()` only loads. Apply with `character\_utility::new(); character\foley::main();`

## Objectives, texts, end
```c
objective_add(1, "active", &"MYMAP_OBJ_FLAK", pos);  objective_current(1);
objective_position(1, newpos);  objective_ring(1);   objective_state(1, "done");
missionSuccess("nextmap", true);                        // or missionfailed()
```
- **Place / date / rank lines:** `_introscreen` only knows the stock level names. In your own map thread:
  `iPrintLnBold(&"MYMAP_INTRO_PLACE"); wait 2; iPrintLnBold(&"MYMAP_INTRO_DATE"); ...`
- Autosave names are also tied to stock levels; use `maps\_utility::autosave(n)` and test it.

## Debug helpers built into the stock scripts
`/set angles 1` prints position and angles; `chain 1`, `fallback 1`, `debug 1`, `debug_tankall`.
Build a `start` cvar block (see burnville) to jump to each section.
