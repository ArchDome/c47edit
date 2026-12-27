# bodies-room: the second look at bodies after a load measures in the world (2026-12-25, autopilot shift)

State: cargo check passes. **Not run in a game.** Split off disarm-room, which waits for the owner's A/B pick; this half does not touch it.

- checkpoint.rs puts a body down again after a load only if it is more than 1 m from its saved spot. The saved spot is a world
  place (vfunc 0x190), the body's was read from its group's +8, its place in the room it hangs under. In a room off the level's origin
  (C1_4 has 26, C5_1 55, C3_1 120) every body counted as fallen and was put down again although it lay right.
- Now both are world places (sedative::world_spot). No place to be had = put down, as before.
- Read from code. What the player sees of it is not known: the body goes to the place it already has.
- Left: test_saves_ragdoll, test_saves_bodies, test_saves_special_bodies, test_saves_dead. test_saves_dead's basement man
  (AsianBodyguard_sf_strg_HallRoomCorr4) lies in such a room. draw-save and fire-axe also edit checkpoint.rs, elsewhere in it.
