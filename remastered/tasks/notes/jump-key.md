# Jump key (owner 2026-12-23), branch jump-key

Owner: "in the console, enabling ip_debug 1 and then holding j allows 47 to jump! Lets add this to the game. Lets bind
jump to left alt. And now speed up time is moved from left alt to middle mouse button".

## What the jump is (HitmanDlc / system.dll at preferred bases)
- Not a teleport: a real engine jump. 47's class registers its actions from a .data table; one entry is
  `{"Jump", 0, "VK_J", "0"}` at 0x0feefd70 (next to DropBody = VK_RBUTTON, flag 1). Flag 0 = debug action: the input
  manager reports it only while ip_debug (sysinterface +0xa75) is on. The debug key getters in system.dll
  (sysinterface vfuncs 0x3c / 0x40 / 0x44 = 0x0ffacc50 / cb0 / d10) return a key only with +0xa75 != 0 (or +0x38f1).
- The hero physics update 0x0fde9c60: unless state [+0x3034] & 0x400, it asks the input manager
  (sysinterface +0x37b1, vfunc 0x24 = 0x0ffa2380(name, caller), ret 8) for "Jump" (`push 0x0fef0170` at 0x0fde9d63,
  `call [eax+0x24]` at 0x0fde9d68):
  - held and charge [+0x2f66] (f64) < 0.48: charge += (0.5 - charge) * 0.2 - per FRAME (about 15 frames to full);
  - else: if a contact ([+0x2ea9] / [+0x2ead] +0x100, bit 8) is on the ground, vertical speed = charge * 120 * [+0x2f76]
    (f64, 1.0) (then gravity 6 a frame); charge = 0. So a mid-air press does nothing in the engine either.
- Landing (same function, tail): state bit 0x2000 = in the air (height left at +0x76e), 0x8000 = going up faster than
  10; touching down with a drop > 500 cm kills (hero vfunc 0x920(1)) unless the floor is a `_DisableFallDie_` area -
  the same rule as walking off a ledge; else Jump_Landing (hero +0x2e2d; vertical speed < -49) or Jump_Land_Soft
  (+0x2e31). After a full jump on flat ground: y offset -16 cm for ~17 frames (the landing clip), then standing.
- Probe (stock C1_4, no plugin, lockstep; charge 0.5 written once): +234 cm in 8 frames, down 17 frames later, health
  unchanged, state 0x100 -> 0x8100 -> 0x100. Running: about 1.1-2 m forward during the jump.
- Not checked: stairs, ledges, ladders, guards' reaction (no time before the 042 cutoff). The engine's own 0x400 test
  and ground test are in front of the mod's guards; ladders were not found in the state bits yet.

## The mod (c47menu jump.rs)
- [Menu] JumpKey (VK, default 164 = Left Alt; 0 = off, no patch), JumpPower (% of the engine's full charge, 100).
- Window hook leaves a request (menu / laptop / console up -> none). Modifier keys (Alt, Ctrl, Shift, Win) jump on
  RELEASE when no new key or button came in between, the window kept focus and the key was down < 600 ms: Alt+Tab,
  Alt+F4, Alt+Enter never jump; the Alt key-up is eaten (no window menu). Other keys jump on press. One press = one jump.
- A 5-byte stub replaces `push "Jump"` at 0x0fde9d63 (bytes and the string checked first): on the game thread, inside the
  update, right before the engine's query, a fresh request (< 250 ms) sets the charge to full; the engine's not-held
  branch launches at once (the same height at any frame rate; holding J charged per frame). The query is untouched, so
  ip_debug's J still works; ip_debug stays off.
- Refused (c47menu_jump[3] / [4]): 1 cutscene playing (skip_hint cs_playing), 2 dead, 3 dragging a body (state
  0x200000 / 0x400000), 4 crouched (the mod's crouch), 5 in the air (state 0x2000 / 0x8000 or no ground contact - at the
  top of a jump the state word is already 0x100 again).

## Speed up time -> middle mouse
- Fast forward = RRFastForward (ffwd.rs, window.rs). Default VK 4 (VK_MBUTTON) in the plugin and the build's ini
  (FastForwardKey=4); WM_MBUTTONDOWN / UP hold it. The engine's scan code for the middle button is 0x166 ("Mouse 3",
  system.dll key names: 0x164 / 0x165 / 0x166 = Mouse 1-3); native_keys.rs maps VK 4 <-> 0x166 for the two rows whose
  handler takes the button (fast forward, jump); other rows ignore a mouse binding as before.
- Existing Hitman.cfg (playtest folders): no RRJump mapping yet and RRFastForward on Left Alt (56) -> at start fast
  forward moves to the middle button once (mapping + file), so Left Alt does only Jump (c47menu_nk_moved = 1).
- Presets: WASD (recommended) = Jump Left Alt, fast forward middle mouse. IOI original keeps the same two (the stock WSAD
  table uses neither Left Alt nor the middle button, so nothing is cleared).
- The "All mod keys" page lists Jump (read-only) and names VK 4 "Mid mouse".

## Tests
- Bug found by the test (12-23 03:45): ticks stored as tick | 1 made a same-ms tap / request read as 4294967295 ms
  old ("held too long" / stale) about every second time; now a signed difference (jump.rs since()).
- test_jump (new, C1_2 crouch copy): tap / mid-air / long hold / Alt+Tab / console / crouched / running / ip_debug off.
- test_fast_forward: middle button 4x, Left Alt 1x, T 1x, Right Alt 1x, console 1x.
- test_key_presets / test_native_keys: the new defaults (OWNER_1223 overrides the frozen OWNER_041 for the two rows).

## 12-23 review fix: a cleared Jump key could never be bound again (branch jump-clear)
Clearing Jump writes [Menu] JumpKey=0 and Hitman.cfg RRJump SCode 511. jp_init read JumpKey 0 as "feature off" and
left the stub out, so JUMP_ON stayed 0 and nk_init hid the row for good. Now jp_init also installs when
cfg_scan("RRJump") == 511 (the stub does nothing while JUMP_KEY is 0; nk_set from the key list makes it live).
Feature off (build_mod JumpKey=0, no 511 mapping) still installs nothing. Proof: tools/tests/test_jump_clear.py
(clear on the key list -> relaunch -> row there -> bind K -> K jumps in C1_2); MUTATE const MENU_ASI 'nofix' =
a pre-fix build in tools/test-results/jump_clear/nofix (rebuild it by reverting the jp_init line if it is missing).

## 12-23 (after 042): hold to charge, like debug J (branch jump-charge)
Owner 042: "the jump height is controlled by holding down J, you see 47 bending his knees, and the longer you hold J,
the deeper he bends. Please bring that to Left Alt."
- The knee bend IS the charge: 0x0fdeb6d0 computes the legs as (1.0 - charge [+0x2f66]) x [+0x2e65], half length at
  the full 0.5. 47's height (+0x8ec) sinks with it: 15-19 cm after 4 frames, 43 cm at full.
- The stub now answers "held" for the engine's query while the key is down: 3 more paths in it (`mov [JP_HELD], eax`;
  `cmp`; held: `add esp,8` (its return address + the pushed ebx) / `mov eax,1` / `push site+8` / `ret` -> `test al,al`).
- The engine's held branch needs "held AND charge < 0.48", and its failure falls into the NOT-held branch: at 0.48 it
  jumps by itself (debug J: an automatic full jump ~15 frames into the hold). So the stub keeps the bend <= 0.4799
  while held and writes the release's charge (JumpPower x the hold's level) itself; the engine then launches with it.
- The charge follows GAME time (sysinterface +0x37c5) as the engine's per-frame rule at 60 fps: level = 1 - 0.8^frames,
  ~0.25 s to full - same feel at any fps. The stub leaves (target - 0.1) / 0.8 so the engine's own +(0.5 - c) * 0.2
  lands on it. A press the update never saw still gets one frame (a hop).
- Measured (test_jump, C1_2 lockstep): 4 frames held -> charge ~0.3, rise ~84-119 cm from the bend; 30 frames -> 0.499,
  234 cm from the bend (191 from standing height: he starts 43 cm lower). A long hold no longer cancels.
- Found: skip_hint cs_playing() dates a moved cutscene frame count when it LOOKS - asked first long after C1_2's car
  cutscene it read "playing" for 300 ms (the first jump after it refused). The stub asks it every update now.

## Alt + a letter: no Windows beep
Account 3 (042 focus_log 12:26:18 Alt+S): WM_SYSKEYDOWN -> TranslateMessage's WM_SYSCHAR -> DefWindowProc's
WM_SYSCOMMAND SC_KEYMENU (lParam = the key) -> no menu bar -> beep. window.rs sys_menu_msg (first in menu_proc after the
focus log) swallows WM_SYSCHAR and SC_KEYMENU with a key (not ' ': Alt+Space keeps the system menu) - everywhere, the
front end has no menu either. WM_SYSKEYDOWN is untouched: Alt+F4 / Alt+Enter as before. [Menu] NoAltBeep=0 = stock.
c47menu_sysmenu counts both ways. Proof: test_alt_beep (MUTATE NoAltBeep=0).

### Where it stands (12-23 ~14:10, before the owner's reboot) - branch jump-charge
- Done and green: test_jump PASS (run5), test_alt_beep PASS (alt3); lint clean; plugin built.
- Left: `mutate.py test_jump` (its first try died on a non-literal MUTATE, fixed: ASI_FROM is a plain string; the
  sabotage build is tools/test-results/jump_charge/tap/c47menu.asi = main's 042 jump.rs, rebuild it from
  `git show main:plugins/c47menu/src/jump.rs` if the folder is gone). `mutate.py test_alt_beep`: proven (baseline
  PASS 116 s; NoAltBeep=0 red, 641 s - DefWindowProc's menu mode stalls the loop). Then report the tip to the
  coordinator. One game test at a time (low memory).
- 12-23 19:52, after merging main 40e2d8a0 (dc4b2b2c): test_jump PASS 14/14, test_alt_beep PASS 8/8,
  mutate.py test_jump proven (baseline PASS; feature_off jump, JumpPower=20 and the 042 tap build each red).
  Ready to merge.
