# Quality gates (do all of them, every time, without being asked)

Each rule below comes from a real playtest complaint. A map that fails one is not finished.

## 1. Checks after every geometry change
Run them side by side; together they take about a minute.

| Gate | Tool | Pass |
|---|---|---|
| Missing walls | `wall_check.py map.bsp boxes.json` | 0 openings, or only ones you can name (a porch) |
| Bare faces (caulk / nodraw in view) | `caulk_check.py map.bsp` | 0 above ground |
| Hanging walls, loose pieces | `float_check.py map.bsp` | 0 over terrain, 0 islands above ground |
| Props off the ground | `prop_drop.py map.bsp <Main> --json off.json` | every offset applied in the generator |
| Vehicles you can walk through | `vehicle_check.py map.bsp` | 0 |
| Flicker, nested boards | `coplanar_check.py x.map` | 0 seen from outside |
| Border | `border_check.py x.bsp --map x.map` | closed; only road exits without a visible thing |
| Nodes | `path_audit.py map.bsp` | 0 unreachable covers in use |
| Light | `lightcheck.py map.bsp` | lit, after the last compile |

- A model's origin is not its foot. `xmodel_bounds.py` gives the real lowest point (a hedgehog stands on +14, a wood stack on -29).
- Cutting a stock house also cuts half walls, posts and strips of its neighbours. Trim to the body of the house.
- Open sheds and bombed barns read as "a house without walls" in a town. Give them a front wall with a door and a window, or use another house.
- A foundation strip must not stick out of the wall: a 6 unit ledge gets one lightmap texel and turns black or white.
- Thin overlay brushes that share a plane crash q3map ("triangulation failed"). Merge neighbours, then offset them by 0.1-0.5.

## 2. A living landscape
Stock numbers: brecourt has 3658 `misc_model`, chateau 2277, dawnville and burnville about 420-480 plants in a small town centre.
Bare brown ground between houses looks unfinished. Plan plants as their own pass with its own random seed, so it never moves the layout.

1. **Meadow clumps** where the ground blend is grass: 2-5 `grasstuft`, `grasstuft2`, `grasstuft3` within 40 units, 400-600 in a town.
2. **Feet of walls and houses:** a tuft every 50-60 units, 12-30 units from the wall. This hides the hard line where wall meets ground.
3. **Shrubs without collision** (`fullspikeyshrub_nocollision`) at corners and walls, about 80.
4. **Trees** in yards and gardens, 25-40, at least 250 units apart, never on a road, a vehicle path, a gathering place or within 40 units of a node.
5. **Outside the border:** 150+ trees, 150 shrubs, 400 tufts along the entry road and behind the hedges, in front of the tree-line cards.
- At night the garden plants `genericshrub`, `tallshrub` and `tree_towntree1/2` glow turquoise; use `fullspikeyshrub`, `tallskinnytreea`, `largeheavytreea`.
- flare stores each model's light in the entity list (`lightingPrecalc`). Never replace that list with one from an unlit compile.
- Vary yaw and `modelscale` (0.85-1.25). Sink trees 4-6 units, tufts 1. Mix at least three tree models.
- Keep clear: roads (185 units from the middle), vehicles (95), doorways, scene spots. Rebuild nodes after planting and look again.

## 3. Vehicles are solid for everybody
- The player is stopped by `script_vehicle_collmap`. AI follow path links and ignore it: also cut the links with a `script_brushmodel`
  (spawnflags 1, `common/clip_nosight_metal`) and `disconnectpaths ()`. A moving tank reconnects behind itself and cuts again when it stops.
- A wreck gets its own model on the ground and its own solid. Never place a solid inside a live vehicle: it lifts the vehicle.
- Stop its machine gun and sounds when it dies.

## 4. Soldiers
- **Cover faces the enemy** (cosine 0.35 or more between node direction and enemy). Never pick a node only because it is near.
- **Attackers advance from cover to cover:** the nearest free node facing the player that is 110-600 units closer than now, 8-14 s in each, none
  closer than 380. Nobody runs straight at the player, not even men who just left a truck.
- **Friends change cover only for a reason:** wounded, or an enemy beside or behind them in three checks in a row, and never before 12 s. No timers.
- **Spawns** are out of sight and stay hidden if the player steps 160 units to any side.
- **Every house holds 1-3 Germans** when the player comes within 1500 units; they move between its windows and doors. Count all AI and stay below about 30.
- **A timed defence** has a fixed number of attackers spread evenly over the clock, vehicle crews included.

## 5. Explosions hurt everybody
Damage falls with distance and hits player, friends and enemies alike. `magic_bullet_shield` swallows damage: send "stop magic bullet shield",
wait 0.15 s (the stock thread writes its own health), set real health, then `dodamage`. Only a hero needed for the ending keeps a minimum.
Measured: `dodamage (n, ...)` took 4 x n health from soldiers, so give AI a quarter of the wanted loss and log health before and after.

## 6. Scenes
- Two actors who work together start together: wait until both are in place, then play. Stock crew models and ranks (squad leaders use the officer type).
- They leave on the side they came from, walk round the vehicle and join the squad.
- The blast follows the throw by 1.2-3.5 s, as soon as both are 300 units away.
- A ring of listeners turns to the speaker the moment each man stops.
- A named hero uses their own stock character script, not a random soldier.
- Check each speech line for sound **and** subtitle; some stock subtitle strings are empty.
- Copy stock interaction spots exactly. Measure bomb and trigger in the vehicle's own axes (flak panzer: bomb at -112.6 / 55 / 51, pitch 316;
  trigger -129..-102 / 38..71 / 46..67) and rotate them with the vehicle.

## 7. The last arena closes
When the final defence starts and the player is inside, a `script_brushmodel` of four `common/clipplayer` walls turns `solid ()`. It is
`notsolid ()` from the first frame. AI and vehicles pass. Test that the vehicles still arrive.

## 8. How to test
- One spawner can make only one man per frame. Two scripts that share a spawner need a lock, or the second gunner never appears.
- `noclip` has no friction: a test must put the player back on the spot, or he drifts out of the map.
- The game always starts 1920x1080 or the monitor's own 16:9 size, full screen, highest refresh rate (`r_displayRefresh 0` keeps the desktop
  rate; larger values are clamped to 200), highest quality. Sound off, also in the Windows mixer, when nobody asked to hear it.
- Pictures use `god`, `notarget`, `noclip`, no weapon and no HUD. Choose a camera with free space on both sides and an open view.
- Take a picture of every place **and every moment** (arrival, each objective, each scene step, explosion, wreck, speech). Look at each one.
- Press the real use key at every trigger. A script `notify` proves nothing about reach.
- Watch the men too: count walk-throughs, frozen men and cover changes.
