# Install layout and tools

Measured on Call of Duty 1.3 (build 4511) with the CoD Tools (CoDRadiant) installed.

```
Call of Duty/
  CoDSP.exe                      # single player engine; also bakes AI paths
  Main/
    pak0..pak6.pk3, pak8.pk3     # stock assets (zip files). Read them with Python zipfile
    localized_english_pakN.pk3   # voices, .str files. N MUST be a digit
    maps/<map>.map .bsp .gsc     # loose files win over the paks
    console.log                  # +set logfile 2; truncated at every start
    save/                        # delete old autosaves after a rebuild
    levelshots/<map>.dds         # load screen: 512x512, uncompressed A8R8G8B8 is enough
  Tools/bin/                     # CoDRadiant.exe, q3map.exe, flare.exe, asset_manager.exe
  Tools/docs/*.htm               # "Compiling Maps.htm", "Portals.htm": read these for flags
```

## What sits where in the paks
| Content | Path inside the pak |
|---|---|
| stock level + module scripts | `maps/*.gsc` |
| stock compiled maps | `maps/*.bsp` |
| AI behaviour, faces | `animscripts/*.gsc` |
| character setups | `character/*.gsc` |
| sounds / sound aliases | `sound/**.wav` / `soundaliases/*.csv` |
| subtitles, objectives | `localizedstrings/<language>/*.str` |
| shaders | `scripts/*.shader` |
| models | `xmodel/`, `xmodelparts/`, `xmodelsurfs/`, `collmaps/` |

First step on a new machine: extract all `maps/*.gsc`, `maps/*.bsp`, `animscripts/`, `character/`,
`soundaliases/` and `localizedstrings/` to a scratch folder and grep there. Every API question is
answered from these files.

## Facts that cost time
- **q3map needs "Call of Duty" as a path element.** If the folder is named differently, make a
  junction (`mklink /J`).
- **`.bat` files must be CRLF.** With LF, cmd.exe misreads lines ("q3map is not recognized").
  A backspace byte written by a script generator inside `\bin` broke one batch silently.
- **`__CoDSP` lock file:** after a crash or a kill, this file stays in the game root and the next start
  shows a "safe mode?" dialog. Delete it before an automated start.
- **Third-party paks** in `Main` can replace menus and strings. Suspect them first.
- **Same file name in two paks:** the later pak hides the whole earlier file. Keep the old rows when
  you ship a new `soundaliases/iw_sound2.csv`.
- **Never** put loose `.str` files in `Main/localizedstrings/`: it broke all game text here.
