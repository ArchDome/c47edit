# The coin: sold in the laptop shop, thrown for real (branch coin-shop, 2026-12-25)

## The throw's numbers (c47menu.ini [Coin]; for basement-shift and other scenes)
| key | value | what |
|---|---|---|
| ThrowCm | 1200 | the key held for HoldMs or longer: it comes down this far from 47 on a flat floor |
| NearCm | 500 | a short press (up to 0.15 s); between the two it grows evenly with the time held |
| HoldMs | 800 | |
| LiftDeg | 15 | it leaves the hand this steeply; the way the camera looks (left / right only, not up / down) |
| FallCmS2 | 981 | gravity |
| WallBounce | 50 | % of its speed after a wall, mirrored off it |
| FloorBounce / FloorSlide | 30 / 20 | % of its speed up again / along, at each floor hit |
| RadiusCm | 1500 | who hears it, all round; and 4 m up or down (fixed in sound_event) |

Hand: 130 cm up, 30 cm in front of 47's middle (constants in coin.rs). The key is let go = the coin leaves.
Calculated (`tools/scratch/coin_flight_sim.py`, flat floor; not yet measured in the game):
- 500: heard 4.9 m away after 0.72 s, lies at 5.3 m after 1.0 s. 1200: heard 11.8 m away after 0.95 s, lies at 12.8 m after
  1.4 s, highest point 1.8 m.
- 1200 at a wall 1 m ahead: comes back past him, heard 3.3 m BEHIND him after 0.77 s. 500 at that wall: 0.8 m behind him.
- 1200 at a wall 6 m ahead: heard 2.7 m from 47, i.e. 3.3 m before the wall.

**Heard where it first touches a floor, at that moment.** That is the loud clink, and what a man would turn to; the last hops
are about a metre further and nearly silent. A wall it hits first tells nobody anything. One coin in the air at a time.
**Sound and walls:** as before. `sound_event` tells every living character with a script brain within RadiusCm (4 m up / down)
of the landing spot; no wall is asked about. So a guard in the next room still hears a coin that lands on 47's side, but the
spot he is told is on 47's side. The old coin (9 m ahead at 47's height, no wall asked) could be heard behind walls.
For a scene test: `c47menu_coin_throw_cm(cm)` throws without the key, `c47menu_coin` [4..7] = the spot last heard. With Shop=1 47
needs the item: `giveall`, or the ini's Shop=0.

## The flight (coin.rs)
1/60 s steps of game time, whatever the frame rate. Each step casts the scene's ray (vfunc 0x3c0, mask 5: the game's own camera
ray, 0x0fce7dcc) along the step. The ray block gives no surface normal (read: 0x0fe7bd40 writes only fraction, point and object),
so two more rays 1 cm beside it give the plane. The coin is only ever moved along a stretch a ray found free. More than 40 hits or 8 s in the air: it
drops to the floor below. 20 m below the throw: gone, unheard.
Mask 5 from outside sees 47 himself (test_camera_floor says so); whether other people stop the coin has not been tried.

Throwing needs a living 47 with nothing over the mission (keyhole.rs prompt_ok: no pause hub, menu, laptop, console, cutscene, load); a press
made or let go otherwise is forgotten. A load, a restart, another level or the in-mission laptop drops the coin in the air and
looks the loose coin up anew, also when the new 47 has the old one's address (coin_pure.rs; Antigravity's review of f11c79b4).
In the pause hub the coin waits in the air and flies on afterwards.

## The shop
- Item "Coin" (tools/rr_coin_item.py): in all missions C1_1..C5_2 and all 11 laptops; not in the training (no compass there), so with
  Shop=1 no coin can be thrown in the training. Copied from the compass; model, picture and sound made by code here. The row reads
  "Coin, unlimited"; $25 (ini Price; compass 80, kitchen knife 35). Row bit 0x0080_0100 (shop_rows.rs COIN).
- The checkbox is the game's own: ticked = paid, unticked = paid back, so it cannot be bought twice.
- **From mission to mission it follows the other items' rule** (read from code): the profile (Hitman.sav) remembers the loadout;
  the next laptop that has a shop ticks it again by itself if the money is there and charges the price again. C4_2 / C4_3 have no
  shop: there 47 has what he carries. Restart: the same laptop again, still ticked. Load: the mod's save holds the inventory
  by item name. An old save without a coin: he has none, nothing else changes.
- Without it the key throws nothing and says "You have no coin". giveall gives the coin, no money moves.
- [Coin] Visible=1: `RRCoinFly`, an object in every level, hidden at the start, is put into 47's room and moved with the coin; it lies
  10 s where it stopped. Sound: the item's DropSound (RR_Coin_Land), played through 47's room where it is heard. throw_any.rs / disarm.rs are not used.

## State
No game has run with this yet (ship.lock held). Checked without one: plugin builds; test_shop_rows_static and test_features_help
pass; all 12 missions and 11 laptops patched offline with no new validate errors; return sizes of the new engine calls; locale.
Guessed until played: how the coin looks in flight and in the (i) page, that moving RRCoinFly between rooms draws right, the money at a re-tick.

Game steps, in order (low priority, one after another):
1. `python tools/build_mod.py` in this worktree.
2. `C47_LOW_PRIO=1 python tools/tests/run_all.py signatures shop_rows_static features_help test_coin hear_bark c5_swat_search one_investigator lure`
   (test_coin matches test_coin_shop too).
3. `... run_all.py shop_buy shop_fill shop_menu_fixes shop_stale_state shop_slide_uv laptop_ syringe_c1_4 item_menu quick_items giveall many_items`
4. Look at tools/test-results/coin_shop_row.png, _bought, _flight, _wall, _none.
5. Only if all pass: `python tools/re/clip_coin_shop.py` -> tools/test-results/clips/coin_shop.mp4.
