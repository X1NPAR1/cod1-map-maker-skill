// reinforcement_loop.gsc -- "soldier loop" / "asker dongusu"
// The squad starts with N men. Whenever fewer than MIN are alive, one man spawns every GAP seconds, close to the player but out of
// sight, and runs to a cover node around the player, until MIN are alive again. Endless, until level notify ("asker_dongusu_dur").
//
// Map needs:  actor_ally_* spawners  targetname "takviye"        (spawnflags 3, count 1, parked anywhere valid)
//             script_origin          targetname "takviye_nokta"  (many: behind houses, walls, in yards; on ground with path nodes)
//             cover nodes            targetname "siper"
// Start:      thread maps\<map>_takviye::baslat (4, 2, ::yeni_asker);   yeni_asker runs on each new man (names, squad brain); may be undefined
// Every ally that must not count (scripted scene actors) gets  .sayilmaz = true

baslat (en_az, aralik, is)
{
	level endon ("asker_dongusu_dur");
	level.takviye_sayisi = 0;
	level.takviye_sira = 0;
	while (1)
	{
		wait (0.5);
		if (!isalive (level.player))
			continue;
		while (yasayan() < en_az)
		{
			guy = dogur();
			if (isalive (guy))
			{
				level.takviye_sayisi++;
				println ("^2TAKVIYE: ", level.takviye_sayisi, " geldi, yasayan ", yasayan());
				if (isdefined (is))
					guy thread [[is]]();
				guy thread yanimiza_kos();
			}
			wait (aralik);
		}
	}
}

yasayan ()
{
	n = 0;
	ai = getaiarray ("allies");
	for (i = 0; i < ai.size; i++)
	{
		if (isalive (ai[i]) && !isdefined (ai[i].sayilmaz))
			n++;
	}
	return n;
}

dogur ()
{
	sp = getentarray ("takviye", "targetname");
	nokta = nokta_sec();
	if (!sp.size || !isdefined (nokta))
		return undefined;
	s = sp[level.takviye_sira % sp.size];
	level.takviye_sira++;
	eski = s.origin;
	s.origin = nokta.origin;
	s.count = 1;
	guy = s stalingradspawn();              // our own sight test is stricter than dospawn's
	s.origin = eski;
	nokta.son = gettime();
	if (!isdefined (guy) || maps\_utility::spawn_failed (guy))
		return undefined;
	return guy;
}

// nearest hidden point: 350-1500 u from the player, no German within 450 u, not used in the last 5 s
nokta_sec ()
{
	hepsi = getentarray ("takviye_nokta", "targetname");
	axis = getaiarray ("axis");
	oyuncu = level.player getorigin();
	en_iyi = undefined;
	en_yakin = 99999;
	for (i = 0; i < hepsi.size; i++)
	{
		p = hepsi[i].origin;
		d = distance (p, oyuncu);
		if (d < 350 || d > 1500 || d >= en_yakin)
			continue;
		if (isdefined (hepsi[i].son) && gettime() - hepsi[i].son < 5000)
			continue;
		yakin = false;
		for (j = 0; j < axis.size; j++)
		{
			if (distance (axis[j].origin, p) < 450)
				yakin = true;
		}
		if (yakin || gorunur (p))
			continue;
		en_iyi = hepsi[i];
		en_yakin = d;
	}
	return en_iyi;
}

gorunur (p)
{
	goz = level.player getorigin() + (0, 0, 60);
	for (h = 10; h <= 74; h += 32)
	{
		tr = bulletTrace (goz, p + (0, 0, h), false, undefined);
		if (tr["fraction"] > 0.98)
			return true;
	}
	return false;
}

// free cover node 90-480 u around the player that nobody else holds
siper_bul ()
{
	dugum = getnodearray ("siper", "targetname");
	dost = getaiarray ("allies");
	oyuncu = level.player getorigin();
	en_iyi = undefined;
	en_yakin = 480;
	for (i = 0; i < dugum.size; i++)
	{
		d = distance (dugum[i].origin, oyuncu);
		if (d < 90 || d >= en_yakin)
			continue;
		dolu = false;
		for (j = 0; j < dost.size; j++)
		{
			if (dost[j] != self && isdefined (dost[j].siperim) && dost[j].siperim == dugum[i])
				dolu = true;
		}
		if (dolu)
			continue;
		en_iyi = dugum[i];
		en_yakin = d;
	}
	return en_iyi;
}

yanimiza_kos ()
{
	self endon ("death");
	level endon ("asker_dongusu_dur");
	self.kosuyor = true;
	for (t = 0; t < 40; t++)               // at most 60 s; the target moves with the player
	{
		n = self siper_bul();
		if (isdefined (n))
		{
			self.siperim = n;
			self.goalradius = 32;
			self setgoalnode (n);
		}
		else
		{
			self.goalradius = 200;
			self setgoalpos (level.player getorigin());
		}
		wait (1.5);
		if (distance (self.origin, level.player getorigin()) < 420)
			break;
	}
	self.goalradius = 160;
	self.kosuyor = undefined;
	self notify ("yanimizda");
}
