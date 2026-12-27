# J3 — Q21 + Q25: `test_rating_level_tag` 0 slow-mo frames & C1_4 missing timer/suspicion HUD

## 1. What I read
- `tools/tests/test_rating_level_tag.py` (full)
- `tools/tests/test_saves_f9_early.py:1-90` (`laptop_off` pattern)
- `tools/re/headless.py:1501-1516` (`press`), `1710-1719` (`menu_start_level`)
- `plugins/c47menu/src/rating.rs:60-140, 280-360`
- `plugins/c47menu/src/badass.rs:1-180`
- `plugins/c47menu/src/slowmo.rs:1-180`
- `plugins/c47menu/src/laptop.rs:1-165`
- `git show 46fb19e -- plugins/c47menu/src/rating.rs plugins/c47menu/src/suspicion.rs`
- `tasks/QUEUE.md` (Q21, Q25) & `comms/data/history.jsonl` (`test_rating_level_tag`)

## 2. Are Q21 and Q25 one cause?
**No — they are two separate causes.**
- **Q25 (owner, playtest 041, C1_4 missing suspicion HUD and mission timer)** was already resolved on `main` (`8bc0839`): playtest 041 was built with preset `none` (`LiveTimer=0`, `Suspicion=0`) instead of `playtest023`.
- **Q21 (`test_rating_level_tag`: `tag == lv` passes, `c47menu_slowmo_test(0, 0) == 0` fails on a random one of `C3_1` / `C4_1` / `C5_1`)** is a **test-harness wall-clock vs lockstep race** in `test_rating_level_tag.py:39` interacting with `laptop.rs::lap_click_start` / `lap_tick`.

## 3. Ranked hypotheses for Q21

### H1 (High confidence — 90%): Wall-clock `lap_tick` (60–80 ms) races lockstep `g.advance(8)` in `test_rating_level_tag.py:39`
- **Exact code lines:**
  - `tools/tests/test_rating_level_tag.py:39`: `g.menu_start_level(lv); g.press("esc"); g.advance(8)`
  - `tools/re/headless.py:1502`: in lockstep (`lock=True`), `g.press("esc")` does `key_down("esc"); step(5); key_up("esc"); step(1)` — only **6 frames** (~2–5 ms wall time).
  - `plugins/c47menu/src/laptop.rs:82-120, 147-149`: `Esc` on the briefing laptop calls `laptop_power(h)` -> `lap_click_start(h, b"ButtonPower")`, which does **not** click immediately. It schedules `LAP_CLK_AT = GetTickCount() + 30 ms` (`state = 1`). The background worker thread (`lap_tick`, polling every ~10 ms wall clock) posts `WM_LBUTTONDOWN` at `+30..40 ms` wall time and `WM_LBUTTONUP` at **`+60..80 ms` wall time**.
  - `plugins/c47menu/src/badass.rs:140-149`: `PLAYING = f != LAST_CUI && !loading && !laptop_up() && !pd_hub_up()`.
  - `plugins/c47menu/src/slowmo.rs:72-73`: `if SM_ON.load(SeqCst) == 0 || !ba_playing() { ACTIVE = false; return; } *d(0) += 1;`
- **Concrete interleaving:**
  1. `g.menu_start_level(lv)` loads the level and opens the briefing laptop. Because game time runs under the briefing laptop (`now > 0.5`), `rating.rs::load_level` ALREADY finds `TAG == lv` and calls `load_weights()` (`SM_ON = 1`) — so `tag == lv` **passes**.
  2. `g.press("esc")` triggers `lap_click_start` (`LAP_CLK_STATE = 1`, due in +30 ms wall time) and returns after 6 lockstep frames (~3 ms wall time).
  3. `g.advance(8)` immediately blasts through **240 lockstep frames** of the static 2D laptop screen at uncapped CPU speed (`RUN_ALONE = True`).
  4. On a fast/warm PC, all 240 frames finish in **< 60–80 ms of wall time** (before `lap_tick` posts `WM_LBUTTONUP` and before the mission finishes dismissing the laptop and incrementing `CUI_FRAMES`).
  5. Result: `laptop_up()` stays `true` (and `CUI_FRAMES` stays `0`) for every frame of `g.advance(8)` -> `ba_playing()` is `false` on every frame -> `sm_frame` never increments `c47menu_slowmo[0]` -> **`sm == 0`**, while `tag == lv` is already true.
- **Why it hits a different level each run and got worse on repeated runs:** it depends purely on whether 240 lockstep frames of the 2D laptop complete faster than `lap_tick`'s 60–80 ms wall-clock click. On `3e3c4e1`, 2 of 3 runs already failed the first attempt and only passed on solo retry; repeated warm-cache runs on an idle PC run the 240 frames even faster, pushing the fail rate from ~67% to 6/7.

### H2 (Medium confidence — 10%): `g.press("esc")` lands when `laptop_up()` is false (too early or already down)
- **Exact code lines:**
  - `tools/re/headless.py:1717`: `menu_start_level` always calls `self.advance(10)` without checking `c47menu_laptop_up() & 1`.
  - `plugins/c47menu/src/laptop.rs:57-62`: `laptop_up()` uses `GetTickCount().wrapping_sub(*DATA) < ACTIVE_MS (400 ms)` (wall clock).
- **Concrete interleaving:**
  - If `advance(10)` ends before the briefing laptop opens, OR if a lockstep pause between `advance(10)` and `press("esc")` exceeds 400 ms wall time so `laptop_up()` momentarily reads `false`, `Esc` is not intercepted by `laptop_action` — either ignored during load (laptop stays up) or opens the Esc pause menu if the mission already started (`pd_hub_up() == true` -> `ba_playing() == false` -> `sm == 0`).

### H3 (Ruled out): Regression in `46fb19e` (`ai-fix`)
- `46fb19e` changed `sus_hero` (dead-47 rescan every 250 ms), `rt_level_frame` (reset `TAG_TRY`/`TGT` per hero), and `poll_objectives`. None of these affect `ba_playing()` or `SM_ON`: since `tag == lv` passes, `sus_hero_ptr(nv)` was non-zero, `load_level` ran, `NORATE` was `false`, and `load_weights()` set `SM_ON = 1`.

## 4. Proposed fix (diff for `tools/tests/test_rating_level_tag.py`)
Wait for the briefing laptop to come up, press `Esc`, and then wait in small wall-clock-paced steps until `c47menu_laptop_up() & 1 == 0` (the `laptop_off` pattern, with a small `time.sleep(0.05)` so the worker thread's 60 ms `lap_tick` always finishes before we count 8 s of mission play):

```diff
--- a/tools/tests/test_rating_level_tag.py
+++ b/tools/tests/test_rating_level_tag.py
@@ -7,7 +7,7 @@ Per level (default C3_1 C4_1 C5_1; argv: other LEVEL_ROWS names): menu -> level
 Pass: c47menu_rating_get(14) is the level tag, and the slow-mo meter runs frames (c47menu_slowmo_test 0,0 > 0).
 c47menu with [Menu] Rating=1 RatingCircle=1, [SlowMo] Meter=1.
 """
-import os, sys, shutil
+import os, sys, shutil, time
 HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
 sys.path.insert(0, os.path.join(TOOLS, "re"))
 import headless
@@ -36,7 +36,16 @@ def main():
     for lv in levels:
         g = headless.Game(None, lock=True, timeout=200, own_profile=True, unique_class=True, plugins=[asi])
         try:
-            g.menu_start_level(lv); g.press("esc"); g.advance(8)
+            g.menu_start_level(lv)
+            t0 = time.time()
+            while time.time() - t0 < 15 and not (g.plugin_call(asi, "c47menu_laptop_up") & 1):
+                g.advance(0.5); time.sleep(0.05)
+            if g.plugin_call(asi, "c47menu_laptop_up") & 1:
+                g.press("esc")
+                t1 = time.time()
+                while time.time() - t1 < 10 and (g.plugin_call(asi, "c47menu_laptop_up") & 1):
+                    g.advance(0.25); time.sleep(0.05)
+            g.advance(8)
             t = g.plugin_call(asi, "c47menu_rating_get", (14,)) & 0xffffffff
             tag = t.to_bytes(4, "little").rstrip(b"\0").decode("latin-1")
             sm = g.plugin_call(asi, "c47menu_slowmo_test", (0, 0))
```

## 5. Experiment to confirm
1. **Confirm H1/H2 before patching:** in `test_rating_level_tag.py` right after `g.advance(8)`, print:
   - `g.plugin_call(asi, "c47menu_laptop_up")`
   - `g.plugin_call(asi, "c47menu_lap")` (high 16 bits = finished power clicks)
   - `g.plugin_call(asi, "c47menu_badass_get", (7,))` (or read `c47menu_badass[7]`, frames with play time)
   - **Proves H1:** on a failing level (`sm == 0`), `c47menu_laptop_up & 1 == 1` (laptop still up!) and `c47menu_lap >> 16 == 0` (power click didn't finish during `advance(8)`), or `c47menu_lap >> 16 == 1` arrived right at the end.
   - **Proves H2:** `c47menu_laptop_up & 1 == 0` and `c47menu_lap >> 16 == 0` (pause menu opened instead of powering laptop).
   - **Disproves both:** `c47menu_laptop_up == 0` AND `c47menu_badass[7] > 0` while `sm == 0` (would point to `SM_ON == 0`).
2. **Verify fix:** run `test_rating_level_tag.py` 5 times in a row on `main` (expect 5/5 PASS) and `python tools/tests/mutate.py rating_level_tag` (expect both `Rating=0` and `Meter=0` red).
