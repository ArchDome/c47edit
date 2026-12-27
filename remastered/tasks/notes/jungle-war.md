# Bonus mission 3: war in the jungle (owner, 2026-12-27 05:26)
Owner: "For the jungle bonus mission, let's say it's an actual simulated battle between the soldiers and the natives. Let's really push the AI. War AI, holding
positions, ambushing patrols, tactics. It's chaos in the jungle, 47 is caught up in it all."
Story (bonus-missions.md): Jair Pardo wants the tribe's land for a data center and has bought the army for it. 47 wants Pardo, not the war.

## What we know (scripts read 2026-12-27; nothing run)
- In the original nobody fights anybody but 47: every attack script aims at iRefHitman. But AimWeaponAtThreat(ref) takes ANY person, FireWeapon / AutoFireWeapon follow it.
- NOT known, first proof: does a bullet from one man hurt another man, does the victim's death run normally, does he react. If not: our plugin does hit and damage.
- C4_1 alone already has 81 people, so 40-60 fighters is a sane start; frame time to be measured.
- Have already: hunt AI (search, cover places), jungle-cover, guard to guard calls, blow pipes and bows of the tribe as items (Blowpipe), footsteps, blood trails.

## Three layers
1. COMMANDER, one per side, every ~5 s: sees only what his people have reported. Picks for each squad: hold, attack, flank, fall back, reinforce, ambush.
2. SQUAD of 3-6 with a leader. One suppresses while the others move; never all reload at once; leader dead = a pause, then the next one leads or they break.
3. MAN: cover, aim, fear. Fear rises with near shots and dead friends, falls beside the leader; at the top he ducks, then runs, may come back.
The two sides are equally clever and play differently:
- SOLDIERS: rifles, radio (orders at once over the whole map), lines, patrols on the paths, hold bridge / camp / landing place, machine gun posts. Loud. Weak off the paths.
- TRIBE: quiet weapons and captured rifles, know every path, ambush: wait in cover on both sides of a path, let the first man pass, strike together, gone before help comes;
  carry their wounded and dead away, meet again elsewhere. No radio: runners and calls, orders take time. They defend homes: near the village they do not fall back.

## The front moves
6-8 places (bridge, village, camp, river bend, plane wreck, crossing, Pardo's post). Each is held, fought over or empty; men come back into it only from their own side's
rear (never beside 47, limited reserves). Without 47 the battle must stay open for ~15 minutes and never be the same twice (same seed = same battle, for tests and F9).

## 47 in it
- Nobody's friend. Soldiers shoot at once in the war zone; the tribe watches first (own suit = stranger, soldier's clothes = enemy). This is a level rule like the jungle's today, SUSPICION.md stays.
- CHANCES the war makes, never written on the screen: a shot covers his shot; a patrol lies dead in an ambush, uniforms for the taking; everybody looks at the bridge; a
  smoking gap in the line that closes in a minute.
- He can tip it: kill a leader and the squad breaks; cut the radio and the soldiers are deaf; take out the machine gun and the tribe comes over the bridge.
- Help the tribe openly and they know him: they let him pass, later they cover him. Kill one and it is over.
- Pardo watches from behind the army, moves with the front: if the line falls he runs for the plane. So the war decides where the target is.
- Rating: only 47's own kills count, never those of the war. Silent Assassin is possible: right through the middle of a war, and nobody ever knew he was there.
- Several endings of the battle; the newspaper tells the one that happened.
- Fair in chaos (mine): stray bullets hurt him less than aimed ones; he always hears who is close; nobody appears out of nothing.

## Order
0. PROOF in the game: one soldier shoots one tribesman and the other way round. Everything hangs on it.
1. The war as a pure rule without the game, seen from above as a film: the owner judges the tactics on the phone before any of it is in the game.
2. One ambush of one patrol in a copy of C4_1. 3. Two squads and the bridge. 4. Commander and moving front. 5. Pardo, 47's chances, rating.
Switch jungle_war off by default, only in the bonus level's copy. The same brain later serves the SWAT raid of the epilogue and the "battle" kind of contract.
