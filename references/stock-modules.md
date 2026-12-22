# Stock modules: what the map must contain

## Started by `_load::main()` through keys (no script needed)
| In the map | Effect |
|---|---|
| trigger `targetname flood_spawner` -> spawners | respawning enemies until `count` ends |
| trigger `targetname friendly_wave` / `friendly_wave_off` | reinforcements up to `level.maxfriendlies` |
| trigger `script_killspawner N` | removes spawners with that number |
| trigger `script_autosave` | autosave |
| trigger `script_fallback` | axis fall back to the next line |
| trigger `script_exploder` | swaps `script_exploder` brushes/models, fx |
| trigger `ambient interior/exterior` | switches `level.ambient_track` |
| trigger `targetname friendly_chat` | subtitles + voice of the nearest friend |
| trigger `targetname minefield` | mines |
| `script_model` with `script_fxid`, `script_fxcommand`, `script_delay` | looping fx (all three keys) |

## Must be called by the level script
| Module | Call | Map needs |
|---|---|---|
| `_mg42` | `maps\_mg42::main()` | `misc_mg42`; node with `target` = gun, `script_mg42 1`; spawner `targetname mg42` -> node |
| `_bombs` | `init()` before, `thread main(objnum, text, "name")` **at start** after `_load` | `trigger_use` (with origin brush) -> bomb model -> object with `script_flaktype` |
| `_flak` | `main()` | `script_model xmodel/turret_flak88`, crew spawners of 3+ |
| `_panzer` | `main()` | flak panzer, see `scripted-scenes.md` |
| `_tank`, `_tiger`, `_panzerIV` | `main()`, `tank maps\_tiger::init()` | `script_vehicle`, vehicle nodes, `targetname tankspawner` x3 for the crew |
| `_truck` | `main()` | see `scripted-scenes.md` |
| `_mortar` | set `level.mortar` first | `targetname mortar` origins |
| `_wood`, `_treefall` | `main()` | `wood_splinter`, `treetrig` |
| `_treadfx` | `main()` before vehicle modules | - |

A silent system is nearly always a module that was never started, or started too late.

## Known defects in the stock code
- `_truck`: seat 8 leaves from `tag_guy07`. `attach_guys` uses `dospawn`, which fails in view.
- `_spawner::trigger_spawn`, `use_for_ammo` and `_personality` tension sounds return at once.
- `animscripts/grenade_return_throw.gsc` can die on an undefined grenade.
- `_tank::quecheck` guards `enemyque` only with `isdefined`: clear it with `undefined`, never `[]`.
