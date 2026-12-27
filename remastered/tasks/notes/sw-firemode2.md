# sw-firemode2 (2026-12-23): playtest 042 - fire mode jam, dual pistols with uneven clips

Newest first. Branch sw-firemode2 from main baff3435.

## Evidence (12-23 afternoon)
- mutate.py fire_mode_toggle: baseline PASS 45 s; FireModeToggleFix=0 red (verdict) - proven.
- mutate.py dual_uneven: baseline PASS 96 s; DualKeepFiring=0 red ("no reload while the right gun has rounds" and
  "right gun keeps firing" FAIL - the 042 complaint); DualReloadBoth=0 red - proven.
- run_all dual_reload fire_mode_label signatures (after build_mod): 3 of 3 PASS.
- test_dual_uneven now also presses the reload KEY with right 0 / left 5: the reload runs, clips 7 / 15 (PASS) - so
  the input manager query answers the key (were it always 0, that request would be dropped).
- Unproven: only the UZI (toggle) and Hardballer + Beretta SD (dual) tried; a controller's reload button goes through
  the same ReloadWeapon action (pad_game posts its key) but was not run.

## 2) Dual pistols, uneven clips (401dc65d)
- Owner 042 12:30: "Hardballer 7 left, Beretta 15 right: when the Hardballer runs out that shouldn't trigger the reload;
  keep shooting with the right gun; when both are out, reload automatically when I click".
- Engine: the item's state handler 0xfdaf150 (lState 5, fire) calls hero 0x6dc(item) for a dry gun - after the shot
  that emptied it (auto mode) or on the next pull with clip < 1 (semi: pistols). dual_reload.rs already wraps 0x6dc
  (dr_request); before 042 any request started the right gun's reload when the right wasn't full.
- Fix: dr_request drops a request for a gun whose clip (+0xed) is <= 0 while the other gun has rounds, unless the
  player's ReloadWeapon action is pressed (input manager [sysi+0x37b1] vfunc 0x24 = System.dll 0x0ffa2380, (name,
  caller), ret 8 - the same query the hero's input handler 0xfde6f70 makes before its own 0x6dc; test_signatures line).
  The engine then keeps firing the loaded gun on its own (the dry one stays at 0). Both empty: the request goes
  through as before: right reload, then the left with RR_Mir_ (mirrored, 041 eyes 163). [Menu] DualKeepFiring=1.
- test_dual_uneven (RUN_ALONE, the dual_reload cached C1_4 with mirrored clips): right 6 / left 2, one click per 0.8 s.
  Run (12-23 ~14:10): clicks 1-2 left 1 -> 0, right 5 -> 4; clicks 3-6 right 3 -> 0, left 0, no reload; click 7 reload
  runs; end 7 / 15, clips UB_Reload_Gun then RR_Mir_UB_Reload_Gun. PASS.
- A run_all of it once ended "TIMEOUT after 900 s" with no output: it waited for 4 slots (RUN_ALONE) behind 9 other
  sessions' games; the direct run waited 510 s then passed.

## 1) Fire mode jam (6527cb0e)
- Owner 042 12:34: auto -> semi works, after a couple of switches X stops switching back.
- Cause (decompile + probe): X = item vfunc 0x4a8(0xb, 0) = HitmanDlc 0xfdad3e0, which returns at once when the item's
  state +0xcd already equals the asked state, except 5 and 0xc. The toggle leaves +0xcd = 0xb; the hero fires guns
  through its action queue, so shots in AUTO don't move +0xcd (a semi shot's release does: 12). So the 2nd X onwards
  was dropped until a semi shot or a weapon change. Probe (test print): 4>11, then 11>11 with the mode stuck.
- Fix: firemode.rs fm_toggle_hook - 0xfdad40b `cmp [esi+0xcd],ebx ; jne 0xfdad429` -> jmp stub: ebx == 0xb always
  goes on to 0xfdad429 (the handler's case 0xb only flips item+0xfe). [Menu] FireModeToggleFix=1. Exports
  c47menu_fm_fix (repeats let through | 1<<31 patched), c47menu_fm_calls (0xb messages that reached the item).
- Test trap: C1_2's script locks the controls (hero +0x8a1 = 0, MSG_CUILOCK, hero state bit 0x200) at gt ~26-41 s;
  X is rightly ignored then. test_fire_mode_toggle starts at gt 45 and waits out any lock before each press.
- test_fire_mode_toggle: before (main's build, laptop): 1 flip, 21 dropped. After: 26 of 26, 18 repeats let through.
