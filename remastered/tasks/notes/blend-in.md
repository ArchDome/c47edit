# Blend in on the suspicion stages: a design NOTE only (a2-stage-hooks, 2026-12-27)

No code. This is for the coordinator to put to the owner. It redesigns blend in (job 90, branch a2-blend-in 8bc42edc:
bl_pure.rs and tasks/notes/a2-blend-in/PLAN.md) on the stages of the locked memo (C:/GameDev/C47-comms/SUSPICION.md)
and A3's stages part (stages.rs, stg_pure.rs, branch a3/sus-stages 99ab536c).
Facts are marked "code:" (read in this worktree or on 8bc42edc). Proposals are marked "proposal:". Nothing was run.

## THE OWNER'S ANSWER (2026-12-27 afternoon): this part wins over everything below
His words: "if you hold the action button down - e key - then you can drain the instinct meter to blend in like absolution. This doesnt slow your game down."
1. **Key = the action key, held** (DoAction from Hitman.cfg, E by default; the pad's A held). No RRBlendIn action, no new key row.
2. **No slow motion.** Blending never touches the time scale; 47 walks on at normal speed, camera and hands free. It never starts Instinct's slow motion, and does not run while slow motion does.
3. **Hold E already opens the action menu** (ctx_hold.rs, 200 ms, only with something under the crosshair). One rule: while a guard is noticing 47 for his DISGUISE and Instinct is left (bl_pure can() = None), the hold blends and no menu opens. In every other case the hold is the menu, exactly as now. A tap is always the plain action. Decided at the 200 ms mark; an open menu stays the menu until E is released; a hold that opened nothing starts blending the moment a guard notices. The right mouse button's menu is unchanged. When blending ends with E still down (bar empty, nobody notices any more) no menu pops up and the release does nothing.
4. **The bar drains only while it really works**: E held + a guard noticing for the disguise. Holding E near nobody costs nothing.
5. **Length of a full bar spent on blending** (its own column in instinct_pure TABLE, not the slow-motion seconds): Mom 120 s, Easy 20 s, Normal 10 s, Professional 6 s (does not refill). Up to 1.5x faster with the nearest noticing guard at 2 m, 1x from 8 m. (Before: 1.5 to 3 s on Normal, too short to walk past anybody.) First guesses, ini values.
6. **No "half effect for colleagues"**: a colleague in the same outfit is the main case of the disguise reason, so halving it would halve nearly everything. Fall 0.08 a second for all.
7. Not in his own suit, not with a gun out, not while trespassing, not running, not from stage 3 on. SUSPICION.md is unchanged; blending only lowers the one bar in stages 1 and 2.
8. The look (head turned away, chin down) and "BLENDING IN" under the bar as below. Hint "Hold E to blend in" (the real key's name / the pad's button) under the bar when it could work, only until the player has done it once. The whistle stays out: the owner has not decided.

## In one paragraph
Blend in works only on stages 1 (Notices) and 2 (Wonders), and only for the disguise reason (memo kind A, "looked at
closely in a disguise"). While 47 holds the key, that guard's one bar stops rising and falls slowly. So he goes back
2 -> 1 -> 0, one stage at a time, and his own body shows each step. It costs Instinct (1 to 2 s of bar a second, more
when he is close). It never touches stage 3 or higher, W's timer, or any other reason. It keeps no number of its own.

## 1. Which stage it can slow or stop
- code: stages 1 and 2 are the bar itself (stg_pure.rs bar_stage: 0.05 = 1 Notices, 0.30 = 2 Wonders; suspicion.rs
  WATCH s). Stages 3, 4 and W are rows in stages.rs; 5 and 6 are the guard script's fight and hunt.
- code: kind A stops at 2 (stg_pure.rs Guard::target: Kind::A => WONDERS; bar_full gives Order::None). The disguise's
  own way past 2 (a colleague in the same outfit: 3 and on) is not built yet (memo section 6 step 3).
- proposal: blend in can STOP stage 1. With his bar under 0.30 it falls to 0: "nothing happened" (memo stage 1, "stop it
  or leave his sight").
- proposal: blend in can SLOW and undo stage 2. The bar does not rise, and falls FALL = 0.08 a second (bl_pure.rs, a
  first guess). From a full 0.99 it takes about 9 s to get back under 0.30 (stage 1), and about 12 s to get to 0.
  Memo stage 2's own way back is "the same; he looks after 47 for a moment, then goes back". Blend in is one more way
  to "stop it", not a new rule.
- proposal: it does nothing once the bar is full. A full bar has already been handed on, and from there the disguise
  reason's own stage path takes over (today: the stock reaction). It does nothing at 3, 4, 5, 6. Each of those has its
  own way back (obey, drop, break his sight), and the challenge says what it is (rule 3). Looking away is not obeying.
- proposal: W. A wary guard starts again at 2 (stg_pure.rs WARY_FLOOR = 0.30, filling 1.5x faster). Blend in may stop
  his rise but never takes him under 0.30, and it does not shorten W (W's clock is stages.rs's). A manhunt's start at 2
  (rule 10) is a floor in the same way.
- proposal: other reasons go on as before. That covers a gun, a body, the zone, the detonator and a seen blow
  (stg_pure.rs R_SEEN_BLOW, this branch). If a guard's bar is rising for a gun, blend in does nothing for him (bl_pure.rs
  step already does this: only `g.disguise` meters fall).

## 2. What it costs
- code (bl_pure.rs drain_rate / drain_pct): Instinct drains 1 s of bar a second with the nearest noticing guard 8 m away
  or further, up to 2 s a second at 2 m or closer.
- code (instinct_pure.rs TABLE): bar sizes are Easy 9 s, Normal 3 s, Professional 3 s (no refill), Mom 120 s. On Normal
  one bar gives 1.5 to 3 s of blending; on Professional that bar does not come back.
- proposal: an empty bar ends it on that frame. The bar then rises again at its normal rate from where it fell to.
  Nothing extra is added as a penalty: there is no second count.
- proposal: it shares the one Instinct bar with slow motion. It does not run while slow motion runs (one user of the
  bar at a time), and Instinct's auto-start (stage 5) is not affected: blend in never acts at 5.
- open (owner): the key. Instinct's key held, or its own action RRBlendIn (native_keys.rs NK_ROWS, as PLAN.md says).

## 3. What the guard shows
- proposal: nothing new. He shows the stage his bar is at, with the stage gestures as they are (suspicion-gestures: 1 =
  head and shoulders turn, 2 = stands still, hand on the chin, a few steps closer). As the bar falls under 0.30 he goes
  from the chin pose back to the head turn. Under 0.05 he goes back to his round. So the player sees the guard settle
  stage by stage, as rule 2 asks, and the bar and icons say the same as his body.
- proposal: 47 shows the look (bl_pure.rs pose: head and neck away from the top guard, chin down, 0.3 s in, 0.4 s out).
  It changes nothing for the guards (code: they see along their own head bone, not 47's).
- proposal: the hint under the bar uses the same words as C5_1's patients, "BLENDING IN" (code: spotting.rs line 324).
  It says what 47 does, not what the guard thinks.
- open (owner): the whistle (bl_pure.rs whistle: pitch and volume follow the top meter, panned towards the guard). It
  says the bar's level, which the bar already shows. Its pan points to a guard the player may not see. meter.rs's
  direction arrows (SUS_ARROWS) already show that, but it is still a cue beyond his body. Rule 2 says "never more", so
  this is for the owner to decide.

## 4. How it stays one count
- proposal: blend in keeps no suspicion number. In sus_seen it changes only the RATE of that guard's one bar (WATCH s)
  for the disguise reason: no rise, and FALL a second instead. That is the same place where the detonator and W change
  the rate today (suspicion.rs sus_seen_in: `st_wary` floor and speed).
- The stage comes from that bar (stg_pure bar_stage / stage_of), so there is nothing else to keep in step.
- It never writes a stages.rs row, never sets `w.full`, and never sends an order.
- Its own state is only the key, the look's easing and the chosen guard (bl_pure.rs Look, blend_target). None of that
  is suspicion.
- code / open: PLAN.md section 2 names detect-clear's clear.rs (not on this branch) as a SECOND rise. It counts a guard
  already told of 47 each frame, outside the bar. Blend in must not be wired onto that count. Either clear.rs moves onto
  the one bar first, or blend in leaves those guards alone. Otherwise there are two counts (memo rule 4).

## 5. Against each rule of SUSPICION.md section 3
1. No jumps: it only lowers, through 2 -> 1 -> 0, by the bar's own steps. It never sets a stage or skips one.
2. Seen before it hurts: the guard's body keeps showing his stage as it falls. Nothing on screen says more than his
   body (the whistle's pan is the open point above).
3. A way back at every stage: it adds a way back at 1 and 2 for kind A. At 3 and 4 the challenge's own way back holds.
4. What he sees counts: it works only in frames where he sees 47 (sus_seen runs per sight sample). Out of his sight the
   normal decay applies as before. No hidden count (section 4).
5. News travels by people: it acts on the guard who notices 47, one by one. It never calms a colleague he has already
   told, and it does not stop a shout or a point.
6. The outfit is asked first: only in a disguise, never in 47's own suit (bl_pure.rs can: OwnSuit). proposal: a colleague
   in the same outfit "looks closer", so for him the fall is half (0.04 a second). Once he challenges (3), blend in no
   longer helps. Owner to confirm.
7. Its own path: its own switch `blend_in` ([Blend] Enabled), its own key action, and one hook point in sus_seen for
   R_DISGUISE. It does not use the gestures' switch, the stages' switch or spotting.rs's patient blend.
8. Difficulty changes time, not order: the cost is in seconds of each difficulty's bar. The fall speed may differ by
   difficulty (a first guess: the same everywhere). The order of the stages never changes.
9. Loading keeps his stage: blend in has no state to save. After a load it is not running until the key is held again.
   The bar is the one count, the Instinct bar is RR_SlowFill as now, and stages.rs saves its rows as now. Pause and
   menus stop it, because it runs on sus_seen's game-time dt.
10. Stricter levels: no blend in on marked hostile ground (it starts at 4, outside blend in's range) or while
    trespassing (bl_pure.rs can: Trespass). A manhunt's start at 2 is a floor it does not go under.

## 6. Section 4's questions (memo)
- Kind: A only.
- Outfits: any disguise. Not 47's suit. Colleagues in the same outfit: half effect (proposal).
- Difficulties: all. Professional pays from a bar that does not refill.

## Open for the owner
The key. The whistle and its pan (rule 2). Half effect for colleagues. The fall speed (0.08 a second) and the drain
(1 to 2 s of bar a second) are first guesses. Whether a noise heard while blending still counts (PLAN.md: left alone).
