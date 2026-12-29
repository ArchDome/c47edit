# C2_2: an alarm calls a helicopter with a searchlight (owner 2026-12-29) - PLAN, nothing built
Owner: "I have an insane idea. If an alarm goes off in C2_2, can a helicopter arrive with a searchlight?"
Yes, on paper. C1_1 has the whole helicopter (model, rotor, sound, flight classes); its hunt (coming / sweep / search / sees him / lost him) is built for C1_1 as the switch helicopter_hunt (off until played).
The engine has moving spotlights (muzzle flashes are ZSPOTLIGHT) and a visible light cone (ZVOLLIGHT); C1_1's helicopter has no light in its object list. C2_2 has its own ship alarm sound.
## Rules (fit SUSPICION.md: seen before it hurts; nobody knows by magic)
- Comes only with a FULL alarm (guards call it, the ship's siren sounds), once per alarm. A lone suspicious guard does not call it. Heard first: Easy 35 / Normal 25 / Professional 18 s, as in C1_1.
- It is Boris's own, no police: he smuggles arms, he would never call them.
- The beam sees, nothing else does: outside the beam the helicopter is blind. In the beam suspicion fills in about 1.5 s (disguise: slower, a man in the right clothes walking calmly is passed over; running or a gun is not).
- Found: the beam stays on 47 and every guard who sees the lit place knows where he is. The helicopter itself does not shoot (first version): the light is the danger.
- He breaks it by a roof, a container gap, under the pier, inside the ship. 5 s without him = it circles the last place, then searches again. After 3 minutes without a find it leaves.
- The lamp can be shot out (one good rifle hit): it goes on circling blind, then leaves. Counts as noise, never as a kill.
- It lights a body lying in the open: hide them.
## Path
Quay and the two gates, containers, silos, along the ship's deck; never into the ship. Low and slow (15-20 m up), a beam circle about 6 m wide, moving at a walking man's pace, so it can be read and dodged.
## Hard points
Beam against walls: the light must stop at roofs and containers (own ray per frame, lit circle drawn there), else it shines through. Frame rate on the quay. C2_2's sky brightness: the beam must be seen. Saves in every phase. The
two password gates must stay solvable during an alarm. C1_1's helicopter moves per frame: the time-scaling cure (helicopter hunt) comes first. Script size.
Order: after C1_1's hunt has been played and liked; it is the same machine with a lamp. First step: a 10 s clip, helicopter + beam over the quay, nothing hunting.
## DECIDED by the owner 2026-12-29 (replaces "does not shoot" and "after 3 minutes it leaves")
- A SHOOTER is on board. Light and shooter are two separate targets: shooter dead = it still follows 47 with the light and shows him to the guards; light out = the shooter still hunts, sees only what a guard sees, poorly in
  the dark; BOTH gone = the helicopter flies off. It does not leave by itself; it can only lose him and go on searching.
- PROFESSIONAL: every hunting helicopter is doubled: two in C1_1, two in C2_2 (each with its own light / shooter). Not the one that brings 47 somewhere in a film.
My reading, told to the owner: shooter fires only at a 47 who is lit or seen, about 1 s after the light has found him, bursts, poor aim while flying (SUSPICION.md: seen before it hurts). He is a guard: his death counts for Badass, costs
Silent Assassin, is on the cleaning bill (falls into the harbour or stays in the seat). The light is no kill. Weapon: what Boris's men carry.
Two at once: never both on the same side: one follows, the other cuts off; while searching they take separate halves. Their beams never cross the same way out at the same time, else no way through. C1_1's cover was planned for
ONE helicopter: roof-cover.png must be calculated again for two before that is switched on. C1_1's level has one helicopter with fixed names (HelicopterController, victim, route): a second needs its own copy of all of it.
Sound: two rotors must not be twice as loud. C1_1: does the helicopter there leave when its shooter is dead? Same rule (no light there by day).
