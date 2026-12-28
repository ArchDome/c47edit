# Metal detectors and the "guard takes a dropped gun" rule (C3_1), paper only

Job 213. Nothing built, no game run. Marks: [script] = the clean level scripts / level data,
[code] = the engine code (HitmanDlc.dlc, read with tools/re/pe_util.py) or our plugin code,
[guess] = not checked. Addresses are at HitmanDlc's base 0x0fcc0000.

## 1. What does ZGROUP_MetalDetector test?

Short answer: only 47. Only what he carries. Only when he steps into the gate.

- The detector is the engine class in "MetalDetector.cpp" (vtable 0x0fecc0f0). [code]
- At start it finds the gate's children LampOn, LampOff and AlertBox, and the objects "HitmanGround" and
  "TrackLinkObjects". [code] (init 0x0fe24100, 0x0fe24380)
- Each update (0x0fe24590) takes ONE object: HitmanGround. If it is not 47, it logs
  "ERROR: Track object is not hitman" and stops. [code]
- It tests whether 47's position is inside the AlertBox (10 cm margin). [code]
- On entry it checks once. Then it waits until he leaves the box. Stepping in again checks again. [code]
- If 47 wears the outfit "PoliceSecurityForces" (the hotel police uniform), there is no check at all. [code]
  (vfunc 0x508 = 47's outfit name, as checkpoint.rs and suspicion.rs use it.)
- Otherwise it sends MSG_GETINVENTORYLIST to 47 and tests each item (0x0fe24410). [code]
- The item test: a weapon that is not "CloseCombatPiano*" (the fibre wire) sets it off; the item
  "BombXRay" sets it off; an item inside a carried item (a case) is checked too ("RiflePersuaderWood"
  is one named case). [code for the names and the order; guess that vfunc 0x484 means "is a weapon"]
- It never lists level items. It never looks at guards or other people. [code]
- So a gun lying in the gate, a thrown gun, a dropped gun: no alarm. [code]
- A guard or NPC who carries a gun through the gate: no alarm. [code]
- 47 drops his gun before the gate and walks through: no alarm, if the dropped gun leaves his
  inventory list. [code for the rule; guess that a dropped gun leaves the list]
- Whether the gun in 47's hand is in the inventory list. [guess: yes]

Who hears the alarm:
- The alarm turns the lamp on for 10 s and sends the script event MetalDetectorAlert (0x0fe24900). [code]
- It goes to every living character under TrackLinkObjects within 20 m (3D, squared distance
  4,000,000) of the gate group. Not only the nearest guard. [code]
- Only HotelGuard.sdl and HotelGuardPatrol.sdl handle it: NewTarget(47), AttackTarget. [script]
- HotelGuardExtra extends HotelGuard and passes unknown events to it, so the 4 extras most likely
  handle it too. [script; guess on how GSC passes it] (a2-challenges/CHECK.md says Extra does not.)
- TerroristGuard*, guests, bellboys: no handler, they ignore it. [script]
- The guards always attack 47, whatever set it off. The event carries no cause. [script]

C3_1 has five gates (rr_chal_facts.py's note says two; five is right). Hotel guards within 20 m at their
start spots [script, level data; patrols move]:
- C3-1_Facade (front door, 404, -80, -154): Police01_02_E 2.6 m, Police01_01_W 6.1 m, Police02_06_Patrol_E
  15.6, Police01_03_E 18.0, PoliceExtra02/Chief/03 18.8-19.5, Police01_04_W 20.0.
- C3-1_Corridor_202a: Police02_02_E 2.9 m, Police03_01_E 8.9, Police02_01_E 10.1, Police01_03_E 10.7,
  the four PoliceExtra 12.7-14.3, Police02_06_Patrol_E 13.4, Police01_04_W 17.5.
- C3-1_Corridor_207: Police02_04_W 3.5 m, Police02_07_Patrol_W 6.7, Police02_03_W 9.4, Police01_04_W 10.6,
  Police01_06_W 14.7, Police03_03_W 14.9, Police01_03_E 17.4.
- C3-1_Backroom: Police02_05_W 3.3 m, Police03_03_W 12.0, Police02_07_Patrol_W 17.2, Police01_06_W 17.9,
  Police01_05_W 18.2.
- C3-1_Corridor_303: Police03_01_E 2.0 m, Police02_02_E 9.6, Police02_01_E 15.2, then six more at 17-20 m.
- The 20 m reaches through floors (3D). [code + level data]

## 2. Does "guard takes a dropped gun" cover the C3_1 hotel guards?

The rule: secure_gun.rs + tools/rr_secure.py ("an idle guard who sees a loose gun walks to it, carries
it to a storage spot and puts it down"). [code]

Short answer: in the default build, no. It is off everywhere, C3_1 included.
- rr_secure.py is patched into levels only when throw_any or suspicion_stages is on. Both are "no" in
  mod/features.ini. [code]
- Even with throw_any on, the ini says [Throw] Secure=0 ("Off since playtest 018: guards crowd a gun but
  can't pick it up"). The plugin's search runs only with Secure=1. [code]

If it is switched on (throw_any = yes and Secure=1):
- The patch goes into the level's shared Scripts/AllLevels/Std/Guard.sdl. [code]
- HotelGuard (13 men), HotelGuardPatrol (4) and HotelGuardExtra (4) all extend Guard and pass unknown
  events up, so all 21 hotel police get it. [script; guess on GSC passing Msg_Sound up]
- TerroristGuard.sdl (3) extends Guard too. TerroristGuard01/02/06/07 were not read. [script / guess]
- Which guns: loose guns (gun type 1..4) under a level group, not hidden. Guns lying there at level start
  are ignored. [code]
- The gun must lie still for 2 scans (about 1 s). [code]
- Only the nearest living character gets the offer: within 8 m (flat distance), at most 2.5 m higher or
  lower, and a clear scene ray if farther than 2.5 m. [code]
- If that nearest one is a guest or a bellboy, he does not answer. He is skipped for 20 s and the next
  scan tries again. [code]
- The guard answers only when idle (iStatus 0) and 47 is not his target. [code, rr_secure.py]
- So after a detector alarm the guards hunt 47 and will not fetch a gun. [code + script]
- C3_1 has no storage spot in rr_secure.py, so he carries it to his own post (GuardPoint). [code]
- HotelGuardExtra sets GuardPoint=0. Where an extra walks then is unknown. [script; guess]
- A gun in a guard's arms does not set a gate off when he walks through. [code, from part 1]

Two other paths, also not "a guard takes 47's dropped gun" by default:
- suspicion_stages (off): the guard who ordered 47 to drop a gun fetches it (stages.rs Fetch ->
  secure_gun sg_order). Works without Secure=1. [code]
- disarm (on): a guard whose own gun was shot from his hand fetches that gun back (rr_disarm.py). Only his
  own gun. Any armed character, C3_1 police included. [code, from rr_disarm.py's notes; disarm.rs not read]

## What A3's drop test should check (C3_1, front gate, script log + guard states)

1. 47 in his suit, pistol in inventory, steps into the facade AlertBox: the alarm fires
   (Police01_02_E and Police01_01_W go to AttackTarget; with the challenge build, RR_StChLost bit 2).
2. Same, but 47 drops the pistol (G tap) 3 m before the gate, then walks through: no alarm.
3. 47 throws / drops the pistol so it lies inside the AlertBox, 47 stays outside 15 s: no alarm.
4. 47 unarmed walks through while that pistol lies in the box: no alarm.
5. 47 in the PoliceSecurityForces uniform with a pistol walks through: no alarm.
6. Build with throw_any = yes and [Throw] Secure=1: after step 3, does Police01_02_E log RRSEC /
   RRSECPICK / RRSECSTORE / RRSECPUT, and does he then walk through the gate with it without an alarm?

## Proven / not proven

Proven (on paper, this machine): the detector code tests only HitmanGround (47), only inside AlertBox, only
his inventory list, skips the police uniform, and sends the alert to every character within 20 m. The hotel
scripts attack 47 on the alert. secure_gun is off by default (features.ini, ini Secure=0).
Not proven: nothing was run. What vfunc 0x484 really tests (weapon? metal?). Whether the gun in hand counts.
Whether a dropped gun leaves the inventory list at once. Whether HotelGuardExtra really takes the alert and
the secure offer through its parent. Where an extra with GuardPoint=0 carries a gun. Whether the hotel
guards are idle (iStatus 0) at their posts. Patrol guards' distances change as they walk.
