# Suspicion port plan: Blood Money model -> C47 (research only, 2026-12-05)

Owner's direction: **Blood Money for everything except proximity disguise detection, which follows Contracts**
(re-contracts-disguise.md section 8). Sources:
- the BM model: re-bloodmoney-ai.md, items numbered as in its 12.9;
- the C47 side: plugins/c47menu (suspicion.rs, detection.rs, meter.rs, alert.rs, noise.rs, sedative.rs, patrol.rs,
  notoriety.rs, coin.rs) and build_mod's rr_trespass / rr_door_*.

Sizes: S = under a day, M = 1-3 days, L = more, all for one lane with the headless tests.

## Where C47 stands today (one paragraph)
suspicion.rs holds each watcher's ObjectVisible event for 47 until that watcher's meter s (0..1) is full, then lets
the stock reaction run. The rise per second is:

  base 0.5 × distance (1 within 5 m, 0 at 30 m) × view cone (30° / 60° edge) × stance (crouch 0.5, sneak 0.7)
  × action (drag 3, armed 2.5, run 1.5, still 0.6) × zone (public 0, trespass 1, hostile 2) × disguise (0.25, peers 1)
  × difficulty × alert level × notoriety

Other pieces:
- **Decay:** 0.15/s after 1.5 s without a rise.
- **meter.rs:** draws a top-of-screen half disc whose needle points at the top watcher. This is the "patrol arrow"
  the owner wants removed.
- **alert.rs:** a level-wide alert 0/1/2 driven by script counters (bodies, alarms) and heard shots.
- **noise.rs:** hearing limits per sound type in HitmanDlc (0xfdfd93f), stance-dependent footsteps, and suspicion
  from heard sounds.
- **rr_trespass:** C1_4 only; WoA-style warn and escort.
- **sedative.rs:** the victim dies the engine's way (C47 has no sleeper state).

## Mapping (BM 12.9 item -> C47)

| # | BM model | C47 today | change | size |
|---|---|---|---|---|
| 1 | One behaviour word for 47 per frame, copied into every sight event (8.3) | suspicion.rs works it out per watcher inside `rate()`: armed from the record (+9), dragging (+7), running from speed, sneak bit hero+0x3034, zone from scene ints | Move it into one `hm_flags()` computed once per frame (trespass, hostile zone, armed, gun out within range, running, crouch / sneak, dragging, special action). `rate()` and the classifier (2) read only that | S |
| 2 | Reactions by priority from the word (12.5: weapon, trespass, running, carrying, action), each with its own distance gate | Everything is folded into one multiplied rate | Replace the product with a classifier: highest-priority reason wins. **Weapon:** instant within 5 m (Pro 12.5 m), nothing beyond (FIXES 2643: "armed builds slower" = the range gate, not a factor). **Running:** only within RunSuspiciousRange. **Dragging:** instant within sight. **Trespass:** goes to the ladder (4), not the meter | M |
| 3 | Per-NPC alert level 0/30/60/100 (relaxed vs alerted vision); bar = top watcher, 30 floor, green/yellow/red, bottom-left | Per-watcher s 0..1 plus level-wide alert.rs 0/1/2; needle meter at the top | Keep s per watcher but show it as BM's **bottom-left bar**: top watcher, colours at 50 / 75. **Remove the needle** (meter.rs: draw a bar; drop the bearing). Optional later: an alerted-vision step (bigger range / cone) for watchers at alert >= 60, via detection.rs's SetVisRange hook | S (bar), M (vision step) |
| 4 | Trespass ladder: notice, walk to 10 m, warnings 1/2/3 (~12 s apart, set by animation + speech), weapon raise ~2.5 s, attack; some zones hostile at once; needs sight | rr_trespass (C1_4 only): warn plus escort out; elsewhere the zone factor just fills the meter | Generalise rr_trespass to every level's NoGo / hostile zones as BM's ladder: 3 warnings about 12 s apart (time them in script; C47 has no gesture-length coupling), then hostile. Hostile zones: straight to attack. The meter shows the ladder (1/3, 2/3, full) instead of a fill rate | M-L (script work in build_mod, per-level zone data) |
| 5 | Hearing by type and difficulty: loud shot 20-30 m, silenced ~7 m, low-velocity none, footsteps 2-4 m × floor, crouch silent; the hearer turns first and walks over only for loud events | noise.rs: per-type limits (footstep / door 10 m, impact 15 m, strangle / silent 7 m, shots unlimited within Sound.dll's 100 m), footsteps by stance, suspicion from sounds | Set the numbers to BM's: shot 20 / 25 / 30 m by difficulty (today unlimited), footsteps 2 / 3 / 3.5 / 4 m walk with run ×1.5 and crouch 0, silent shot 7 m. No floor-noise factor (C47 has no surface noise level; skip). "Turn only" for quiet sounds is Guard.sdl's job (Msg_Sound reaction by type) | S (numbers), M (script turn-vs-walk) |
| 6 | Bodies: visible when killed (not poison-style), counted once when found, unregistered when hidden; the finder goes suspicious and searches locally; 47 seen at a body or the act = hostile plus a level alert | Stock Guard.sdl finds bodies; alert.rs raises the level from RR_StBodies; patrol.rs flags missed patrols | Mostly there. Add: (a) "47 seen within N m of a body" as a behaviour-word bit (1), giving instant hostility; (b) a local search (finder stays alert about 30 s around the body) instead of the stock reaction, if the stock one is too harsh. Check first what C47's stock finder does (one headless run) | S-M |
| 7 | Sedation = a "down" body; the syringe victim **never wakes on a timer: he gets up only when a colleague who found him stands at his side ~5-20 s** (12.10); left alone he stays down | sedative.rs: the victim dies (Die_Poison); patrol.rs counts him as dead | **sedative.rs: no wake timer** (BM has none). Today's behaviour (out for good) already matches BM for a victim nobody finds. The BM extra is "a guard who finds him revives him": only with a living sleeper state C47 lacks (re-nonlethal.md); until then a found sedated guard counts as a found body. Later lane | 0 (keep) / L (revive) |
| 8 | Speech gating: per-NPC and global cooldown per voice event (BM 0x63b270: most lines 3 s self / 1 s global) | Stock C47 speech, no global gate known | Only if playtests show reaction-line spam: a global 1 s / self 3 s gate on the script's speech call | S |
| 9 | Disguise: **Contracts**, not BM | `fg` = 0.25 for any disguise, 1.0 for peers in the same suit, inside the product | Replace `fg` with Contracts' model (re-contracts-disguise.md 8): only guards in **47's outfit** examine him; window opens within about 2.7 m with sight and lasts 5 s; rate per second `0.66 / d_m × (1 + 3 × run)`, run ramping 0.3/s; start 0.45 s after opening when walking, at once when running; at 1.0 = recognised = hostile. Other NPCs: no disguise rise, only (2)'s illegal-act reactions | M |
| 10 | Blood decals (re-bloodmoney-blood.md): wall + floor per hit, ring of 32, AI-visible | Bullet holes and blood pools only (HitmanDlc 0x0fdd76d0 / 0x0fdfdb20) | Separate lane (render / decal); "AI sees blood" is a later item-6 extension | M |

## Suggested order for the suspicion lane
1. **Bar instead of needle** (3): visible, small, owner-requested; meter.rs only.
2. **Behaviour word + classifier with range gates** (1 + 2): fixes "weapon builds slower" (FIXES 2643) the BM way.
   Tests: pistol out at 4 m = instant, at 6 m = nothing (Normal).
3. **Contracts disguise** (9): replaces `fg`. Tests as in re-contracts-disguise.md 8.5: about 2.3 s / 3.5 s at
   1 / 2 m, never at 3 m, other outfits never.
   **Done 2026-12-15** (test_suspicion_disguise: 1.90 s at 1 m, 2.70 s at 1.5 m from his first sight; 3 m and
   another outfit never). Notes: an NPC's outfit is its name cut at `#` / `_` (suspicion.rs peer()); the examination
   holds the record during its 0.45 s first look (released, the engine doesn't send it again); no extra 60-degree
   cone (the engine's sight is enough); at 2 m C1_4's guard turns away too often for the 5 s window, so the test
   times 1.5 m instead. Ini: ExamCm, ExamMs, ExamRate, ExamDelayMs, RunRamp.
4. **Hearing numbers** (5): ini defaults in noise.rs and detection.rs; tests: silenced at 5 m heard, 10 m not; loud
   at 20 m heard (Normal 25).
   **Done 2026-12-15:** noise.rs footsteps per difficulty (walk 2 / 3 / 4 m, run x1.5, crouch 0), 47's loud shots
   20 / 25 / 30 m ([Noise] Shot; NPC shots stock); build_mod ships them. test_noise_stance has the new rule cases
   (PASS). detection_tuning.py's Noise rows still list the old single numbers (one number = every difficulty).
5. **Trespass ladder everywhere** (4): biggest script job; reuse rr_trespass; per-level zone list.
6. **Body extras** (6), then **speech gate** (8) if needed; **sedation wake** (7) and **blood** (10) are separate lanes.
   **6a done 2026-12-15:** 47 seen within [Detection] BodyCm (300) of a body (dead or asleep, +0x76e) = spotted at
   once, reason body (suspicion.rs near_body, scanned every 0.1 s). test_suspicion_gates `body` (PASS). Not done: 6b
   local search (check C47's stock finder first). Caveat: a body hidden in a closet still counts if 47 stands by it.

## Open (not needed to start)
- ~~Which path BM's syringe takes for the wake duration~~ read live (re-bloodmoney-ai.md 12.10): no timer.
- BM's alert steps 60 -> 70 -> 80 -> 100 during warnings (not located). C47 can use its own ladder steps.
- BM above Rookie: only the difficulty tables were read, not live behaviour.
