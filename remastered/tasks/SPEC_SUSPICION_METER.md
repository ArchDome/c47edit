# Spec: suspicion meter, hostile zones, difficulty

Status: design draft 2026-11-30 (owner's playtest-004 wishlist). Not started. Inspired by the Absolution / World of
Assassination meter and Blood Money's AI, as a design reference only (feel and rules, no code or data from them).
Code reference: Blood Money's Glacier 1 decompile (`J:\Tools\ghidra_projects\decomp\HitmanBloodMoney.exe.c`, local).

## 1. What the player gets
- A **pointed semicircle** above the centre of the screen that fills **white -> yellow** while someone is noticing
  47. Its point turns to aim at the **nearest person who is noticing him** (on screen or off), like a compass
  needle.
- **Full = spotted.** The meter flashes and goes solid yellow for about 1 s, then the person reacts (sections 3 and 4).
- A **whistle** (a rising tone) plays while the meter fills: its pitch follows the fill, its volume follows how
  fast it rises. It stops when the meter falls.
- **Easy:** meter visible, whistle on. **Professional** (replaces Hard): meter hidden, whistle on (sound is the
  only warning). The whistle stays a separate option, default on everywhere.

## 2. One meter per watcher, the HUD shows the worst
- Each NPC that can see 47 keeps its own suspicion value `s` in 0..1. The HUD shows the highest `s`, and the
  needle points at that NPC.
- `s` rises while that NPC sees 47 doing something suspicious; it decays when he stops.

Rise per second = `base x distance x view x stance x action x zone x disguise x difficulty`

| factor | value (tuning start) | notes |
|---|---|---|
| base | 0.5 /s | fills in about 2 s at close range in a hostile zone |
| distance | 1.0 at <= 5 m, linear to 0 at 30 m | beyond 30 m nobody notices |
| view | 1.0 inside a 60-degree cone, 0.3 out to 120 degrees, 0 behind | needs a line of sight (the engine's own visibility test) |
| stance | standing 1.0, sneak 0.7, crouch 0.5 | crouch/sneak are from c47menu crouch.rs |
| action | walking 1.0, running 1.5, gun out 2.5, climbing/dragging a body 3.0, standing still 0.6 | |
| zone | public 0 (actions only), trespass 1.0, hostile 2.0 | see 3 |
| disguise | 47's suit 1.0, matching disguise 0.25 (peers of the same outfit 1.0, as in WoA's "enforcers") | the C47 enforcer work already marks who sees through outfits |
| difficulty | Easy 0.6, Normal 1.0, Professional 1.4 | |

Decay: -0.15 /s after 1.5 s without a rise. After a full meter, `s` decays only once the NPC's alert ends.

## 3. Zones
- **Public:** only actions raise `s` (gun out, body dragging, running into people, climbing).
- **Trespass** (what we already built): a full meter -> the current forgiving behaviour: warning line ("leave
  immediately"), the guard walks up slowly, then escorts or escalates.
- **Hostile** (new): a full meter -> shoot on sight, alert to nearby guards. Marked per level (start: compounds,
  boss rooms, armed areas). The level data needs a way to mark areas: reuse the trespass area mechanism with a
  "hostile" flag.

## 4. Reactions when the meter fills
| situation | Easy | Professional |
|---|---|---|
| trespass zone | warn, walk over slowly, escort out | warn once, then escalate fast |
| hostile zone | warn and draw weapon, 2 s to leave | open fire |
| 47 seen with a body / gun drawn | investigate, then combat | combat |
| 47 seen next to a found body (playtest 004: the guard walked away) | blame 47: investigate him | combat |

The alert around a found body cools down over time. After it cools, a guard bags the body and carries it off
(Blood Money; separate spec).

## 5. Engine work (what has to be found first)
1. **Who sees 47, and how much.** Find the C47 AI's sight check and alert states in the Ghidra export
   (HitmanDlc.dlc: actor perception, "alert" / "suspicious" message handling). Blood Money's version of the same
   code is the map: its perception function names and structures should line up closely.
2. **Per-NPC value.** Store `s` in a plugin table keyed by actor (c47turn or a new c47ai module), updated once
   per frame from the sight check. Don't change the engine's own alert state until `s` is full, then send the
   engine's existing alert message, so the stock reactions run.
3. **HUD.** c47hud draws the semicircle (it already draws icons in screen space at any resolution). The needle
   angle = the bearing to the NPC relative to the camera heading.
4. **Sound.** A short sine/whistle sample pitch-shifted by `s` through the game's sound system (check the
   channel limit first: the audio cut-out item in FIXES.md).
5. **Options.** Meter on/off, whistle on/off, difficulty, in the new in-game options page (session ui).

## 6. Tests (headless)
- A guard at 5 m in a hostile zone, 47 walks into view: the meter starts filling within 0.2 s, is full in about
  2 s, and the guard opens fire (Professional) or draws and warns (Easy).
- Crouched at 20 m: the meter fills much more slowly and never fills before 47 leaves the cone.
- Matching disguise among non-enforcers: the meter stays low while walking; it fills when 47 runs with a gun drawn.
- Needle: an NPC behind 47 on the left -> needle angle between 90 and 180 degrees left.
- HUD hidden on Professional; whistle pitch rises with `s`.
- Stock run (`--stock`): no meter, unchanged AI.

## 7. Open questions for the owner
- Should the meter also show *why* (e.g. a small icon: trespass / weapon / body)?
- Is a separate red "hostile" state wanted (WoA shows search/combat states), or just yellow?
- Should Normal stay as a middle difficulty, or only Easy and Professional?
