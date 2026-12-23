# Testing and visual QA

## Gates (all measured, in this order)
1. `scripts/map_lint.py map.map`: convex brushes, needed keys, targets that exist.
2. q3map / vis / flare / bake as in `compile-pipeline.md`.
3. `scripts/lightcheck.py`, `scripts/aliascheck.py`, `scripts/gsccheck.py`.
4. Normal load (not bake mode), 40 s, log clean.
5. Screenshot tour. 6. Flow test. 7. User playtest.

## Starting the game from a script
- Path bake only: `CoDSP.exe +set r_fullscreen 0 +set com_intro 0 +set developer 1 +set logfile 2 +devmap <map>`. Pictures and play
  tests run full screen at the monitor's size and best quality (`quality-gates.md` 8).
- The level waits for a **mouse click** after loading. Send one, only when the game window is in front.
- Delete `__CoDSP` before the start. End only the process you started.
- Wait for `CL_InitCGame` in console.log, not for a number of seconds.

## Screenshot tour
In a test mode (cvar) move the player through a list of views (`setorigin`, `setplayerangles`), hide the HUD
(`cg_draw2d 0`), wait 0.5 s, and capture the window. Cover: bird's eye, start in four directions, both ends of every
street, every objective, every room, the border from inside, each scripted state before and after.
Look at **every** picture for: sky below the horizon, holes (HOM), floating or sunken props, black faces, stretched
textures, sandbags facing the wrong way, MGs that do not rest on their support, empty rooms.

## Flow test
A test mode in the level script plays the mission: god mode, moves the player to each objective, kills or triggers what
the player would, logs each phase with `println`. Target: last line reached, 0 script errors, counts equal the brief
(crew, waves, survivors). It proves the logic, not the fun or the length. Say so in the report.

## Length
Estimate from walking distance (player 190 u/s), enemies and waits. Only a human playthrough gives the real time.
