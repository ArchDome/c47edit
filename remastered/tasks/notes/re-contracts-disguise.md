# re-contracts: how Hitman: Contracts sees through 47's disguise (2026-12-04)

The owner's preferred model (coordinator, 2026-12-04):
- **H2:** guards grow suspicious of a disguised 47 from proximity alone, very aggressively.
- **Contracts:** the same mechanism, but slower. This is the owner's favourite.
- **Blood Money:** never from proximity, only on illegal actions.

Source: `HitmanContracts.exe` decompiled with ReVa (program `/HitmanContracts.exe`, base 0x400000, not relocated),
plus disassembly for the float constants. **V** = read in code, **I** = inferred, **G** = game run.
**Update 2026-12-04, second window:** the recognition rule was confirmed in game with scripted input (section 7).
The key addition is the evaluator **mode** (struct +0x72): recognition runs only in mode 0, and every NPC starts in mode
1.

## Short answer

- **Engine side, every living NPC (V):** each NPC runs a fuzzy-logic "awareness" evaluator on 47 **once every 16
  frames** (V + G, section 8: the throttle 0x465220 compares the frame counter's low 4 bits with actor+0x4f3; the
  earlier "every 1-3 frames" was wrong). The evaluator is 0x51c930; its per-NPC struct is at actor+0x687.
- **Real outfit, in game (G, section 8):** the formula below matched every measured step (walking and running,
  1-2.8 m). A same-outfit guard recognised 47 2.3-3.5 s after he started examining him when walking past, and 1.7 s
  when running past. Then he shot 47.
  - Inputs: distance, the angle of 47 in the NPC's view, and 6 "how 47 behaves" values that ramp in and out over time:
    moving, running, sneaking / aiming, a carried body, ...
  - Output: hint messages posted to that NPC's own script: TurnAround, TooClose, Protective, Angry, ExamineHitman,
    ActingStrange, **Recognized**.
  - The NPC's script decides what each hint does.
- **Seeing through the disguise = the Recognized hint (V):** a per-NPC progress value that fills while three things
  hold:
  - the NPC is "examining" 47
  - **47's dress counts as good for this NPC (dress quality > 0.9)**
  - he stays near
- **Progress per evaluation (V):**

  `progress += R x 0.0001 x (R / distance) x (1 + 3 x run)`

  - R = this NPC's recognition distance (default 600 cm)
  - run = 0..1, rises 0.3 per second while 47 runs
  - At progress > 1.0 the NPC gets Recognized and progress goes back to 0.
  - Each new examination also starts again from 0. There's no slow decay: the reset is the decay.
- **Who can see through it (V for the engine, I for the levels):**
  - Scripts set R and the dress quality per NPC, with `UpdateHMDressParameters(fRecDist, fDressQuality, fTrespass)`.
  - Scripts can turn the hint off per NPC (`WantRecognizedHints`; on by default).
  - So "only guards of the same outfit see through it" is level-script data, not engine code. The gate only says:
    recognition happens only where 47's disguise is good for that NPC.
- **Running makes it 4x faster and widens every distance band by 6 m (V).**
  - Walking, standing and sneaking leave the factor at 1.
  - A carried body, sneaking / aiming and the tension level are separate inputs. They drive the other hints (TooClose,
    ActingStrange ...), not the recognition speed.
- **No meter in Contracts (V):** no HUD string, texture or code for a suspicion meter (searched: suspic / meter /
  threat). The player only sees NPC reactions. Blood Money added the meter.
- **For C47:** C47 has a meter (suspicion.rs) and a tuning table (detection.rs). Section 5 maps Contracts' rule onto
  it.

## 1. The evaluator and when it runs (V)

- **Actor update 0x518d20** (NPC actor vtable 0x723228 slot 0x2e4/4) runs these steps for a **living** NPC
  (vfunc 0x498):
  1. Throttle with 0x465220(n, frame#): n = 1, or **3 while actor+0x6f9 == 1**. Times 4 when the NPC's geometry isn't
     drawn (geom +0x3c bit 0x1000 clear).
  2. If 47 is within **1500 cm** (vfunc 0xf0), refresh actor+0x725 = 47's angle in the NPC's view (vfunc 0xe4).
  3. Call **0x51c930** with ecx = actor+0x687.
- The struct is initialised by 0x51c6c0 from the actor ctor 0x518700:
  - flags +0 = 0xf1, flags +1 |= 7
  - **+0x66 = 600.0** (recognition distance R), **+0x6a = 300.0** ("CheckHitman" radius, below)
  - timers -100
  - the 7 hint message ids: Hint_TurnAround, Hint_Angry, Hint_TooClose, Hint_Protective, Hint_ExamineHitman,
    Hint_Recognized, Hint_ActingStrange
- **Hint filter 0x51c890:** a hint reaches the NPC's script (0x440040, a message to itself) only if its enable bit is
  set:

| struct bit | hint |
|---|---|
| +0 bit 0x01 | master switch |
| +0 bit 0x20 | TurnAround |
| +0 bit 0x40 | Angry |
| +0 bit 0x10 | TooClose |
| +0 bit 0x80 | Protective |
| +1 bit 0x01 | ExamineHitman |
| +1 bit 0x02 | Recognized |
| +1 bit 0x04 | ActingStrange (I) |

- `WantRecognizedHints(int b)` (native 0x59d300) sets actor+0x688 bit 0x02, which is struct +1 bit 0x02.
- **CheckHitman:** with struct +0 bits 0x02 and 0x08, if 0x51c820 is true and 47 is closer than +0x6a (300 cm), the
  NPC's script gets `CheckHitman`.

## 2. Inputs (V)

**From 47:** hero +0x1497 "fuzzy state", updated every frame by 0x537f30, dt = g_pSysInterface+0x40 (seconds).
Scripts can read it with `GetHitmanFuzzyState(a..f)` (native 0x59b0f0). Ramp-up / ramp-down rates are per second.

| field | rises while | up / down | meaning |
|---|---|---|---|
| +0x1497 [0] | hero vfunc 0x360: +0x47c & 0x19 | 0.5 / 0.5 | moving (I: walk keys) |
| **+0x149b [1]** | vfunc 0x35c: +0x47c & 0x02 | **0.3 / 0.3** | **running (I: run cancels the sneak toggle, 0x535c70)** |
| +0x149f [2] | vfunc 0x368: +0x47c & 0x400 or +0xbb6 & 0xa, or hero byte +0x121c | 0.5 / 0.3 | sneak / aim (I) |
| +0x14a7 [4] | hero byte +0x1370 | 0.5 / 0.3 | (I) |
| +0x14ab [5] | +0x47c & 0x800 | 0.5 / 0.3 | (I: weapon action; the same bit makes the hero call vfunc 0x4b8(0)) |
| +0x14b3 [7] | hero +0x133f != 0 | 0.5 / 0.3 | carrying / dragging a body (+0x133f = the body, set by the drag action) |
| +0x14a3 [3] | eases toward [8] by 0.1/s, plus a [10]-rate ramp | - | tension / trespass composite (scripts set [8..10]) |

The bit meanings marked (I) come from the input handler 0x535c70 (key handles at hero+0xd19..+0xd91), not from a run.

**Distance bands** in cm (each clamped 0..1); s = running [1]:
- near = (d - (170 + 600 s)) / (100 - (170 + 600 s)): 1 at <= 100 cm, 0 at >= 170 cm walking (770 cm running)
- mid = (d - (620 + 600 s)) / (450 - (620 + 600 s)): 1 at <= 450, 0 at >= 620 walking (1220 running)
- far = (d - 1500) x -0.002: 1 at <= 1000, 0 at >= 1500
- R band = (d - (R + 100)) / ((R - 200) - (R + 100)): 1 at <= R - 200 (400), 0 at >= R + 100 (700)

**Angle:** behind = (|angle| - 50) x 1/130. 0 when 47 is within 50 deg of where the NPC looks, 1 at 180 deg.
"In front" is 1 - behind.

**Timers** (0x51dc30(now, t + a, t + b) = a membership that falls over time): last TurnAround + 10 / + 2 s,
+0xe + 3 / + 0.5 s, +0x1a + 30 / + 20 s, +0x12 + 9 / + 6 s, +10 + 7 / + 4 s.

**Per-NPC, from scripts:**
- `UpdateHMDressParameters(fRecDist, fDressQuality, fTrespass)` (0x5999b0): +0x66 = R, **+0x36 = dress quality
  (0..1)**, +0x42 = trespass (0..1)
- `SetStateEvalFloatProperty(key, data)` (0x5994a0) keys `HMVeryClose`, `HMTrespassLevel`, `TenseLevel`, `AwareLevel`
  (+0x32 ...), plus `SetStateEvalIntProperty`

## 3. Recognition: the exact rule (V, 0x51d490..0x51d629)

1. **Start of an examination:** when the "examine" rule fires (its fuzzy value > 0.2):
   - progress (+0x1e) = 0
   - examine window end (+0x12) = now + (1250 / R) x k. k = float [[g_pGameData+0x18] + 0xb8d] (I: a difficulty /
     level factor); at R = 600 the window is 2.08 x k seconds.
   - the NPC gets Hint_ExamineHitman
2. **Accumulate, once per evaluation,** while all of these hold:
   - (now < window end or progress > 0.75) and **dress quality > 0.9**
   - the attention input e8 > 0.4, or e8 > 0.2 with running > 0 and progress >= 0.75 (reconstructed from the branches)

   Then: `progress += R x 0.0001 x (R / d) x (running > 0 ? 1 + 3 x running : 1)`
3. **progress > 1.0:** Hint_Recognized (if enabled) and progress = 0.

Worked numbers (R = 600; evaluations a second depend on the frame rate, because nothing is dt-scaled: Contracts
evaluates every frame, or every 3rd for NPCs in state 1):

| 47 at | walking: add per evaluation | evaluations to recognise | running fully: per evaluation | evaluations |
|---|---|---|---|---|
| 1 m | 0.36 | 3 | 1.44 | 1 |
| 2 m | 0.18 | 6 | 0.72 | 2 |
| 3 m | 0.12 | 9 | 0.48 | 3 |
| 6 m | 0.06 | 17 | 0.24 | 5 |

At an effective ~10 evaluations a second (I: 30 fps, every 3rd frame), walking 3 m from a same-outfit guard who is
examining him takes ~0.9 s. Past 0.75 it keeps building after the window closes. A window that closes earlier ends
it: a new examination starts from 0.
- What makes Contracts feel slow is mostly that recognition only builds **inside an examination**. That needs 47
  close, in view, behaving oddly or loitering (the TurnAround / Examine timers: 6-10 s), and a good disguise.
- So a disguised 47 who keeps walking normally past a guard is mostly not examined at all.

## 4. Other reactions (V, sent as hints; the scripts react)

- **TooClose:** "very close" > 0.8 (near band, in front)
- **Protective:** the angle factor > 0.4 with no stronger rule
- **Angry:** the top rule > 0.8
- **TurnAround:** > 0.5 (47 behind, close, moving or running)
- **ActingStrange:** > 0.3 (sneaking / aiming / carrying a body / tension inputs)

Reactions to an obviously illegal act (gun out, a body seen) come through the normal vision / alarm messages, not
through this evaluator.

## 5. Port plan for C47 (the owner wants Contracts' model)

C47's pieces:
- `plugins/c47menu/src/suspicion.rs`: the meter
- `detection.rs` + `tools/detection_tuning.py`: engine numbers. Stock C47: a guard spots 47 in one frame when he
  enters the 140 deg cone, or within 200 cm whatever way the guard faces; there's no meter.

Contracts' rule fits the meter as one accumulator per guard:
1. **Who:** only guards whose outfit group matches 47's current disguise. That's Contracts' "dress quality > 0.9"
   for that NPC.
   - Others either don't recognise him at all (Contracts gives them dress quality < 0.9), or react only to illegal
     acts.
   - C47 already knows the suit: Guard.sdl `IsTarget` compares suits. Use the group names the rating / notoriety code
     already reads.
2. **When:** only during an examination, opened when the guard sees 47 in his cone within R (600 cm), and 47 runs, or
   stays within ~2 m for a few seconds, or acts strange (crouch-walk, weapon out, dragging).
   - The window lasts 2.1 s (x the difficulty factor).
   - At 0.75 the meter is committed and keeps building without a window.
3. **How fast:** per second, not per frame (Contracts' per-evaluation rule is frame-rate dependent; ours mustn't be):
   - `rate = 0.06 x 10 x (R / d) x (1 + 3 x run)` per second; the 0.06 x 10 assumes ~10 evaluations a second
   - run = 47's running ramped in at 0.3/s and out at 0.3/s
   - Start with a tuning factor of 0.5 (Contracts "feels slower" partly because of the examination gate) and let the
     owner set it in `[Detection]`.
4. **Reset:** the meter returns to 0 at each new examination, and drains (C47's meter already drains) when no
   examination is running. At 1.0 the guard has recognised 47: today's `IsTarget` path (attack / alarm).
5. **H2 vs BM switches** (one ini key, `[Detection] DisguiseModel = contracts | h2 | bm`):
   - h2 = no examination gate, factor 2-3
   - bm = no proximity recognition at all, only illegal acts
6. **Test:** a headless test that puts 47 in a guard's suit next to that guard and checks the meter fills in the
   expected time at 1 / 3 / 6 m, walking vs running, plus that an other-outfit guard never fills it.

H2 numbers: not compared. Hitman 2 has none of these names: no `UpdateHMDressParameters` / `Hint_Recognized` /
`GetHitmanFuzzyState` in hitman2.exe or its memory dump. Its version lives elsewhere and wasn't cheap to find this
session.

## 6. In game (G, 2026-12-04, C02-1, fresh copy J:\GameDev\HC-test2)

**Why Contracts stopped starting (found, fixed):**
- Contracts' WinMain (0x402200) creates the mutex **"Hitboy"** and quits (exit code 0, in 1 s) if it already exists.
- **C47's hitman.exe uses the same name.** So Contracts never starts while any C47 game runs: another session's test,
  or the owner's. That was the "exits at once" after my crash, not the crash itself.
- `hc_repl.start` now renames the string at 0x758928 to "HCtest" in the still-suspended test process only (bytes
  checked first). No file changes. `HC_GAME` / `HC_DESK` pick the copy and the desktop.

**Live awareness structs** (actor+0x687), 8 nearest NPCs, 47 in his own suit at the start:
- **R = 450 cm for all of them:** the level's scripts set it, so the 600 is only the ctor default
- **dress quality 0.00** for all: 47 isn't disguised, so the recognition gate (> 0.9) is shut
- trespass 1.0 for 6 of the 8
- recognition progress 0, examination never started
- flags 0xf1 / 0x07 (the ctor defaults: every hint enabled)

**Experiment 1:** I set one guard's dress quality to 1.0, as if 47 wore that guard's outfit, and put 47 2 m in front of
him (view angle 0-11 deg).
- The value went straight back to 0.00. **The NPC's script rewrites it with UpdateHMDressParameters on every update**,
  from 47's actual outfit, so the outfit check is in the scripts, as read in the code.
- With it rewritten to 1.0 every 3 ms: the guard had trespass 1.0 (47 in a restricted area) and **shot 47 within ~13 s
  of game time** (screenshot `disg2_03.png`: blood, the death menu). No recognition progress before that: a
  trespassing 47 is handled by the trespass / alarm path, not by recognition.

**Experiment 2:** a guard with trespass 0, dress forced to 1.0, 47 2 m in front.
- The guard stood ~13 s while the level's start was still paused (game time 0), then walked his patrol away from 47
  (47 behind him, 170+ deg).
- No examination opened, progress stayed 0 (`disg3_*.png`). That's consistent with the rule: standing still in a good
  disguise doesn't trigger an examination.
- **A real walk-past test still needs input** (47 walking / running in a real disguise): the DirectInput hook below.

**Not done: the DirectInput hook.** Contracts reads the keyboard with DirectInput8 (import 0x70d00c) and
GetAsyncKeyState (0x70d33c).
- Plan: inside the hidden-desktop test game only, hook IDirectInputDevice8::GetDeviceState (vtable slot 9) on the
  keyboard device the exe creates. Fill the 256-byte state from a buffer the driver writes, and patch the
  GetAsyncKeyState import slot the same way.
- **Note:** a non-exclusive background DirectInput keyboard reads the physical keyboard whatever desktop it's on.
  While the test game runs, the owner's own key presses may reach it. That's harmless to the owner, but tests can be
  disturbed. The hook fixes that too, because it replaces the device state.
- **Rule for the hook (coordinator, 2026-12-04):** it must REPLACE the device data with scripted input only and never
  pass the real keyboard / mouse through. GetDeviceState / GetDeviceData and GetAsyncKeyState return only the
  driver's buffer, so the owner's keys can't reach the test game. Nothing is ever sent to the real desktop.

## 7. In game with scripted input (G, 2026-12-04 second window, C01-2, J:\GameDev\HC-test2)

**Driver:** `tools/re/hcinput.py`.
- Every device read in the test process is a stub that returns only scripted data:
  - DirectInput keyboard GetDeviceData 0x41241a, mouse GetDeviceState 0x412849, joystick update 0x412c80 -> `ret`
  - GetAsyncKeyState, GetKeyboardState, GetCursorPos / SetCursorPos / ClipCursor
- Nothing reaches or leaves the real desktop.
- `HC.enable_devices()` sets the keyboard / mouse objects' "active" byte (+0x10; the hidden window never gets the
  foreground). `HC.wait_start()`: the level starts by itself ~110 s after launch.
- Bindings (action records, vtable 0x70e464; key code = DIK - 1):
  - MoveUp / Down / Left / Right = W S A D, Run = Left Shift, RunToggle = Caps, Sneak = Space, Crouch = Left Ctrl
  - DoAction = E (performs the highlighted action-menu entry), LeanOutLeft / Right = Z / C (I), Reload = R
  - codes >= 0x80 = mouse buttons / wheel (I)
- 47 walks (59 cm a second at the start, then normally) and runs (+0x47c bit 0x02 while Shift + a direction is held:
  **the "running" fuzzy input is confirmed**).

**Why recognition never ran at first:** every NPC's evaluator was in **mode 1** (struct +0x72, actor+0x6f9; the ctor
default).
- In mode 1, 0x51c930 takes the branch that only sends TooClose / Protective / Angry (lines 278-355). The examination
  and recognition code runs **only in mode 0**; mode 2 = off.
- The guard's "last TurnAround" timer showed those hints firing, but recognition progress stayed 0 with dress quality
  held at 1.0.
- The scripts switch the mode (I: `SetStateEvalIntProperty`). That's where "is 47 disguised as one of us" decides who
  can see through him at all.

**With mode 0, dress 1.0 and trespass 0** held for every NPC (emulating "47 wears their outfit, in an allowed area";
the scripts rewrite these every update, so a 3 ms thread rewrote them):

| 47 placed | game time | progress samples (every 0.25 s) | Recognized (progress over 1, back to 0) |
|---|---|---|---|
| 1 m in front (the guard then walked off, 1.1 -> 3.8 m) | 8.5-10.2 s | 0.60, 0.95, then 0.24, 0.41, 0.61, 0.72, 0.88, then 0.11 ... | 2 in 1.7 s |
| (same, after the window) | 11.2-14 s | stays 0.484 | none: the examination window ended at 11.13 s and progress < 0.75 stops |
| 3 m, 9 deg in front | 19.4-20.9 s | 0.77, then 0.24, 0.92, 0.21, 0.82, 0.37, 0.54 | 3 in 1.2 s; it stops at 0.539 when the window (to 21.98) ends |
| 5 m | 30.2-30.7 s | 0.50, 0.97, then 0 | 1 |
| running, after the windows | - | no change | none: no new examination opened |

**What the run confirms (G):**
- Recognition fills only inside an examination window. The windows seen were ~2.8 s long (window end minus first
  rise), so with R = 450 cm, `(1250 / R) x k` gives **k ~= 1**.
- It resets to 0 at each Recognized, and stalls (no decay) below 0.75 once the window closes.
- The per-evaluation increment matches `R x 0.0001 x (R / d)` (0.045 x 450 / d: 0.054 at 3.76 m, 0.066 at 3.05 m).
- The number of evaluations a second varied **8-40** (the hidden-desktop frame rate; the evaluator isn't dt-scaled).
  So in Contracts, recognition speed depends on the frame rate. Our port must use the per-second form (section 5).
- Running only matters if an examination is open. None opened during the run phases: 47 ran away and the guard was
  facing away, so the ×(1 + 3 x run) factor wasn't exercised in game (V only).

Screenshots (local, git-ignored): `dz1_100.png`, `dz1_300.png` (47 next to the guard outside), `c012_f.png` (scripted
walk), `in_*.png`.
Not done: a real disguise. Taking the body's clothes needs the action menu's other entry, and E always ran "Drag"; the
entry selection key isn't found yet. So dress / trespass / mode were emulated, as described.

**Real disguise (third round, G):** 47 took a dead guard's uniform in C01-2 (type-4 entry, via hero_call;
`cl3_sheet.png`). Right after the swap:
- all 85 NPCs still had dress quality 0 and trespass 1
- 24 were in mode 0, 61 in mode 1

The walk-past test with this real outfit isn't done: the first teleport put 47 out of the level. To finish it: walk
(not teleport) to a same-uniform guard in mode 0, then sample dress / mode / progress / window at 1-3-5 m, standing
vs Shift-running.

## 8. Real outfit, real walk-past (G, 2026-12-04 night, C01-2, HC-test2, scripted input only)

**Set-up:**
- 47 took the uniform of the masked guard `Guard_G_HM_Mask_05`, using the game's own "Change clothes" entry inside his
  update (`dz5_guard_suit.png`: jester mask, black uniform). The level kills that guard early on.
- The test guard is the one mode-0 NPC in the same uniform: `Guard_G_HM_Mask_01`, first floor, at about
  (4626, 500, 2325).
- Every other NPC was frozen so nobody else could react. The test guard was unfrozen only during a pass.
- 47 was placed on the guard's floor; the only teleport was to the pass's start spot, inside a walkable area mapped by
  probing.
- 47 then walked (W) or ran (Shift+W) past with scripted DirectInput: a straight line along +z, at a lateral offset
  from the guard.
- Sampled every ~30 ms: game time, frame counter (sysif+0x34), distance, 47's run input (hero+0x149b), and the guard's
  struct (actor+0x687): progress +0x1e, window end +0x12, R +0x66, dress +0x36.
- Each recognition turned the guard hostile, and he shot 47 the next time he was unfrozen (two deaths, `dz5_state.png`,
  `dz7_after1.png`). So each clean pass ran in a fresh game.

**What the guard's script does when he sees 47 in his own uniform (G):**
- R 450 -> **250 cm**, dress quality 0 -> **1.0**, trespass 1 -> **0**. These are the defaults every NPC had before.
- They change the moment he has line of sight: at 3.4-3.9 m in the passes. In the approach run, they changed only when
  he had walked up to 47 behind a wall (60 cm).
- The examination window opens at **2.6-2.8 m** and lasts **5.0 s** = 1250 / R x k, so **k = 1.0** (confirmed).

**Results (170 frames a second on the hidden desktop):**

| pass | where | window opens at | progress starts | Recognized | time from window open | evaluations | mean step: measured vs formula |
|---|---|---|---|---|---|---|---|
| walk past, 2.5 m | fresh game | 2.58 m | +0.48 s, at 2.23 m | at 2.07 m | **3.53 s** | 33 | 0.0298 vs 0.0299 |
| run past, 2.5 m (run input 0.1 -> 0.6) | fresh game | 2.77 m | at once | at 2.34 m | **1.68 s** | 18 | 0.0541 vs 0.0546 |
| walk past, 1 m | fresh game | 2.79 m | +0.38 s, at 2.25 m | at 1.04 m | **2.26 s** | 20 | 0.0486 vs 0.0490 |
| walk straight at him (blocked at 2.5 m; he walked up) | first game | 0.6 m | at once | at 0.6 m | 0.70 s | 8 | ~0.11 vs 0.104 |
| run straight at him from 2.6 m (run input only 0.09) | same game | 0.6 m | at once | at 0.6-0.9 m | 0.73 s | 8 | 0.10-0.15 vs 0.104 x (1+3 run) |

The formula column is `R x 0.0001 x (R / d) x (1 + 3 x run)`, with R = 250 and each step's own d and run.

**What this confirms (G):**
1. **The per-evaluation formula is exact,** including the running factor. Its run input ramps 0.3/s: 0 -> 1.0 in
   3.4 s of running, measured.
2. **One evaluation every 16 frames.** 33 steps in 3.06 s at 170 fps gives 10.8/s (170 / 16 = 10.6), and every rise
   lands 15-16 frames apart. So Contracts' recognition speed scales with the frame rate (the earlier 8-40/s came from
   other frame rates). Our port must be per second.
3. **When walking, progress starts 0.4-0.5 s after the window opens; when running, at once.** That's the attention
   input (> 0.4, or > 0.2 while running), section 3.
4. **Running past is about 2x faster at 2.5 m** (1.7 vs 3.5 s), even with the run input only at 0.1-0.6. At full run
   (after 3.3 s of running) it would be 4x.
5. **Recognized = hostile.** The guard then attacks 47 (he shot 47 in two games), the scripts' reaction to the
   Recognized hint.
6. **A wall stops it.** Behind a wall the guard didn't set dress / R until he had walked up to 47.

**Seconds to recognition for C47 (Contracts at 10.6 evaluations a second, R = 250 cm, walking; running divides by up
to 4):**
- per second: `0.66 / d_m x (1 + 3 x run)`
- 1 m 1.5 s, 1.5 m 2.3 s, 2 m 3.0 s, 2.5 m 3.8 s
- plus the 0.4-0.5 s attention delay when walking
- At 2.6 m and beyond, no examination opens (window rule), so walking past at 3+ m is safe. That matches the
  "proximity, but slower than H2" the owner liked.

**What C47 needs to port this (for the detection lane):**
1. **Per-guard outfit match -> R = 2.5 m, dress good.** Only guards whose outfit matches 47's can recognise him
   (Contracts: the guard's script sets dress 1.0 on sight). Every other NPC: no recognition, only illegal-act
   reactions. C47 already compares suits in Guard.sdl `IsTarget`.
2. **Examination gate:**
   - opens when the guard sees 47 (line of sight) within ~2.7 m, i.e. about R + 0.2 m
   - lasts 5 s (1250 / R)
   - the meter fills only while it's open, or once the meter is past 0.75
   - with no line of sight there's no examination
3. **Rate per second (not per frame):** `0.66 / d_m x (1 + 3 x run)`, with run ramping 0.3/s in and out. Then start
   filling 0.45 s after the window opens when walking, at once when running.
4. **At 1.0:** today's hostile path (attack / alarm). Reset to 0 at each new examination.
5. **Test** (headless, like `test_saves_*`): 47 in a guard's suit walking past that guard at 1 / 2 m, expecting
   recognition in about 2.3 / 3.5 s (+-20%); at 3 m, never; running at 2 m, about 2x faster; and a guard in another
   outfit never fills.

**Not covered:** other levels' R / dress values (only C01-2's masked guard measured), Blood Money-style meters (none
in Contracts), and the difficulty factor k at other difficulties (k = 1 here).

Scripts (scratchpad, not committed): `dz_trial.py` (set-up), `dz_pass.py` (one pass), `dz_one.sh` (fresh game + one
pass). Screenshots (local): `dz5_*`, `dz6_*`, `dz7_*`, `dz8_*`.

## 9. Playtest 031: why C47's meter filled but never blew cover, and the C47 / Contracts comparison (2026-12-16)

**Contracts (from sections 3 and 8; no new Contracts run in this pass, see below):** only a guard in 47's own outfit
examines him (window opens at 2.6-2.8 m, lasts 5 s); at Recognized the guard turns hostile and shoots.

| distance | walk / run | seconds from window open to recognised | source |
|---|---|---|---|
| 1 m | walk | 2.26 | section 8 (fresh game) |
| 2.5 m | walk | 3.53 | section 8 |
| 2.5 m | run | 1.68 | section 8 |
| 3 m and further | walk | never (no window) | rule, section 3 |
| 2 m and 5 m, run past at 2 m | - | not filmed | see "not done" |

**C47 before the fix:** the c47menu meter (suspicion.rs, `peer()` matches the outfit correctly) filled in 1.4-1.9 s, then
let the sight of 47 through to the stock script. A same-outfit guard's stock script (AllLevels/Std/Guard.sdl
`ValidateAttackForGuard`) only attacks an armed 47 or a body, so nothing happened: a full meter, no hostile guard. (The
Contracts engine does this itself with the Recognized hint; Hitman 1's scripts have no such hook.)

**Fix:** when a disguise-reason meter is full, suspicion.rs `recog()` sets scene int `RR_Recognized` = 1 as that guard's
record goes through; `tools/rr_recognize.py` (feature `recognise_disguise`, default yes) patches `ValidateAttackForGuard`
to read it, clear it and return 47 as the target; the guard attacks ("RRRECOG attack" in the log). A flag nobody takes
within 2 s is cleared.

**C47 now (test_suspicion_disguise, C1_4, standing in front of RedDragonMember_sf_vip_Corr01Elevator, seconds from his
first sight to the guard attacking):** 1 m 1.4 s, 1.5 m 1.9 s, 2 m about 2.4-3.5 s (his idle turning breaks his
sight), 3 m never, another outfit never. GIFs (git-ignored, tools/test-results/gifs): `disguise_c47_s1.gif` (1 m),
`disguise_c47_s2.gif` (2 m), made with `tools/capture_disguise_gifs.py`.

**Not done:** Contracts GIFs (the section 8 driver scripts were scratch files and are gone; rebuilding the scripted
teleport / freeze / uniform swap for HC-test2 was not attempted) and C47 walk-past / 3 m / 5 m GIFs (the VIP corridor
has no floor more than about 3 m from this guard, and the 3 m spot is at the map edge).
