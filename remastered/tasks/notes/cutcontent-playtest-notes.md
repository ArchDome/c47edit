# Cut content + training tips - playtest notes

These are the cut content (branch `re-cutcontent`) and training tips restores: what to look for in a playtest.
- Feature names are the switches in `mod/features.ini`. "On" / "off" is the default state there.
- A2's first headless run (tip 7bd6e30) failed some of these. They were fixed, and on 2026-12-03 every one passed its
  in-game re-run (tools/tests), so they are **on** again. What the re-run changed is noted under each.
- Background: tasks/notes/re-cutcontent.md (plans, first-run diagnosis, re-run order), training-tips.md (tip texts).

## Back on after the 2026-12-03 re-run

**The main risk for all the Guard-derived ones (Tzun, Ivan, the C1_4 guards, the C4_1 soldiers): Guard.sdl failing to
compile at load.** On 2026-12-03 `compile_check.py all` was clean with all of them (and hitman_oneliners) on.
- A failed script means no AI, and no error on screen: the guard just stands there.
- Check first: `tools/re/compile_check.py <level> --errors`.
- If a level's guards are frozen, write it down: level and guard.

### poison_cut_voice (C1_4)
- **What:** the poisoned-soup cut sequence gets its two cut voice lines. Lee Hong admires the soup (~2.5 s). Then Tzun
  insists on tasting it first, chokes and tells his master to run (~11.5 s).
- **Trigger:**
  1. Put the poison in the soup (the herb shop poison, then the kitchen).
  2. Take the soup bowl in a waiter's outfit (yellow or green) to the dinner table.
  3. Tzun must be seated.
- **Listen for:** both lines over the cut sequence, in order, with subtitles. Tzun's line should not run long after the
  cut sequence ends (at most ~4 s). Then the usual: Lee Hong runs to his HQ, the alarm goes off, 47 has the gun.
- **Known risks:**
  - The cut sequence is 27.1 s (measured). Tzun's script is frozen while he acts in it, so a relaxed guard speaks
    the two lines for him (non-positional voice). Needs guard_small_talk. If no guard is idle or patrolling at that
    moment the lines come late or not at all: note it.
  - Note it if Tzun's line is cut off, overlaps Lee Hong's, or runs past the end.
- **Test:** `test_poison_cut.py`.

### waiter_chat (C1_4)
- **What:** the two restaurant waiters gossip about the American in the basement. 5 lines, once.
- **Trigger:** stand within ~10 m of the two waiters when they are close together (4 m). This only happens before 47
  knows about the CIA agent, so early in the mission.
- **Listen for:** 5 alternating lines with subtitles, each by the right waiter. The game must not throw an "Unable to
  locate actor B" error (fixed: B lines now set dialog actor B).
- **Risk:** the waiters rarely stand together, so it may never come up in a normal run. Note how long you waited.
- **Test:** `test_waiter_chat.py`.

### ivan_lines + ivan_body_reaction (C2_1)
- **What:** Ivan's cut lines:
  - he calls out when nobody is at the deal spot;
  - he asks for the money and waits 30 s for the case;
  - he reacts to a dead body;
  - he laughs as he leaves with the case.
  Plus the fixed typo: if he sees a dead Dutch gang member at the deal, he calls the deal off and drives away.
- **Trigger:** let Ivan arrive at the deal.
  - Be away from the deal spot: "nobody here".
  - Meet him without the case: wait 30 s.
  - Kill a gang member in his view: the reaction. Without the tracker, the mission fails here. That is intended.
- **Listen for:** each line once, with subtitles. Ivan has to drive off at the end.
- **Risk:** in the first run Ivan's car never started (he is Guard-derived, see above). If he never shows up, the
  level is broken: turn both off.
- **Test:** `test_ivan.py`.

### intro_lines (C1_1, C4_1)
- **What:** 47's voice-over as the mission starts: arriving in Hong Kong, and in Colombia. C2_1 and C3_1 already have
  one.
- **Trigger:** start C1_1 or C4_1. The line comes about 2 s in, once per level load (the engine logs `OneLiner:`).
- **Listen for:** the line and its subtitle, not cut by the fade-in or by another line.
- **Risk:** C1_1's host is a pedestrian. If the pedestrians spawn late, the line is late or missing.
- **Test:** `test_intro_lines.py`.

### training_tips (C0_1)
- **What:** control tips in the training mission. They come after the trainer's lines for a room, or when 47 picks
  up an item. Texts: training-tips.md.
- **Trigger:** play C0_1 from the start: the cell, the shower room, the corridor, the obstacle course, the courses,
  the knife or wire pick-up.
- **Look for:**
  - The tip comes up in the **HUD info box** (it is now shown by a training dummy with `DisplayInfo`). It no longer
    uses the trainer's subtitle line, which stayed empty.
  - Each tip shows once per profile. Delete c47menu.ini `[TrainingTips]` to see them again.
  - The pad wording appears if the controller was used last.
- **Risks:**
  - The info box's display time is the engine's, so long tips may be cut off: note which ones.
  - The dummies may not run their script while 47 is far away. In that case no tips appear at all.
- **Test:** `test_training_tips.py`.

### guard_chat (C4_1, needs guard_small_talk)
- **What:** two relaxed soldiers standing close together trade one of four short exchanges. Each plays once, with 60-120 s between them.
- **Trigger:** walk within 15 m of two idle soldiers who are standing within 5 m of each other.
- **Listen for:** a line and its reply, in Spanish-accented English, with subtitles.
- **Risk:** the first exchange can start as 47 arrives. Fixed 2026-12-03: two soldiers could start the same exchange in
  one frame (both said line 1); now only the soldier who looked for a partner starts it.
- **Test:** `test_guard_chat.py`.

### hitman_oneliners (all levels)
- **What:** 47's cut combat one-liners: 25 % on attack, 50 % after a hit, 40-80 s apart.
- **State:** on again (2026-12-03): every level compiles with it, and its test passes (one batch run missed the
  quip, which depends on the fight's timing; it passed alone).
- **Test:** `test_hitman_oneliners.py`.

## On (passed the first run)

| Feature | Level, where | Listen / look for | Risk |
|---|---|---|---|
| `dialog_variants` | C3_1: the dentist's sauna chat. C5_2: the Professor walking up to 47 in the final battle | A different take on replays: 3 sauna chats, 4 Professor lines | Only shows across replays |
| `clone_orders` | C5_2: the first four clones let out of the scan room | The Professor's order and the clone's reply | Adds ~5-11 s before each of those clones moves: does that feel slow? |
| `small_lines` | C1_4: 47's soup quip after the put-poison cut sequence, and Lee Hong's kitchen threat 20 s into dinner (47 within 20 m). C3_1: Wulff's door guard "And stay out!". C5_1: the CIA agent after his antidote | The line at the moment it is written for, not over other speech | Lee Hong's line can clash with Tzun's warnings |
| `guard_curses` | C4_1-C4_3, soldiers opening fire | A Spanish curse now and then, in place of the stock bark | Too frequent? (35 %, every 8-16 s) |
| `dog_lines` | C2_1 / C2_2, a dog going for 47 | 47 talks to the dog (50 %, every 20-40 s) | |
| `leehong_voice` | C1_4: Lee Hong fighting 47; his escape shout after Tzun is poisoned | The owner's Contracts lines, at the game's volume | The volume match |
| `death_jingle` | Any level: 47 dies | Sounds/DeathJingle.wav once. It stops on load or when the mission is left | It must not play for the mod's own restart |
| `attract_demos` | Main menu, idle | Our recordings (none yet = stock) | |

## Off by default

### fight_music (headless test passes, 2026-12-03; off until heard)
- **What:** the unused track Music/Romania/Mellow Fighting.sgt, pre-rendered as music-preview/Romania/Mellow Fighting.wav.
  It loops while 47's health is low.
- Design: tasks/notes/fight-music.md.
- **Try it:**
  1. Set `fight_music = yes`.
  2. Rebuild (build_mod finds music-preview/ in the main checkout from a worktree too).
  3. Get 47 below 35 % health.
- **Listen for:**
  - the music starts, and stops ~4 s after he heals or a save loads;
  - the death jingle takes over on death;
  - no fire-mode clicks while it plays.
- **Risk:** it plays over the level's own music, with no ducking.
