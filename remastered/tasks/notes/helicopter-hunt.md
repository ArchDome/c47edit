# C1_1: the helicopter hunts, 47 hides (owner, 2026-12-27 02:55)
Owner: "When the chopper comes out after killing the target, we should give time for the player to hide. Let's add more air conditioning units to give cover
for the player as the chopper sweeps the building. If it doesn't find you it goes into search mode around the level. Giving you the chance to sneak away."
Picture: helicopter-hunt/roof-cover.png (calculated, not played). Tool: fire-escape worktree tools/scratch/heli_plan.py, heli_draw.py (scratch).

## Today (read from C1_1_BlueLotusInHeli.sdl and measured in fire-escape.md)
- The Blue negotiator's alarm shows the helicopter at once; it cruises 6 points at 31-34 m (one at 18.6 m) round the park with 47 as "victim". HitmanVisible comes from
  the engine's own long sight. First sight after the first waypoint = arrival film, then attack; it hits a 47 on the west roof 18-20 s after the alarm and kills in about a second.
- Lost: 3 s, hover up, 15 s, then the same route again. There is no search that goes elsewhere.
- Cover: the roofs have only flat vents, 4 x 4 m and 76 cm high (Build01a_RoofC on the west and east roof, Build01_RoofD on the north). They hide nobody from above.
  West roof, standing 47, helicopter 26 m out and 8 m above the roof: 38 % of the roof is seen from all 8 sides. With six units 2.3 m tall: 8 %.
- From the stock height (12-15 m above the roof, and nearer) even tall units hide little: the helicopter must circle LOW and WIDE to be fair.

## The new hunt
| Phase | What it does | Time (first guess, tune in play) |
|---|---|---|
| Coming | heard before it is seen; no sight yet | Easy 35 s, Normal 25 s, Professional 18 s from the alarm |
| Sweep | flies to the roof nearest to where the shot came from, one slow circle, low and wide, then the other two roofs | 20-25 s a roof |
| Search | nothing found: a wide round over the streets and the exits, slower looks at crossings, now and then back over a roof | goes on, never gives up for good |
| Sees him | suspicion fills like a guard's (SUSPICION.md: seen before it hurts), then the arrival film once, then fire | about 2 s in the open, longer half covered |
| Lost him | circles his last known place once, then Search | 15 s |
- On the street: awnings, trees, gateways and house walls hide him; a calm walk among people is not looked at (it hunts a man on a roof), running or a gun in the hand is.
- A silent shot (the WA2000 is not sold here): the helicopter comes all the same with the negotiator's alarm, but it does not know which roof: it starts with a random one.
  The R93 is loud from now on (sniper-swap 58ae8187): it starts with his roof.
- The guards at the west lift and the fire escape (branch fire-escape-final) stay: hiding first makes the stairs less of a race.

## Cover
- West, east and north roof: 5 or 6 tall units each, 47 stands behind one and moves round it as the helicopter circles. No spot is safe for the whole circle.
- Model: VentPipes_01 of C1_4 (1 x 2.3 x 1 m, 48 triangles, same Hong Kong chapter), in pairs or with the roof's own flat vent as a base; a small hum like the
  existing Sound_VentExterior. Solid for 47, blocks sight AND shots.
- Keep free: the firing edge to the park, the lift door and its metal stair, the way to the fire escape (z 3560-3840 on the west face), 1 m lanes everywhere.
- No unit may let 47 jump to a place that was closed.

## Hard points
- The engine's helicopter sight (which ray, which range) must be read first: does it respect BlockSight meshes? If not, the units do nothing until our own check replaces it.
- VS_CRUISE with SetVictim turns towards 47 even unseen: the sweep must not look at him by magic (SUSPICION.md rule 4), so no victim until seen.
- Saves: hidden / coming / sweeping / searching and the clock must survive F5 / F9 (save-scripted-moments.md has only "hunting keeps hunting").
- Script size limit; a switch of its own `helicopter_hunt`, off until played.

## Proof
Hidden behind a unit through one whole sweep (moving round it) = alive, helicopter goes to Search; standing in the open = seen; the way down and out to the exit while it
searches; from each of the three roofs; F5 / F9 in every phase; three difficulties; a clip for the owner.
OWNER 2026-12-29: on Professional TWO helicopters; and the rule "shooter dead = it leaves" as in C2_2 (c2_2-searchlight.md). Cover must be calculated again for two.
## C4_1 has one as well (owner 2026-12-29)
The river helicopter: soldier script C4_1_SoldierInRiverHeli.sdl (ColombianHelicopter, an ArmedPerson, so a shooter is on board), its own controller, path RiverHelicopterPath, HelicopterController / Helicopter as single scene ints, victim = 47.
By walkthrough-c4_1.md it uses the soldiers' rule (a gun, knife or wire in the hand breaks the disguise). Same rules as the other two: shooter dead = it leaves; Professional = two (second flies the river the other way round,
half a round apart, so there is always a gap to cross). By day: no searchlight. The scene names only one helicopter: the second needs its own ints. The chopper that brings 47 stays single. C4_2 / C4_3: only a sound and the
arrival model's name, no hunting helicopter found. To check in the game: what the river helicopter does today when its soldier dies.
