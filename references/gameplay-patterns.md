# Gameplay patterns that hold up in a playthrough

Code is GSC for CoD1. Every loop has a wait, every wait has a way out.

## 1. Zone spawning on approach
A zone = one trigger, its spawners, a leave condition. Spawn when the player is 900-1500 u away and can not see the
spots, delete the spawners afterwards, count kills yourself.
```c
zone(name, need)                                  // need: dead men before the zone counts as clear
{
	trig = getent(name + "_trig", "targetname");
	trig waittill("trigger");
	level.zone_dead[name] = 0;
	sp = getentarray(name, "targetname");
	for (i = 0; i < sp.size; i++)
	{
		while (getaiarray("axis").size >= 14)     // live budget
			wait 0.5;
		guy = sp[i] dospawn();
		if (isdefined(guy))
			guy thread zone_death(name);
		wait 0.1;                                  // never spawn a whole zone in one frame
	}
	end = gettime() + 150000;                     // way out: nobody can hide for ever
	while (level.zone_dead[name] < need && gettime() < end)
		wait 0.5;
	level.flag[name + "_clear"] = true;
	level notify(name + "_clear");
}
```
- `dospawn()` returns undefined when the player sees the spot or something stands there. Retry later, from another spot,
  at most a few times. `stalingradspawn()` ignores sight: only for places the player can not see.
- The stock `flood_spawner` trigger refills by itself (`count` on the spawner, `script_delay_min/max`), 5-9 s after a
  death. Good for a street that has to feel busy until the player crosses it.

## 2. Timed defence ("hold for 90 seconds")
1. Announce it by voice, then start the HUD clock. 2. Refill to 10-12 live men from at least three directions, spots
sorted by distance to the player and out of sight. 3. Give each man a goal inside the ring, not the player himself; one
in three gets `setgoalentity(level.player)`. 4. Clock at zero: set the stop flag **first**, then remove spawners. 5. Kill
count loop with a deadline: after 60 s send the rest to the player, after 120 s remove men that have not moved.
6. Only then start the next scene. Check afterwards: no spawn after zero.

## 3. Regroup / speech ring that can not lock
One man who can not reach his place stops the ending of the mission. The ring therefore:
- gives each man his own node; stops every other thread that hands out goals (use one notify that all of them `endon`);
- after 8 s without progress teleports a man the player can not see; repeats that every 2 s;
- after 25 s only asks for two things: the speaker is there, the player is within 300 u;
- shields everybody (`magic_bullet_shield`) and clears the area of enemies first.

## 4. Stuck watchdog
Every 5 s compare the positions of friendlies with a goal. Less than 24 u in 15 s and more than 200 u to go: new goal
(nearest free node), then teleport out of sight. Without it a mission is one bad node away from a dead end.

## 5. Squad behaviour
- Friendly chain for walking with the player, `setgoalnode` for assaults. Never both at once.
- Bounding: half of the squad moves, half fires; swap when the movers arrive or after 6 s.
- Immortal men: at most two (the leader and one more). Everybody immortal looks wrong, everybody mortal empties the map.

## 6. Pacing of a 20 minute mission (a planning guide, not a measurement)
| Part | Share | Content |
|---|---|---|
| entry | 8% | ride or walk with dialogue, no fight, view over the goal |
| first contact | 12% | one MG, one flank route |
| three objectives | 50% | each with its own shape: yard, building floor by floor, open square |
| breathers | 5% | 15-20 s without enemies after every objective: ammo, health, one line of dialogue |
| finale | 20% | armour, clock, waves |
| ending | 5% | regroup, speech, music, fade |
Plan about 80-110 enemies in total, never more than 14 alive. Autosave after each breather, not in a fight.
