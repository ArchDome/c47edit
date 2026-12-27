# What's New in Playtest 041 (since 040)

A plain-language summary of what changed since Playtest 040.

---

## Movement & Controls

- **Crouch-walking** (hold `Ctrl`) in all 8 directions now uses a Contracts-style half-kneel (right shin low) without the kneeling leg snapping up once per step. *(Trade-off: feet no longer adjust on kerbs or stairs while crouch-walking.)*
- **Sneaking** (`Space`) forward and on both forward diagonals now takes full-length steps with feet on the ground instead of short, lifted steps (same kerb/stairs trade-off as crouch-walk).
- **Strafe right** (`D`) no longer slides the feet.
- **Walking speeds** across all movement directions now match *Contracts* within 10% (sneak left/right keep *Codename 47*'s slower pace).
- **Mission start**: 47 no longer spins ~150° on the first few frames of a mission.
- **Garrote**: Looking around with the mouse during a strangle now leaves 47 facing where the camera looks afterward, instead of ~20° off.
- **Key rebinding**: Every mod key is now a row in **Options → Mouse & Keyboard** (scroll down), alongside **Crouch** (Hold / Toggle) and **Load default**, and persists across restarts.

---

## Saves & Loading

- **Same-name NPCs** (*Ambush at the Wang Fou Restaurant*, *The Lee Hong Assassination*): Saving (`F6`) and loading (`F9`) in levels with multiple identically named guards or waiters now returns each one to his own spot instead of stacking them together.
- **Early `F9` quickload**: Pressing `F9` right after a level starts or restarts is no longer undone by the mission's startup routine.
- **Patrol facing** (*Say Hello to My Little Friend*): Loading a mid-route save of the guard who patrols around the building keeps him walking his route instead of turning him around to face 47.
- **Lying items** (*Ambush at the Wang Fou Restaurant*, *The Lee Hong Assassination*): Quickloading (`F9`) after picking up and dropping several guns restores lying items accurately with no extra AKs or missing weapons.
- **Asylum** (*The Setup*): Quickloading (`F9`) after `F5` reliably restores 47's position, inventory, and dead NPCs instead of occasionally restarting the mission bare.
- **Death restart**: Clicking **OK** on the laptop's "restart?" prompt after dying now always restarts the mission.

---

## Combat, Stealth & World

- **Dual-pistol reload**: The left pistol now plays its own mirrored reload animation (right first, then left), reloads when only the left gun is low, and reloads automatically on an empty clip without losing ammo if interrupted.
- **Thrown knives & distractions**:
  - Throwing a knife at an idle guard now kills and ragdolls him properly and counts as a kill.
  - Throwing a knife or bottle near 3+ idle guards while unseen draws only the **nearest** guard to investigate; the others turn their heads toward him for ~4 seconds and stay put.
  - Knife-killing a guard with others nearby draws only one investigator instead of alerting the whole group.
- **Shell casings**: Spent casings stay on the floor 4× longer (12 seconds, up to 40 at once).
- **Water drowning** (*Lee Hong Assassination*): Walking into the sea below the HQ now sinks and drowns 47 instead of leaving him standing on the waterline.

---

## HUD, Visuals & Audio

- **Detection arrows**: Fixed to point in the correct direction again.
- **Binoculars**: Added a clean `m` unit label after the `DIST.` readout.
- **Debug Silent Assassin stats**: Slightly scaled down the left-hand column so it no longer overlaps the slow-mo or suspicion bars.
- **Restored dialogue**:
  - *The Setup* (*C5_1*): The orderly's final line (operating theatre, then right) now plays out in full.
  - *Traditions of the Trade* (*C3_1*): Walking up to the 2nd-floor casino barman triggers his restored *"What's your poison?"* line and 47's *"Arsenic, but Scotch will do."* reply (once per mission).
