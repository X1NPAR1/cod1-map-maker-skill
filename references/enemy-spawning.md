# How the stock levels spawn and move Germans (measured)

Source: `scripts/spawn_study.py` on 18 stock maps, 876 trigger -> spawner pairs, plus `maps/_spawner.gsc`. Run it on your own map and compare.

| Measure (p10 / median / p90) | All maps | burnville | dawnville | flood spawners |
|---|---|---|---|---|
| Player (trigger) to spawner | 443 / 1138 / 2779 | 650 / 1189 / 1952 | 673 / 1506 / 3823 | 768 / 1852 / 3640 |
| Spawner hidden from the trigger | 93% | 91% | 100% | 90% |
| Run from spawner to first node | 56 / 248 / 1033 | 62 / 276 / 791 | 42 / 83 / 196 | 83 / 386 / 1468 |
| That node in view of the player | 33% | 49% | 25% | 51% |
| Node is a cover node | 52% | 61% | 66% | 67% |
| Germans per trigger | 1 / 3 / 6 | 1 / 2 / 6 | 1 / 6 / 9 | |

Only 15 of 876 are both visible and nearer than 500 units (9 of them in chateau, indoors). 87% of the spawners have count 1.

## Rules
1. **The player's position starts the spawn, not a clock.** A trigger across the route fires while the next pocket is still out of sight. Small groups
   (2-6) per trigger, many triggers; never the whole zone at once.
2. **Hidden and 650-1900 u away outdoors** (at least ~450; indoors 250-600 behind a wall or on another floor). Test the line of sight from the
   player's eye to the spawn point +45 u when spawning, and take another point if it is visible.
3. **They run to a node chosen beforehand**, usually 60-800 u away, half of them cover nodes. Two thirds of these nodes are not yet in view, so the player
   meets men who are already in position; the rest are seen running in from behind a corner.
4. **Goal radius after arrival:** node `radius`, else 512. The AI then fights freely inside that circle and changes cover by itself. MG gunners get 4.
5. **Refill (flood spawner):** the next man comes only after the previous one from that spawner DIED: `script_delay` (or 5-9 s) + 1 s more for every
   further death (`script_additive_delay`). So pressure fades as the player kills. If `dospawn` fails (spot in view or blocked) it retries every 2 s.
6. **Refill stops when the player gains ground:** a trigger further on has `script_killspawner` and deletes the spawners behind the player.
   Nobody spawns behind the player on cleared ground.
7. **Retreat:** `script_fallback` groups run to the next line of nodes after enough losses (dawnville, 22 men).
8. **Rushers are rare:** `script_delayed_playerseek` shrinks the goal radius 800 -> 200 every 6 s. Use it for the last survivors so nobody stays hidden.
9. Grenade awareness 0-0.2 on normal, 0.2-0.5 on the two hard skills; `suppressionwait` 2 s; allies 0.9.
10. `dospawn()` respects the player's view, `stalingradspawn()` does not: use the second only after your own sight test.

Allies follow with `setgoalentity(level.player)` and `followmin/followmax` on friendly chains (burnville: 2 / 4), and get `threatbias` so the player is not
the only target.
