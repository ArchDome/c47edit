# Trucks in the jungle + a no-disguise route in every mission (owner, 2026-12-25 ~02:15)

Write-up only; nothing built or run in game. After 043's playtest and the jump work (../jump-ideas.md). Pictures 1-3 here.

## Trucks (C4_3 first)
Owner's idea (Hitman 2, Hidden Valley): trucks drive the road, stop to be searched at the gate; 47 hides in the back (first person),
slips out before the search, back in before it leaves, rides into the camp.

- **C4_3 has WayPoints/TruckPath, a ZPATHGROUP nothing in the level refers to** (c47lvl.referrers = none): 69 points, 524 m,
  from the road by the river bridge (10661, -17116) through the south gate (Barrier 40340, -26180) to (44042, -26042) in the camp.
- Vehicles that move exist in C47: C1_1 Limo1Track / Limo2Track (points), C1_2 LimoPath. C2_2 has a parked truck with a
  walk-in room (C2-2_TruckInside_01, chassis C2-2_Pier_03). No truck model found by name in C4_1 / C4_2 / C4_3.
- H2 Hidden Valley = Scenes/C3-2a: TruckRegular, TruckSpline_01-10, TruckPatrol, ShootIntoTruckPos; animations Check_Truck,
  Climb_Truck, Climb_Off_Truck; engine / brake / horn sounds. H2's code can't be dropped into C47 (other engine version): use it
  as the reference for behaviour.
- Shipping: don't put H2 models / sounds in the public mod. Either build from C47's own C2_2 truck, or convert from
  the player's own H2 copy at install (as done for the Contracts animations, docs/MOD_PAGE.md), or make our own model.
- Unknown: carrying 47 on a moving object (the lifts do it: ZROOM ElevatorHouse), the barrier opening for the truck, saves
  mid-ride, guards / 47 in the road, whether the path height is on the road (some points have y 432-1603).
- 47 starts at the north-east; the path starts far west. The truck needs a stop he can reach.

## No-disguise route in every mission
Definition to test: own suit, no kills, no alert, start to target to exit, with an escape window at every guard.
Tools we have: levelmap.py (sight cones, routes), the headless driver.

Lee Hong's mansion (level data, start positions): 7 guards on the ground floor, 1 on the stairs, 3 on the top floor, 2 at the front
door, 1 on the dock. Script C1_4_TriadLeaderGuard.sdl. The map tool finds no patrol lists in C1_4 (some of these men have
a RunRoute state in their script, so a few may move). RedDragonMemberTriadHQPanicLivingRoom (424, 11629) sees most of the top
floor, including the way to the office.

Every C4_3 guard attacks 47's own suit (walkthrough-c4_3.md): a suit-only route must stay unseen. The owner's fence
hole is at (52209, -17149); two 18-man perimeter loops pass it.

Order: C1_4 mansion top floor -> C4_3 -> one mission at a time.
Risk: the C1_4 walkers have a history of saves problems (saves-handoff.md); every new route needs a save / load check.

## C4_1 (Find the U'wa Tribe): cross the bridge (owner, 2026-12-25)
Owner's idea: the bridge becomes a second, very hard way out of C4_1, straight towards the C4_3 camp. Far bank extremely
well guarded, endless reinforcements; sniping them alerts them and calls the helicopter. A stream of trucks; 47 can ride one
but must dodge several searches (jump out, hide behind wooden boxes on the far bank, climb back in before it leaves).
A mistake = found and shot. Only for a very skilled fighter or sneaker; freeing the chief's brother stays the easier way.

Found in the level data (picture 3; not run in game):
- C4_1 and C4_3 share coordinates. C4-1_Bridge_01#0 and C4_1_JungleSection_06 (road pieces 10100,-17600 / 14100,-22400 /
  17300,-24800) are in both. C4_3's TruckPath starts at (10661,-17116), at the far end of this bridge.
- C4_1's far bank is modelled; the road leaves it about (17300..18500, -28000). C4_1_JungleSection_07 (the rest) is only in C4_3.
- BarbWire_fence (8754, 208, -14150) spans the bridge deck. Whether it alone stops 47 is untested.
- Guards today: 3 at the near end (SoldiersAndOfficer1_22), 3 mid-bridge with IndianBrother (SoldiersAndOfficer2_21),
  TowerSoldierFront (near) and TowerSoldierBack (11113,-15672), the only man on the far bank.
- Helicopter_02 with a gunner (C4_1_SoldierInRiverHeli.sdl) exists; its 12-point path along the river crosses this bridge.
  Not known: whether it can leave the path to hunt.

Problems to solve:
1. IndianBrother and his guards stand on the deck: move them aside so trucks can pass. He only runs after shots, when no
   Colombian near him answers; many more guards nearby could stop the normal route working. Must be tested.
2. The mission ends by the chief's talk (SetMissionStatus 1): the bridge needs its own objective and exit.
3. DECIDED by the owner (2026-12-25): crossing the bridge skips C4_2 (The Jungle God) and goes straight to C4_3, arriving in the truck.
4. Endless reinforcements: a small group alive at once, refilled out of sight; reuse bodies. Counts in rating stats, saves.
5. Endless guards must not wreck the normal route: keep them on the far bank unless 47 crosses or attacks.

Build order: truck test in C4_3 (path exists) -> open bridge, guards, exit -> trucks and searches -> reinforcements + helicopter.
