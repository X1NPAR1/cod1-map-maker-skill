# cod1-map-maker — Claude Code skill for Call of Duty (2003) single-player maps

A Claude Code skill that turns Claude into a working **Call of Duty 1 single-player level designer and scripter**. It covers the whole pipeline: `.map` geometry, q3map / vis / flare, the AI path bake, GSC level scripts, sound aliases, strings, flak panzer crews, truck rides, Tiger tanks and testing.

The rules in it were **measured in a real CoD 1.3 + CoD Tools install**: from eight custom maps, the stock scripts and the decoded stock `.bsp` files. Where something is advice rather than a measurement, the text says so.

> Companion agent: [cod1-map-maker-agent](https://github.com/X1NPAR1/cod1-map-maker-agent)
>
> For Call of Duty 2 there is [cod2-map-maker-skill](https://github.com/X1NPAR1/cod2-map-maker-skill).

---

## What it does

| Area | Coverage |
|---|---|
| **Stock quality** | Measured anatomy of `burnville`, `dawnville` and `pavlov`: size, node spacing, prop counts, texture kits, light and fog values |
| **Real houses** | Cuts buildings out of a `.map` and places them rotated with locked textures; rebuilds a `.map` from any stock `.bsp` |
| **Pictures without the game** | Renders a compiled `.bsp` with its real textures and lightmaps, so geometry is checked before the game is started |
| **Compile** | q3map, vis, flare and the path bake, each with a proof that it really worked |
| **AI paths** | Reads the baked network from the `.bsp`, finds unreachable nodes, and places cover nodes by the rules measured on 33 stock maps |
| **Scripting** | Level skeleton, stock modules and their entity keys, zones, timed defence, regroup scenes, watchdogs |
| **Scenes** | Living flak panzer crews, a truck ride with the player in the back, a Tiger limited to its machine gun, the two-man tank hunter scene, the closing speech |
| **QA** | Linters for maps, scripts and sound aliases, a visual checklist, an automatic play-through |

## Workflow it enforces

1. **Plan:** interview, every wish mapped to a function that exists, fallbacks and gates.
2. **Measure** the stock level that serves as the model.
3. **Generate** the map from cut stock parts and your own ground and roads.
4. **Compile and bake**, each stage with its proof.
5. **Script** on the stock modules; 0 unknown functions, 0 unknown aliases.
6. **Look** at every place, first rendered, then in the game.
7. **Flow test:** an automatic player reaches the end.
8. **Playtest:** the user plays and reports; every item gets fixed.

## Contents

| File | Topic |
|---|---|
| `SKILL.md` | Workflow, hard rules, index |
| `templates/reinforcement_loop.gsc` | Squad reinforcement script: men spawn unseen and run to cover |
| `references/planning-interview.md` | Questions before a new map |
| `references/build-order.md` | The order of work for a town |
| `references/stock-map-anatomy.md` | How the stock towns are built, in numbers |
| `references/install-layout.md` | Folders and paks |
| `references/map-format.md` | Brush syntax, shaders, required keys, sun values |
| `references/compile-pipeline.md` | Compile stages, proofs, limits |
| `references/ai-paths.md` | Nodes, cover rules, giving goals |
| `references/gsc-scripting.md` | Script order, language traps, spawning, chains |
| `references/stock-modules.md` | Which entity keys start which stock system |
| `references/scripted-scenes.md` | Flak crew, Tiger, truck ride, speech |
| `references/gameplay-patterns.md` | Zones, timed defence, regroup ring, watchdog, pacing |
| `references/lighting-atmosphere.md` | Fog, lamps, shadows, vclog |
| `references/assets-sound-strings.md` | Sound alias loadspec, `.str` files, models |
| `references/bsp-reverse-engineering.md` | The IBSP v59 format |
| `references/enemy-spawning.md` | When, where and how enemies spawn in the stock levels, measured |
| `references/lessons-first-time-right.md` | Mistakes of a finished city map, when to prevent each one, order of work |
| `references/test-matrix.md` | Every playtest complaint of two maps: how to prevent it, which test proves it, the automatic player |
| `references/quality-gates.md` | Checks to run on every map: walls, floating pieces, planting, solid vehicles, soldier behaviour, scenes |
| `references/testing-visual-qa.md` | Gates, pictures, flow test |
| `references/pitfalls.md` | Symptom → cause → fix |

| Script | Use |
|---|---|
| `map_cut.py` | Cut a region out of a `.map`, place it rotated, textures locked |
| `bsp_to_map.py` | Rebuild a `.map` from a `.bsp` |
| `bsp_render.py` | Textured, lit pictures of a `.bsp` |
| `bsp_topview.py`, `bsp_inspect.py` | Bird's-eye picture and numbers of a map |
| `path_audit.py` | Unlinked, unreachable, one-way and overlapping nodes |
| `cover_study.py`, `cover_place.py` | Measure and place cover nodes |
| `wall_check.py`, `caulk_check.py`, `float_check.py` | Missing walls, bare faces, floating pieces |
| `coplanar_check.py`, `border_check.py` | Flickering faces on one plane; ways out of the map and invisible walls |
| `prop_drop.py`, `prop_rest.py`, `xmodel_bounds.py` | Put every prop on the real surface below it |
| `vehicle_check.py` | Vehicles that soldiers could walk through |
| `spawn_study.py` | Measures enemy spawning in any map |
| `map_lint.py`, `gsccheck.py`, `aliascheck.py`, `lightcheck.py` | Checks before and after a compile |
| `bsplib.py` | `.bsp` reader used by the others |

## Install

```bash
git clone https://github.com/X1NPAR1/cod1-map-maker-skill ~/.claude/skills/cod1-map-maker
```

On Windows, clone it into `%USERPROFILE%\.claude\skills\cod1-map-maker`.

Claude loads the skill for CoD1 mapping tasks. You can also call it with `/cod1-map-maker`.

## Requirements

- Call of Duty (2003) with its patch, and the CoD Tools installed into the game folder.
- Python 3. `numpy` and `Pillow` for the render, top view and cover scripts.
- Windows for the compilers and the game.

## Known limits

- The cover script finds fewer low covers (crouch, stand) than the stock maps have. Add the rest by hand.
- `bsp_render.py` does not draw models (trees, furniture, vehicles).
- `bsp_to_map.py` restores the texture position of about 95% of the visible brush faces. Its output is a parts store, not a map to compile as a whole.

## Disclaimer

Fan-made and unofficial. Call of Duty is a trademark of Activision. No game assets, scripts or map geometry are included. The scripts read files from your own installation. Buildings you cut from stock maps remain Activision content.
