# AI and gameplay depth: Contracts / Blood Money style upgrades for C47 (game-free RE, 2026-12-02)

Static research only: HitmanDlc (base 0x0fcc0000) read with capstone, the shared guard scripts (`tools/scratch/
c1_4src/`: being.sdl, Guard.sdl, StdEvents.sdl) and the mod's plugins / level-script tools. Nothing was run.

## 1. Suspicion / notoriety: what exists, what bodies-found escalation needs

**What the Suspicion meter uses today** (`plugins/c47menu/src/suspicion.rs`, feature `suspicion`).
- **The hook:** ObjectVisible send in the track-link update, `0x0fdfd58d` (the loop in `0fdfcf00`). The stock event
  for 47 is held per watcher while that watcher's suspicion s < 1.
- **Rate:** `rate()` (suspicion.rs:131) = base 0.5/s × distance × view angle × stance × action (drag 3.0 / armed 2.5 /
  running 1.5) × zone (scene ints `RR_HostileZone`, `HitmanNotAllowedHere`) × disguise × difficulty.
- **Decay:** −0.15/s after 1.5 s; a full meter holds for 10 s.
- **Ref → object:** `0x0fdf3380` (ecx = ref).

**What the scripts already count** (rr_stats.py, scene ints that saves keep):
- `RR_StBodies`: bodies found, from Guard.sdl ExamineBody.
- `RR_StWit`: witnesses.
- `RR_StSpot`: times spotted.
- `RR_StAlarm`: alarms.

**What stock C47 already has, unused as "notoriety":**
- Guard.sdl's help request / NewTarget broadcasts **47's outfit** (`sTargetDressName`) to the other guards. So a
  "compromised disguise" exists per mission; rr_body_blame uses it.
- Neutrals report bodies to guards (`ExamineHelpRequest`, `tHelpRequest.iThreatType == 1`), and guards come to look.

**What is missing for bodies-found escalation per level** (Contracts / BM style: each body raises the level's alert):

| piece | how | where | effort |
|---|---|---|---|
| level alert value | derive from `RR_StBodies` + `RR_StAlarm` (+ `RR_StSpot`) each tick; no new script needed | suspicion.rs `rate()`: one more factor, e.g. ×1.0 / 1.4 / 1.8 / 2.5 for 0 / 1 / 2 / 3+ bodies | S (0.5 day) |
| it cools down | time since the last body (record `RR_StBodies` changes with game time; scene float like rr_body_blame's `RR_ThreatSeenAt`) | suspicion.rs + a scene float (kept by saves) | S |
| guards act on it | at level 2+: the disguise check like rr_enforcers' (the current outfit draws suspicion from every guard at < 4 m, not only Lee Hong's); at 3: lockdown, the outfit is broadcast as compromised (the stock NewTarget broadcast) | Guard.sdl patch (`rr_alert_levels.py`, modelled on rr_enforcers / rr_body_blame) reading a scene int `RR_AlertLevel` that the plugin writes | M (2-3 days) |
| HUD | an alert pip next to the meter (overlay.rs, as the meter) | overlay | S |
| carry-over (BM notoriety) | witnesses / spotted / alarms at mission end go to the profile (profiles.rs `times.ini` / flags); the next mission's base rate is scaled by it | profiles.rs + suspicion.rs | S-M |

Testable headless: kill a guard and fake a body find by calling `ExamineBody` through the script (as test_body_blame
does), then read the export `c47menu_sus` [7] (last rate) before and after.

## 2. Hearing: footsteps / noise radius (found)

**Sound events reach characters through a per-NPC delivery function: `0x0fdfd8e0`** (NPC vtable `0xfeca998` slot
0x8b4; called from `0xfdf3960`). It walks the frame's sound records and sends the script event **`Msg_Sound`**
(string `0xfef2d90`, send at `0xfdfda5f` to the script at `+0xa43`, the same object suspicion.rs uses).

**Sound record:**

| offset | field |
|---|---|
| +0x00 .. +0x0c | (header; +0x0c = type) |
| +0x10 | distance, a double in cm (×0.01 → `ev.fDistance` in m) |
| +0x18 | owner ref (resolved with `0xfdf3380`; the watcher's own sounds are skipped) |
| +0x1c / +0x20 | position (the script gets `ev.fx` / `fy` / `fz`) |

**Types** (StdEvents.sdl enum): 1 SHOT, 2 GUN_EMPTY, 3 PAIN, 4 FOOTSTEP, 5 DOOR, 6 BULLETIMPACT, 7 DIE,
8 STRANGULATED, 9 SILENT_SHOT.

**Hearing radius per type** (switch `0xfdfda88`; delivered only if distance ≤ limit):

| type | limit | constant | note |
|---|---|---|---|
| 4 FOOTSTEP | **10 m** | `[0xfebe028]` = 1000.0 (**shared by 10 code sites**) | also dropped when the walker's state word (`+0x3034`) has bit 0x100 (standing) and its vfunc 0x324(0x200014) is true |
| 5 DOOR | 10 m | same `0xfebe028` | |
| 6 BULLETIMPACT | 15 m | `[0xfecb318]` = 1500.0 (private) | rr_lure uses 4-12 m of it |
| 8 STRANGULATED, 9 SILENT_SHOT | **7 m** | `[0xfecb310]` = 700.0 (private) | |
| 1 / 2 / 3 / 7 (shot, gun empty, pain, die) | no limit here | - | the emitter's own range only |

There is **no stance factor**: a sneaking 47's footsteps carry as far as walking ones. Whether the hero emits
footstep records at all while sneaking is an emitter-side RE item (below).

**What the scripts do with footsteps today** (Guard.sdl):
- In the alert/attack group (Guard.sdl:833-856): case 4 → if `fDistance < 10` AND the emitter is the guard's
  **current target** AND `TrackLinkObj.IsObjectRunning(owner)` AND not visible → `Alert.PersueRunningSuspect`.
- An unaware guard ignores footsteps completely. being.sdl / DoorGuard only use 8 / 9 (strangle / silent shot within
  4 m or visible) to break dialogs.

**Upgrade: noise by stance** (Contracts / BM: sprinting is heard, sneaking isn't):
1. **Engine side (plugin):** redirect the two operand pointers of the footstep / door compares (the 4 bytes at
   `0xfdfd958` and `0xfdfd998`, each pointing at `0xfebe028`) to plugin-owned doubles. Better: a small stub at
   `0xfdfd953` (type-4 case) that picks the limit from the emitter's state word:
   - running (0x10002 / 0x10000 bit): e.g. 15 m
   - walking: 6 m
   - sneaking (0x40000): 1.5 m
   - crouch-walk (crouch.rs puts sneak + clips): 1 m

   The 1500 / 700 constants are private and can be patched in place (silenced shots 7 m → e.g. 5 m on Easy, 9 m on
   Professional).
2. **Script side (`rr_footsteps.py`, Guard.sdl idle handler, after rr_lure's case 6):**
   - case 4, emitter = 47, not visible, idle guard (`iStatus 0`), running: turn and look (`LookAt`), raise suspicion.
   - Twice within a few seconds: investigate the spot with rr_lure's `Alert.SlowApproachAiming` route.
   - Needs `script_size_limit`, like small talk / lure.
3. **Plugin side:** add a "heard" rise to that watcher's suspicion s (suspicion.rs `WATCH` table, keyed by the
   watcher's tlo). The meter then reacts to noise too, with no script work. The sound loop gives watcher +
   distance + type at one hook (a stub around the `Msg_Sound` send at `0xfdfda59`).

**Effort:** engine radii S (1 day with tests); script reaction M (2 days); suspicion rise S.

**RE item:** the emitter side. Where 47's footstep records (type 4) are created: the animation footstep keys or the
movement code. That tells whether sneaking already emits nothing (then only the running and walking radii matter).
Search: writers of a record with `[+0xc] = 4` / the caller list of the frame's sound list builder; one breakpoint on
`0xfdfd953` in a game slot gives it.

## 3. Cheap high-value gameplay upgrades (ranked by value / effort)

| # | upgrade | how (addresses) | value | effort | risk |
|---|---|---|---|---|---|
| 1 | **Noise by stance** (sprint heard, sneak silent) | §2: stub at `0xfdfd953` / operand redirect at `0xfdfd958` & `0xfdfd998`; Guard.sdl case 4 for unaware guards | high: makes sneak / crouch meaningful | S-M (2-3 d) | low (data + one stub) |
| 2 | **Bodies-found alert levels** | §1: `RR_StBodies` / `RR_StAlarm` → suspicion factor + `RR_AlertLevel` scene int → Guard.sdl disguise checks at level 2+, lockdown at 3 | high | M (3 d) | low-med (script size) |
| 3 | **Suspicion rises from what guards hear** (shots, strangling, footsteps out of sight) | stub at the `Msg_Sound` send `0xfdfda59` (watcher `+0xa43`, record type / distance) → `WATCH[s]` | med-high | S (1 d) | low |
| 4 | **Silencer / strangle noise tuning per difficulty** | patch `0xfecb310` (700) / `0xfecb318` (1500) at mission start from [Suspicion] ini by difficulty | med | XS (0.5 d) | very low |
| 5 | **Notoriety carry-over** (BM) | profiles.rs stores witnesses / spotted / alarms per mission; next mission's suspicion base ×(1 + notoriety); a laptop "bribe" spends Mercers to clear it (the money system exists in the progression spec) | med-high (campaign texture) | S-M | low |
| 6 | **Compromised disguise memory** | the stock outfit broadcast (`sTargetDressName`): keep it as a scene string (`RR_BlownDress`) so the outfit stays blown after the alert cools (rr_body_blame already writes the cooldown); suspicion.rs disguise factor ×3 for that outfit | med | S | low |
| 7 | **Neutrals report sightings, not only bodies** | Neutral.sdl / being.sdl: a civilian who sees 47 armed (`ObjectVisible` + weapon in hand) starts the stock help request (`tHelpRequest`, threat type 2) that guards already answer (`ExamineHelpRequest`) | med (BM "witness runs to guard") | M (2 d) | med (civilian scripts vary per level) |
| 8 | **Guards notice opened doors / missing colleagues** (both built, both removed by the owner, 12-20 and 12-25) | DOOR sounds already reach them (type 5, 10 m); a patrol leader noticing a missing patrol member = scene ints per patrol (rr_clone_orders style) | med | M | med |
| 9 | **Lure with thrown items** (BM coin) | rr_lure handles bullet impacts; an item dropped / thrown next to a guard = MSG_DROPITEM + a fake BULLETIMPACT-type sound at the spot. The sound list builder is the emitter RE item in §2; once known, a plugin can add records | med | M (after the RE item) | med |
| 10 | **Accidents** (BM: push, falling objects) | not cheap: no physics push exists. Furniture physics prototype (graphics notes §9) is the base; out of scope here | high | L | high |

## Addresses used

| what | address |
|---|---|
| ObjectVisible send (suspicion hook) | `0x0fdfd58d` |
| ref → object resolver | `0x0fdf3380` |
| track-link update | `0x0fdfcf00` |
| sound delivery (NPC slot 0x8b4) | `0x0fdfd8e0`; caller `0xfdf3960`; type switch `0xfdfda88` |
| footstep case | `0xfdfd953` |
| footstep / door limit operands | `0xfdfd958` / `0xfdfd998` → 1000.0 at `0xfebe028` (shared) |
| bullet-impact limit | 1500.0 at `0xfecb318` |
| strangle / silent-shot limit | 700.0 at `0xfecb310` |
| `Msg_Sound` send | `0xfdfda59` (`push "Msg_Sound"`; script object `[watcher+0xa43]`; `[ZSys+0x38fd]` vfunc 0x64 = post script event) |
| `IsObjectRunning` native | string `0xfef21e0`, used at `0xfdf4678` |
| scene ints | `RR_StBodies` / `RR_StWit` / `RR_StSpot` / `RR_StAlarm` (rr_stats.py); `HitmanNotAllowedHere`, `RR_HostileZone` |

## Tests to write (with the implementation)
- **Headless C1_4:** a guard 8 m away with 47 behind him:
  - sneak past → no `Msg_Sound` type 4 delivered (counter export on the stub)
  - run → delivered and the guard turns (state change, script log "RRSTEP")
  - walk at 8 m with the walk radius 6 m → not delivered
- **Body escalation:** fake two body finds (script call) → `RR_AlertLevel` = 2, suspicion rate ×1.8 in `c47menu_sus`
  [7]; after the cooldown it returns to 1.
- **Silencer tuning:** a silenced shot at 6 m → heard on Professional (9 m), not on Easy (5 m).
