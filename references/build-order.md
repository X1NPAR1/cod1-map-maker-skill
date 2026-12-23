# From the brief to the finished town: the order that works

1. **Brief -> table.** Each wish gets a stock example, a function that exists, a place in the map, a fallback and a check.
2. **Parts store.** The CoD Tools ship one real Infinity Ward source file: `Main/maps/dawnville.map` (4,647 brushes, 1,318 terrain
   patches, 403 curves, all nodes and entities). For other levels: `bsp_to_map.py` rebuilds a `.map` from the `.bsp`
   (about 95% of the visible brush faces get their texture position back exactly).
3. **Plan on paper.** Draw road, houses, pockets, border and enemy positions to scale from `bsp_topview.py` pictures. Check: road
   bends before every end, objective pockets 900-1400 u wide and 1200-2700 u apart, two ways into each pocket.
4. **Cut and place houses** with `map_cut.py`: quarter turns are exact. Any other angle also works; only some sloped faces shear a
   little, and exact 45 degree walls should be avoided (the texture projection flips between two axes).
   - Look at `script_brushmodel` parts (`exploder`): breakable walls and roofs are entities. Leave them out and the house has a hole.
   - Skip `sky/`, `common/hint` and triggers. Keep `common/clip*` that belongs to the house.
   - `bsp_render.py` shows the result without starting the game.
5. **Ground.** One height function for everything. Roads and ground are terrain patches with shared edge points; each house stands on a
   flat pad or a brush floor. Under every mesh lies a caulk body, otherwise the map leaks.
6. **Closed hull, first compile.** q3map only (seconds). No leak, no `MAX_`. Then pictures with `--full`.
7. **Dressing:** rubble bands, fences, hedges, wires, crates. Repeat few types often. Then the planting pass (`quality-gates.md` 2).
8. **Path nodes** as a 67 u net plus doors and stairs, bake, `path_audit.py`: 0 unlinked, 0 unreachable.
9. **Covers** with `cover_place.py`, checked with `cover_study.py`, bake again, audit again.
10. **Script** in the order of the mission, with a start cvar for every part, on the stock modules.
11. **Light:** `flare -Fast` while you work, `-Fast -sundiffusesamples 12` for the last compile, on a copy. Bake the paths after it.
12. **Pictures, flow test, playtest.**

Keep the loop short: q3map of a town takes 2-10 s, `flare` 3 minutes for one house and much longer for a town. Judge
geometry with `--full` pictures and light only at the end of a round.
