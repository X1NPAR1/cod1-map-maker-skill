# AI paths

**After every bake:** `path_audit.py map.bsp` reads the network from the `.bsp`: unlinked, unreachable and overlapping nodes.
Stock maps are not perfect (burnville: 6 unlinked, 51 unreachable of 1467) but every fight area is one piece. One of our
own maps had 189 unreachable nodes in 27 islands although the bake log was clean, so the log alone proves nothing.

- **Spacing:** stock median 67 u. A grid wider than 160 u does not link: AI walk one node and freeze.
- **Budget:** 2048 nodes of all kinds. Stock towns use 1400.
- **Cover:** one node in four (`node_cover_stand/crouch/left/right/prone`, `node_concealment_*`). A cover
  node alone against a wall has no neighbour: give each a companion pathnode 74-134 u on its safe side.
- **Slopes** 15-25 degrees. 50 degrees gives "no connections".
- **Doors:** a node on both sides and one in the opening. Nothing solid (own sandbags!) in front.
- **Rooms closed by a door brushmodel** are separate islands at bake time. That is correct: call
  `connectpaths()` when the door opens. The measure is the door approach, not the room centre.
- **Script markers** that only give an origin must be `script_origin`, found with `getent`.
  `getnode()` finds path nodes only and returns undefined for a script_origin without any error.
- **Solid props** (`sandbags_long`, `obstacle_spiralbarbwire`, trees) cut node rows: keep 64 u away.
  Their collision is wider than the picture.
- **Hedges** must have a gap in every arm, or the field behind them is an island.
- Never place a node outside the playable polygon; the rim terrain is higher and buries it.
- A node on the same spot as another: `Duplicate linking nodes`, fatal in a normal load.

## Repair order
copy/generate nodes -> grid fill -> door mouths -> wall margin -> remove isolated -> **bake, read the
engine's list of rejected nodes, fix the cause in the generator, bake again**. "in solid" and "no
connections" depend on line of sight, so the engine is the only judge. A typical map needs 4-6 rounds.

## Cover checklist for every map (user rule, do it unasked)
| Place | Nodes |
|---|---|
| Building corner, each of the two faces | `node_cover_left` / `node_cover_right`, the matching side |
| Door and gate, both sides | one left and one right node, plus a plain node in the opening and on each side of it |
| End of a wall higher than 60 | left / right |
| Low wall 40-59 high | `node_cover_stand` on BOTH sides, every 65-75 u along the whole wall |
| Low wall, sandbag, sill 29-39 high | `node_cover_crouch` on both sides |
| Tree, hedge, bush | `node_concealment_*` facing the enemy |
| Everywhere else | plain nodes 64-128 u apart, one behind every cover group |

Count the result per area. A wall or corner in a fight area without a cover node is an error, and so is a cover node that `path_audit.py`
lists as unlinked or unreachable. Every direction the enemy comes from needs covers that face it.

**Arrival (Pathfinder style):** land or unload the squad 1000-1400 u from the objective. Put rows of straight stone walls 46 high across the
way, 200-300 u apart. Each man runs to a free cover node on the next row that faces the enemy, holds 2-4 s, then takes the next row.

## Giving goals to AI (the golden rule)
> Every loop that repeats a goal must measure progress and give the goal up when there is none.

- AI reject unreachable goals **silently**. The loop then re-issues it for ever: the soldier stands still.
- Give a goal once. Re-issuing every frame resets the route and looks like standing.
- Default `goalradius` is 512. Use 4 for turrets, 24-28 for MG42, 64-128 for squad moves.
- Crossing a bridge/door/pass: first the crossing point, then the target.
- `badplace_cylinder` on a route freezes AI with an empty console. Stop the loop that creates it.
- Several men, one node: they pile up. Give several nodes the same `targetname` (round robin).
- `teleport` fails if the player sees the target or the actor. Retry with a deadline, check with
  `distance(...) < 60`.

## Cover nodes: how the stock maps place them (measured)
Measured on every stock SP map with `scripts/cover_study.py` (CoD1: 33 maps, 5,622 cover/concealment
nodes; CoD2: 27 maps, 12,776). Both games follow the same rules.

1. **The angle points AT the enemy, so the node faces its obstacle.** The Radiant definition says it:
   "angles - cover is valid against enemies from this direction". A cover node with nothing solid
   straight ahead is almost always wrong.
2. **Distance to the obstacle: 16-19 u** (the node box is 32 u wide, so it touches the wall).
   Quartiles CoD1 / CoD2: left+right 16-18 / 16-18, crouch 16-22 / 17-22, stand 16-23 / 17-21.
   Concealment nodes sit looser: 20-45 u.
3. **The obstacle height picks the type** (top above the floor, quartiles):

   | Node | Top | Meaning |
   |---|---|---|
   | `node_cover_crouch` | 29-55 u, median 35 | sandbags, low wall, sill; fires over it standing |
   | `node_cover_stand` | 41-59 u, median 47 | chest-high wall, high sill |
   | `node_cover_left/right` | wall taller than the soldier | fires around the end |
   | `node_cover_crouch_window` (CoD2 only) | sill 29-35 u, lintel above | centred in the window, solid wall for 76+ u to both sides below the sill |
   | `node_cover_wide_left/right` | tall wall, end 36 u away | rare (14+14 / 7+10) |

4. **`cover_left` = the wall ends on the node's LEFT**, `cover_right` = on its right. The end is
   **20 u** (16-24) to the side of the node; the other side stays solid for 50+ u. Both nodes face
   INTO the wall, never along the street. At a doorway put one on each side of the opening, at a
   building corner one on each of the two faces.
5. **Spawnflags:** 4 DONT_STAND = the end of a LOW wall (CoD2 median top 53, not 95); 8 DONT_CROUCH =
   the opening has a sill, so only a standing man can fire through; 16 DONT_PRONE; 1 DONT_LINK (do not use).
6. **Mix** (share of all cover+concealment nodes, CoD1 / CoD2): stand 20 / 25 %, crouch 16 / 23 %, left 18 / 14 %,
   right 18 / 15 %, concealment 27 / 19 %, window - / 3 %, prone 2 / 1 %. Left and right come in equal numbers.
7. **Spacing:** nearest other cover node 51-56 u median (quarter below 45, quarter above 70-100);
   nearest path node 55-75 u median. Covers sit in groups along one obstacle, with a path node behind each group.
   Crouch/stand boundary: **40 u**. At 35 u stock uses crouch 3:1, at 41 u stand 3:1 (CoD1), at 47 u stand 4-8:1.
8. **Concealment** (`node_concealment_crouch/stand`) is for things that hide but do not stop bullets, and for
   trees and brush: facing the enemy side.

**Placing them automatically:** compile the BSP once with path nodes only, run
`cover_place.py map.bsp out.json`, add the nodes to the map, compile again and bake. It applies the
rules above by ray casting and keeps only positions with standing room, a free walk to a path node, a
free line of fire and playable ground in front. Then check the result with
`cover_study.py map.bsp`: `wall` must be 16-19 and `edge_l`/`edge_r` about 20.
(CoD1: collision that comes only from an xmodel is not in the BSP; check covers behind such props by hand.)

**Keep 33 u between nodes.** The node box is 32 u wide. In CoD2 (same node code family) one node overlapping more than
two others switches AI pathing off for the whole level; treat it as an error in CoD1 as well and read the load log for
`overlap`. Doorways are the usual place: a cover on each side plus the doorway nodes. When thinning nodes, never
drop doorway, stair or connector nodes in favour of covers.

## Door guards and window nodes in a house that is defended
- South door, guard inside on the west jamb, facing out (270): the opening is on his **left** = `node_cover_left`. The north door mirrors it: facing 90,
  west jamb, opening on his **right** = `node_cover_right`. Use the jamb where the open leaf does **not** rest.
- About 43 units beside the middle of a 50-60 wide opening, 35 units from the outer wall plane.
- Remove generated nodes within 27 units and cover nodes within 46 units of a hand-placed one, or two men get the same place.
- Give the nodes a `targetname` and use `setgoalnode`, never `setgoalpos` on the window: only a cover node starts the cover animations.
