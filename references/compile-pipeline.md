# Compile pipeline: q3map -> vis -> flare -> path bake

| # | Command | Proof that it worked |
|---|---|---|
| 1 | `q3map.exe -samplesize 32 <map>.map` | exit code 0, new `.bsp` and `.prt`, no `leaked`, no `not found`, no `MAX_` |
| 2 | `q3map.exe -vis <map>.map` | exit code 0, PVS lump grew |
| 3 | `flare.exe -sundiffusesamples 6 <map>.bsp` (`-Fast` while you work, final: `-Fast -sundiffusesamples 12`, see `lessons-first-time-right.md` 2) | `scripts/lightcheck.py` > 0 pages |
| 4 | `CoDSP.exe +set r_fullscreen 0 +set com_intro 0 +set g_connectpaths 2 +set developer 1 +set logfile 2 +devmap <map>` | console.log: `Saving paths done`; `.bsp` grew |

**Delete the old `.bsp`/`.prt` first.** Otherwise a compile that never ran looks successful.

## Lessons with numbers
- **flare takes the `.bsp`, not the `.map`.** Given a `.map` it exits early and the map is fullbright
  (night grass shines like noon). The stock pathfinder has 96 lightmap pages, a failed bake has 0.
- **`-samplesize`:** measured pages per 1000 surfaces: stock 25 (burnville) to 87 (dam). 64 gave 5 and
  black blotches on terrain; 32 gave 13 and no surface without a page; 16 hit `MAX_MAP_LIGHTING`.
- **`-sundiffusesamples`** 6-10, even numbers (tool docs). 4 gives ghost shadows.
- **`-vis -fast`** gives a coarse PVS: on open maps visible surfaces were culled (holes that show the
  sky). Use full `-vis`; fall back to `-fast` only if full vis crashes (0xC0000005 on some
  geometry), then check open areas in screenshots.
- Lightmap pages are 512x512x3. Older notes count units of 128x128x3 (16 units = one page).
- `-BaseDir` breaks the file system of flare; do not use it.
- `-MinLight r g b` sets a floor for night maps when lightmap pixels are crushed to black.
- 3500-4400 brushes: flare 12-60 minutes. A flare run that ends in one second did not run.
- `MAX_BRUSH_SIDES (128)` in flare: q3map merged many clip brushes. Do not import stock clip hulls.
- Never compile while the game is open: the bake is a second CoDSP and fails silently.

## Limits (measured)
| Limit | Value | Symptom |
|---|---|---|
| `PATH_MAX_NODES` | 2048 (all `node_*` together) | the map never loads |
| `MAX_MAP_ENTITIES` | 4826 compiled, 9434 failed | `num_entities == MAX_MAP_ENTITIES` |
| `MAX_BRUSH_SIDES` | 128 | flare stops, no light |
| one face | keep under ~1400 u | `Lightmap allocation failed` |
| lightmap | 16 MB | `MAX_MAP_LIGHTING exceeded` |

## Log patterns that must be zero after the bake
`com_errorMessage`, `in solid`, `no connections leaving it`, `Duplicate linking nodes`,
`not precached`, `script compile error`, `script runtime error`, `unknown function`,
`unknown sound alias`, `Actor allocation failed`, `potential infinite loop`, `!!!!!!!!!`, `^cError`.

`Duplicate linking nodes` and `no connections` are only warnings in bake mode but **fatal** in a
normal load. Always do one normal `devmap` load after the bake.

## Only entities or nodes changed: keep the light
`q3map -onlyents <map>.map` rewrites the entity lump and leaves geometry, light and visibility as they are (compared lump by lump).
It drops two things: the baked paths, and the key `lightingPrecalc` of each `misc_model` (props would turn dark or flat). So:
1. copy the old `.bsp`; 2. generator, `q3map -onlyents`; 3. `python scripts/light_carry.py old.bsp new.bsp`; 4. bake the paths.
About one minute instead of a full light run. Not allowed when a brush, patch or `script_brushmodel` changed (the model numbers move).
