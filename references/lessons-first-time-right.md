# First time right: what a finished city map taught

Read this before planning a new map. Every row was a mistake that a player or a test found late. "Do it at" says when it is cheap.

## 1. Mistakes and what should have been there from the start
| What went wrong | What to do instead | Do it at |
|---|---|---|
| Houses with missing walls, open sheds in a town | choose closed houses; `wall_check.py` on every cut part before placing it | parts store |
| Floating walls, steps, props and trees | foundations and measured model feet in the generator, `float_check.py` + `prop_drop.py` | first compile |
| Bare brown ground inside and outside the border | planting pass as in `quality-gates.md` 2 | dressing, not after the playtest |
| Added plants and details no longer fit in the index limit | keep a budget: town at most 85 % before planting | plan |
| Player and soldiers walked through trucks, tanks, wrecks | collision map + cut path links for every vehicle and wreck | when the vehicle is placed |
| Dent in the road, player stuck on the truck, invisible wall on a bridge | drive and walk the whole route with real keys | first script test |
| Germans ran straight at the player, few men in the houses | cover-to-cover brain and 1-3 men per house as the base system | first enemy |
| Friends changed cover all the time (65 changes in the finale) | change only when hurt or flanked, 12 s minimum (15-24 changes) | first friend |
| Bomb and use area on the flak panzer stood crooked | copy the stock offsets in the vehicle's own axes | when the flak is placed |
| Tank hunters stood still, died in the blast or were out of step | section 3 | scene script |
| Listeners looked past the speaker, one line had no subtitle | face the speaker on arrival; test every line for sound and text | scene script |
| Player could leave the last fight | arena walls that turn solid | finale script |
| Pictures were taken from bad angles or by a drifting camera | section 4 | first tour |

## 2. Compile facts
- **Draw indices:** q3map stops near 262,144. A town at 261,500 still compiled, but then every new plant needs something else removed.
  Plan for 220,000 before planting and never pass 255,000 on purpose.
- **Final light:** `flare -Fast -sundiffusesamples 12` took about 2 minutes on a town and passed every picture. The same town without `-Fast`
  needed 30 minutes for stage 1 and stood at 0 % of stage 2 minutes later. Time the slow version on a copy first; do not start it near a deadline.
- **Light on a copy.** Compile the light on `<map>_v`, run `lightcheck.py`, then replace the real file. One "finished" run had 0 light pages.
- **Moving a prop after the light:** flare writes `lightingPrecalc` into each `misc_model`. Change only `origin` in the text of the lit entity list,
  then bake the paths again. An entity list from an unlit compile loses the light.
- **Overlay brushes** on the plane of a wall crash q3map ("triangulation failed"): offset 0.1-0.5 and merge neighbours.
- Give random plants their own seed. With a shared generator one new tuft moves every later object.
- Bake paths last, after every other change to the file, and audit the file that will be delivered.

## 3. Script facts
- **One spawner, one man per frame.** Scripts that share a spawner take a lock and wait a frame. Two MG gunners were missing because of this.
- **`dodamage (n)` costs a soldier 4 x n health.** Two hunters 400 units from the blast died until the value was multiplied by 0.25.
- **Every goal has a second choice.** A hunter whose cover could not be reached froze the finale: after a few seconds without progress take
  the next cover, then a free point, then go on with the scene.
- **Blast curve that felt right for a tank:** deadly inside 230 units, `380 * (750 - d) / 520` up to 750, nothing beyond.
- **Crew count:** in a timed defence count truck crews in the total.
- Disable covers that `path_audit.py` calls unreachable (other targetname), so that no script picks them.

## 4. Test facts
- **`noclip` drifts:** put the tester back on the spot in a loop, or he leaves the map and the test proves nothing.
- **Move the tester past scripted obstacles** (a road block) as a player would go, or the flow test stops there.
- **The use key, not a notify.** Only a real key press shows that a trigger can be reached.
- **Camera:** 200-400 units from the subject, eye height or slightly above, free line of sight, subject in the middle third. Look at each picture and
  take a bad one again.
- **Silence:** mute only the game process in the Windows mixer; do not touch the system volume. Windows remembers this for each program, so turn
  the sound back on (volume 1, mute off) when you open the game for the user.
- **After the last change:** the flow test belongs to a file. If the file changes later, run it again or write in the report that it was not run.

## 5. Order for the next map
1. Interview, plan with an index, entity and node budget.
2. Closed houses, wall check. Ground, roads, border, foundations.
3. First compile and all geometry gates. Fix now, not after dressing.
4. Vehicles with collision; drive and walk every route.
5. Planting inside and outside, gates again.
6. Nodes, covers, bake, audit.
7. Base systems: cover brain, garrisons, reinforcements, medkits, blast damage. Then the missions.
8. Scenes with fallbacks; one picture for each step.
9. Final light on a copy, bake, audit, flow test on that exact file, full picture tour.
10. Hand over with a list of what was measured and what was not.
