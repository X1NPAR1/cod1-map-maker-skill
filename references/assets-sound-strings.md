# Sound aliases, strings, assets

## loadspec: the alias trap
A row in `soundaliases/*.csv` is loaded only on the maps named in its `loadspec` column. **Empty = every map**; `!burnville` = every map except burnville.
Playing an alias that is not loaded is a runtime error that kills the running script thread.

| Alias | loadspec | In your map |
|---|---|---|
| `explo_metal_rand`, `mortar_incoming1/2/3`, `bomb_tick`, `explo_plant_rand` | empty | works |
| `peugeot_idle_low` | carride dawnville | error |
| `panzerIV_engine_high` | a list of stock maps | error |
| voices (`burnville_foley_20`) | their level | error |

Fix, either way (both shipped and work):
- keep the stock name and add a second row for it in your own CSV with **your map** in `loadspec` (best for voices: the
  subtitle key keeps working), or
- a new name, the same `file` and an empty loadspec:
```
name,sequence,file,vol_min,vol_max,pitch_min,pitch_max,dist_min,dist_max,channel,type,probability,loop,masterslave,loadspec,subtitle
mymap_tank_engine,,vehicles/tank_03_move.wav,1.25,,1,,2800,11000,,,,looping,,,
```
- Put them in a CSV with a **new file name** in your pk3, or keep every old row of a file you replace.
- `file` has no `sound/` prefix. Check that the wav exists in a pak: a missing wav is silent.
- `scripts/aliascheck.py <Main> <level> <gsc...>` lists unknown and restricted aliases. Run it before each test.

## Strings
- File: `localized_english_pakN.pk3` -> `localizedstrings/english/<word>.str` (other languages: their folder).
- The engine cuts `&"WORD_REF"` at the **first underscore**: file `word.str`, `REFERENCE REF`.
  A map name with an underscore cannot be the prefix.
- Format as in stock files (`VERSION`, `CONFIG`, `REFERENCE`, `LANG_ENGLISH`), CRLF.
- Load screen: `levelshots/<map>.dds`, 512x512.

## Assets
- Never guess a name. Build an index of all paks (model, shader, fx, wav) and look names up, case-insensitive.
  `objective_incomplete_explosivepack` does not exist; `bomb_objective_incomplete` does.
- Precache every `script_model` model, turret, item and string. fx through `loadfx` before use.
- Music: `musicPlay("alias")`; ambience: `level.ambient_track` + `maps\_utility::set_ambient("exterior")`.
- Prop vocabulary per theme: Normandy has no conifers; those belong to Hürtgen. A wrong prop set makes a map look
  wrong more than any brush.
