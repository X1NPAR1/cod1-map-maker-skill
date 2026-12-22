# How Infinity Ward built the CoD1 maps (measured with scripts/bsp_inspect.py)

Run the tool on any stock `.bsp` before you copy its style:
`python bsp_inspect.py dawnville.bsp` (report), `--box x0 y0 x1 y1` (one area),
`--plan out.svg` (top view of walls and nodes), `--ents misc_mg42` (exact entity keys).

| Measure | burnville (night town) | dawnville (day town) | pavlov (city square) |
|---|---|---|---|
| brushes / triangle soups | 5381 / 2424 | 4689 / 2750 | 7803 / 2760 |
| entities | 2958 | 2638 | 2073 |
| path + cover nodes | 1397 (25% cover) | 1432 (24%) | 954 (16%) |
| nearest node p10/50/90 | 39/68/115 | 39/67/111 | 40/128/160 |
| playable box | 5500 x 8400 | 9050 x 3900 | 5300 x 6200 |
| share of 512-cells in use | 51% | 59% | 57% |
| static props per 1000^2 | 19.7 | 14.8 | 2.4 |
| lights | 84 (p50 90, p90 800) | 33 | 16 |
| MG42s | 9 | 7 | 0 (7 turrets) |
| lightmap pages | 80 | 128 | 160 |

## What this means for a new town map
- **Compact.** A 20 minute town mission fits in about 5500 x 8400 u. Only half of that box is
  walkable. Length comes from the route folding back, not from distance.
- **Dense node net:** 65-70 u median spacing, one node in four is a cover node.
- **Props are few and repeated**: grass tufts (200-300), hedge rows, 40-55 tall trees, 5-10 of each war
  prop (hedgehogs, crates, sandbags, lanterns, gas cans, dead cows). Damaged furniture (`*_d`) indoors.
- **Texture kit of a Normandy town** (share of the drawn area without sky): tree line cards 10%, dirt
  `earthbasenoise_lpa`, grass `lp_brecort1b` / `a_grass1b`, road decal `decal_clampx@dirtroad`, rubble
  `rock@rubble_dirty2a` with the transition decal `decal_clampy@rubbletrans2`, walls
  `brick@wtornwall_lg1b`, `brick@brick2wtorn2a`, `brick@red1_wtorn1`, `rock@normandy_wtorn1`,
  `rock@normndy_extvillage1`, `rock@tudor_wtorn1t3`, floors `wood@barnboard1rd`, broken roofs
  `wood_masked@rooflattice1`, pavement `concrete@sidewalk_trimmoss`, and `sfx/facade_noper4`
  house fronts in the distance.
- **City kit (Russia/Germany):** snow ground, `brick@wtornwall_fu1`, `brick@damagedwall1_p4/p5`,
  `concrete@wallcore_dusted`.
- **Horizon:** tree-line cards (`foliage_clampy@treeline_cntr` with `_left`/`_right` ends) standing on
  the outer terrain, plus fog. The world box is much larger than the playable box and closed with sky.
- **Border:** never a square. Stock playable areas are L- or funnel-shaped, zones are joined by gaps of
  under 1500 u, the invisible wall is short `clipplayer` pieces 16-32 thick and 168 high.

## Layout lessons from the top view (`bsp_topview.py`; look at burnville and dawnville before you draw a town)
- **One main road snakes through the town** (never straight for more than ~1500 u) with a pavement on each side; every end
  leaves the map in an S-bend behind a gate, wreck or barricade. That is why no road end is ever visible.
- **5-7 real buildings** of very different size (300 to 900 u long), set at slight angles, some touching, some free. The gaps
  are yards with low walls, sheds and rubble, which are the flank routes.
- **Rubble is laid in curved bands** (~150 u wide) along ruined house lines, not in round heaps.
- **Each flak panzer stands in its own open pocket** (900-1400 u) half-ringed by rubble and walls, with two ways in. The three
  pockets are 1200-2700 u apart, far enough for a fight between them.
- **Green area in the middle** (church yard) breaks the brown; grass strips line one side of the road.
- MG42s: at a road bend, in an upper window over a crossing, on a hill at the entrance. Never facing only one street.
- dawnville re-uses the burnville town with other light, a new field to the west and new wrecks.

## Mission structure of the two town levels
- **burnville:** pacifist walk behind Foley (friendly chain) -> first contact -> MG42 blocker pair -> three
  flak panzers in any order, each with its own courtyard and wave -> regroup -> speech with music.
- **dawnville:** defence in rings (houses, church) -> tanks from east and west -> tank hunters climb the
  Tiger -> counter-attack -> car trip. Uses `flood_spawner`, `script_fallback`, `friendly_wave`.
- Both start with `getcvar("start")` blocks that jump to any section: build these for testing.
