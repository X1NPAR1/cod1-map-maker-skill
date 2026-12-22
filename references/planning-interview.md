# Planning a CoD1 map

Ask in small batches of concrete choices with a recommended default. Skip what the brief already answers.
1. **Story:** place, date, nation, chain (before/after which map), who leads (check that the voice lines exist).
2. **Layout:** town / countryside / complex; sketch; which stock map is the model and which parts of it.
3. **Player:** weapons, entry (walk, truck, parachute), what may stop them.
4. **Squad:** size, who is immortal, respawn or not.
5. **Enemies:** counts per area, waves, MG42s, vehicles, where they come from unseen.
6. **Set-pieces:** each with trigger, animation source, fallback and abort time.
7. **End:** last fight, speech, music, next map.
8. **Delivery:** loose files or pk3, language of the strings.

## Turn wishes into real functions
Briefs contain invented API. For each wish write: stock level that does it -> function -> map entities it needs.
No match: own script, marked as a risk.

## Plan template
Context, user decisions, measured limits; map layout with coordinates; phase table (trigger, enemies, dialogue, exit
condition, fallback); entity list per phase; files; gates; what only the user can judge.
Length budget for 20 minutes: 60-90 s entry, 3 objectives x 4 min, 2-3 min between areas, 4-5 min finale.
