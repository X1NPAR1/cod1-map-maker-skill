---
name: cod1-map-maker
description: Build, script, compile and debug Call of Duty 1 (2003, CoD 1.x, IBSP v59) single-player maps end to end - .map generation, q3map/vis/flare, AI path bake, GSC level scripts, sound aliases and loadspec, .str files, flak panzers with crews, truck rides, Tiger tanks and the tank-hunter scene, friendly chains, objectives, speeches - plus measuring and cutting stock .bsp maps (burnville, dawnville, pavlov ...). Use whenever the user wants to create or fix a CoD1 / Call of Duty 2003 map, GSC script, q3map/flare compile, pathnode problem, or in-game bug in a CoD1 tools install. For Call of Duty 2 (iwmap 4, d3dbsp, iwd) use cod2-map-maker instead.
---

# CoD1 Map Maker

Turns Claude into a Call of Duty 1 single-player level designer and scripter. Everything here was measured in a real
CoD 1.3 + CoD Tools install: from seven custom maps, from the stock scripts in the paks, and by decoding the stock
`.bsp` files.

> **Golden rule: the tools lie by omission.** flare can stop without lighting anything, a bake can end without paths, a
> loop can wait for a notify that already came. Every phase ends with a measurement.

## References (read the one you need, do not guess)
| File | When |
|---|---|
| `references/lessons-first-time-right.md` | **Before planning any map:** mistakes of a finished city map, when to prevent each one, the order to work in |
| `references/test-matrix.md` | **While planning and before every hand-over:** each playtest complaint of two maps with prevention, test and pass mark; the automatic player |
| `references/planning-interview.md` | before a new map: questions, plan template, length budget |
| `templates/reinforcement_loop.gsc` | **Soldier loop ("asker dongusu")**: squad starts with N (default 7); whenever fewer than MIN (default 4) live, one man every 2 s spawns unseen nearby and runs to cover by the player |
| `references/enemy-spawning.md` | **When, where and how Germans spawn** in the stock levels (876 pairs measured): distance, hidden share, runs, refill, kill spawners |
| `scripts/spawn_study.py` | Measures those numbers for any .bsp, stock or your own |
| `references/build-order.md` | the order of work for a town, from brief to playtest |
| `references/stock-map-anatomy.md` | the quality bar: measured burnville / dawnville / pavlov, texture kits |
| `references/install-layout.md` | paks, folders, what lies where |
| `references/map-format.md` | brush syntax, special shaders, required keys, worldspawn values |
| `references/compile-pipeline.md` | q3map, vis, flare, bake; proofs and limits |
| `references/ai-paths.md` | nodes, cover, repair order, giving goals |
| `references/gsc-scripting.md` | `main()` order, language traps, spawning, chains, objectives, intro text |
| `references/stock-modules.md` | which entity keys start which stock system |
| `references/scripted-scenes.md` | flak crew, Tiger + tank hunters, truck ride, speech, survive-the-timer |
| `references/gameplay-patterns.md` | zones, timed defence, regroup ring, watchdog, pacing |
| `references/lighting-atmosphere.md` | stock fog, lamps, shadows, vclog |
| `references/assets-sound-strings.md` | loadspec trap, `.str` naming, model names |
| `references/bsp-reverse-engineering.md` | `.bsp` format, copying stock buildings |
| `references/testing-visual-qa.md` | gates, starting the game, screenshot tour, flow test |
| `references/pitfalls.md` | symptom -> cause -> fix |
| `references/quality-gates.md` | **Always, for every map:** checks to run, planting, solid vehicles, soldier behaviour, explosions, scenes, how to test |

## Scripts (Python 3)
| Script | Use |
|---|---|
| `scripts/bsp_inspect.py map.bsp [--box][--ents][--plan out.svg]` | measure any stock or own map |
| `scripts/bsp_topview.py map.bsp out.jpg [box]` | shaded bird's-eye picture of a map (Pillow) |
| `scripts/bsp_render.py map.bsp <Main> out views.json` | textured, lit pictures of a `.bsp` without starting the game (numpy, Pillow) |
| `scripts/map_cut.py in.map out.map --box ... --to ... --yaw ...` | cut stock houses, place them rotated, textures locked; also a library |
| `scripts/bsp_to_map.py map.bsp <Main> out.map` | rebuild a `.map` from a `.bsp` with solved texture positions |
| `scripts/path_audit.py map.bsp` | unlinked, unreachable, one-way and overlapping nodes |
| `scripts/bsplib.py` | library: brushes, triangles, entities of a `.bsp` |
| `scripts/map_lint.py file.map` | bad brushes, missing keys, broken targets, node budget |
| `scripts/gsccheck.py <Main> <map>` | unknown functions, wrong module paths, missing models/fx, names not in the map |
| `scripts/aliascheck.py <Main> <map> <gsc...>` | aliases that would raise "unknown sound alias" |
| `scripts/light_carry.py old.bsp new.bsp` | keep the light of props after `q3map -onlyents` |
| `scripts/lightcheck.py map.bsp` | is the map really lit |
| `scripts/float_check.py map.bsp` | walls, pieces and props that do not touch the ground (gate: 0) |
| `scripts/wall_check.py map.bsp boxes.json` | houses that lack a wall (gate: 0) |
| `scripts/caulk_check.py map.bsp [--json f]` | caulk / nodraw faces the player can see (gate: 0) |
| `scripts/coplanar_check.py x.map` | visible faces of two brushes on one plane: flicker, nested boards (gate: 0) |
| `scripts/terrain_uv_fix.py map.bsp [--fix]` | stretched, wrong-material ground triangles made by q3map; run after q3map, before flare (gate: 0) |
| `scripts/border_check.py x.bsp --map x.map` | can the player walk out; invisible walls in open ground (gate: closed, only road exits) |
| `scripts/vehicle_check.py map.bsp` | vehicles that soldiers can walk through (gate: 0) |
| `scripts/prop_drop.py map.bsp <Main> [--json f]` | how far each prop must move to stand on the surface below it |
| `scripts/xmodel_bounds.py` | real foot and size of a model |
| `scripts/prop_rest.py` | how each prop rests on its support |
| `scripts/cover_study.py map.bsp [out.json]` | how every cover node sits against the geometry (numpy) |
| `scripts/cover_place.py map.bsp out.json` | finds cover positions by the stock rules (numpy) |

## A level is these files
```
maps/<map>.map  .bsp                     geometry, light, visibility, paths
maps/<map>.gsc  <map>_anim.gsc  <map>_fx.gsc
soundaliases/<own name>.csv              own rows (in a pk3)
localizedstrings/<lang>/<word>.str       in localized_<lang>_pakN.pk3
levelshots/<map>.dds
```

## Workflow
0. **Plan** (plan mode for a new map): interview, wishes mapped to stock functions, plan with gates, approval.
1. **Measure the model map** with `bsp_inspect.py`: size, texture kit, node spacing, prop counts, exact entity keys.
2. **Parts:** cut stock houses with `map_cut.py` from `Main/maps/dawnville.map` (original source, ships with the CoD Tools).
   Hand-built box houses never pass next to them.
3. **Generate** the `.map` from Python (never by hand and generator both). Compute each z from the real ground triangle.
4. **Lint**: `map_lint.py` 0 errors.
5. **Compile**: q3map -> vis -> flare -> bake, each with its proof. Bake log: 0 `in solid`, 0 `no connections`; `path_audit.py`: 0 unreachable.
6. **Script** on the stock skeleton; `gsccheck.py` and `aliascheck.py` 0 errors; one normal load.
7. **Pictures** of every place, inside and outside: first `bsp_render.py`, then in the game. Look at each one; fix; repeat.
8. **Flow test** with an automatic player: last line reached, counts equal the brief. Test phase by phase, then once from start to end, and play
   each scene in every order a human can choose (`references/test-matrix.md`, section 6).
9. **Hand over**, take the user's list, fix every item, repeat the gates.

## Hard rules
### Map
- Run every gate in `references/quality-gates.md` after each geometry change: no missing walls, bare faces, floating pieces or walk-through vehicles.
- Plant the map: grass at walls and in yards, shrubs, trees inside and outside the border. Bare ground is an unfinished map.
- Nine numbers after the shader on each face. CRLF. ASCII. Convex brushes only.
- Alpha cards never seal the map: caulk shell behind them. Caulk never on brush entities.
- `misc_mg42` needs `weaponinfo`, `script_vehicle` needs `vehicletype`, a scripted door needs `spawnflags 1`, a `trigger_use`
  needs an origin brush.
- Player border: bent, short `clipplayer` pieces 168 high; the view closed by terrain, tree-line cards and fog.
- Walls are tidy: straight, aligned to one grid, one height, following the ground without steps, unbroken from corner to corner. A gap is a
  road or a gate about 120 wide with a pillar on both sides. No half-height ends, no loose short pieces.
- Put MGs, lamps and crates on measured heights. Compare the picture, not the number, before you call it done.

### AI
- Attackers move from cover to cover, facing the player. Friends change cover only when hurt or flanked. 1-3 Germans in every house.
- Explosions damage everybody by distance, shielded men included.
- Nodes 64-128 u apart (stock median 67), every fourth a cover node, at most 2048.
- **Cover paths are part of every map, never optional.** Before a map is shown: `node_cover_left/right` at every building corner, doorway
  and wall end; `node_cover_stand/crouch` on both sides of every low wall, sandbag, log pile and sill; plain `node_pathnode` between them and
  behind each group. Checklist in `references/ai-paths.md`, "Cover checklist for every map".
- Troops that land or arrive do so away from the objective and come in from wall to wall, holding a cover node on each row.
- Every loop that gives goals must notice when nothing moves and give up.
- Keep 12-16 enemies alive, count kills, never retry a failed `dospawn` in a tight loop (actor pool about 48).
- Friendly chain before any `setgoalentity(level.player)`.

### Script
- **Stock first.** Read the stock function to the end and use it unchanged before you build your own effect, death, door or vehicle scene.
- **Never move a solid brush into a vehicle**: the engine lifts the vehicle. Stock wrecks are solid by themselves.
- **A destroyed tank must visibly explode and turn into its burnt `_d` model:** `radiusDamage`, not `dodamage` (`references/pitfalls.md`).
- **Gates, cell doors, scene props: measure the stock brush model and rebuild it 1:1** (`references/lessons-first-time-right.md` 7).
- **Men in a truck are linked twice** (again 0.5 s later, zero offset); the driver never gets out.
- **Spawn men where their animation starts**; from far away they slide to it for seconds. A gunner in a truck is linked to a seat tag and re-aimed by `animscripted` at that tag (lessons 8).
- **More than 2048 nodes = no paths saved, with a clean-looking audit.** Search the bake log for `PATH_MAX_NODES` (lessons 8).
- **A defended house has a guard at every broken door**, a man at the windows and at each MG. Log it, look at it.
- Read `getaiarray ()` again after every `wait`; a dead man in an old list stops the script.
- **Measure before you blame:** log one number, change one thing, measure again.
- `level.player` exists after `maps\_load::main()`. Modules like `_panzer`, `_bombs`, `_mg42`, `_truck` must be started by you.
- Flags with every notify. A `wait` in every branch of every loop.
- Look up each function, alias, model and animation in the paks before you write it. Briefs invent names.
- Every scripted scene has a time limit and a fallback, so the mission can never lock.

## Communicating
- Report numbers and what the pictures show; say what was not tested. Length and fun need a human player.
- Do not push, publish or shut down anything unless the user asks for it. Stock geometry, scripts and sounds are
  Activision content: never publish them as your own files.
