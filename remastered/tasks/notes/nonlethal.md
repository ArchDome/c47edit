# nonlethal session notes (newest first)

Research: `tasks/notes/re-nonlethal.md` (branch `re-objectives`): the syringe's engine path, shop table, Contracts
takedowns, staged plan.

## 2026-12-02 (evening) - takedown playback (plugin) + installer step - compile-checked / static test, NOT run

**Plugin: `plugins/c47menu/src/takedown.rs`** ([Takedowns] Enabled=1 Knife=0; build_mod writes Enabled from
`takedown_anims`). Decoded statically (HitmanDlc):
- 47's close-kill handles (set up by 0xfdddc60): +0x2e25 Poison, +0x2e21 Carrot, +0x2e41 Cut_Throat, +0x2e1d
  Carrot_Dummy, +0x2e29 Stabbing. (The earlier note had +0x2e25 / +0x2e21 right; Cut_Throat is +0x2e41.)
- Strike +0x8b4 (0xfde7db0): "*Poison*" item -> Poison + `push 40.0f` (0xfde817b), else (wire) Carrot + `push 100.0f`
  (0xfde8198); the float = the frame at which 0xfdb2800 calls vfunc 0x894 (0xfde7d70: clears busy 0x8000000) = the
  LOCK-OUT end. Knife strike = player vfunc +0x8a8 (0xfde8750): Cut_Throat + `push 30.0f` (0xfde88a9), callback 0x8a4.
- Victim clip: hit chooser 0xfd9c1f0 (thiscall(victim, 3 args) ret 0xc; vtable slots 0xfec67a8 / 0xfeca578 /
  0xfecb05c) returns "Die_Poison" (hands 5 + *Poison*) or "Die_Carrot" (hands 6). Die_Throat_Cut is NOT in the DLL
  (comes from level data): knife / cleaver victims keep the stock clip -> those are behind Knife=0.
- Per strike: pick a random variant whose RR_ clip exists in 47's clip array (crouch.rs find_clip), write its record
  into the handle, patch the unlock immediate to frames - 4, call the original (chained through the syringe stub
  when that is on), restore both. The chooser wrapper returns the matching RR_Die_ name within 1.5 s of a swapped
  strike only if the victim's own lookup (vfunc 0x47c) finds it - else the stock pair. Export `c47menu_takedown`
  (swaps | victim swaps << 8 | victim misses << 16 | no clip << 24 | on << 31). Every patch site / slot is checked
  against this game version first; anything unexpected = stays off.
- Still open: the pair's relative placement on screen (C47 moves the victim 50-60 units in front; the Contracts root
  motion ends ~75 cm forward-left); the victim clips only exist on Skeleton_07 (other NPC skeletons -> victim
  misses, the stock die clip plays with 47's new clip: copy them to the other skeletons the rr_frisk_anim way).

**Installer:** `c47rr_install.py takedown_step` (after crouch_step; features.ini takedown_anims, missing = no; the
player's own Contracts via find_contracts; every pair; "already in" = done). package_nexus hidden imports +
anm_takedown_port, c47spk. Note (Antigravity 2026-12-01, not fixed here): the installer's work folder is
tempfile.mkdtemp on C: - both the crouch and takedown steps write there.

### Tests to run
- Static (PASS here): `python tools/tests/test_takedown_install.py` (scratch copy of C1_1: off = unchanged, on = all
  20 clips, second run unchanged), `test_takedown_port.py`.
- With the game (to write when slots are free; RUN_ALONE): install with takedown_anims = yes on a TEST copy, C1_1:
  give 47 the wire, strangle a guard (Skeleton_07) -> c47menu_takedown swaps 1 + victim swaps 1, 47 free again at the
  clip's end (busy bit clear), screenshot mid-kill; same with the syringe (with and without [Syringe] Enabled: the
  chain); a non-guard victim -> victim misses 1, no crash; feature off -> export 0, stock kill.

## 2026-12-02 (latest) - sedated targets: decision + implementation (compile-checked, not run)

**Decision: [Syringe] TargetPolicy=0 (default) = the syringe is refused on a mission target** (toast "A target must be
eliminated, not put to sleep"; no dose used; the prepare's armed flag is cleared as the strike would). Why: per
re-objectives.md, objectives complete from the TARGET's own death path (C++ name compare in the level's ActorDead,
`ObjectiveCompleted` / level messages from its script's OnDead). The syringe victim is engine-dead, so those fire
anyway; holding them back (option b) would leave a target that can never be completed later (no wake-up exists) and
the mission stuck - or would need per-level hooks on every target path (C1_1/C1_2/C1_3 C++ compares, C2_2 / C4_3
messages, C1_4 / C3_1 scripts). Refusing avoids both. TargetPolicy=1 = allow: it then counts as an ordinary target
kill (objective done; rating: target kill, NOT sedated).
- Victim check: the living character nearest to 47 (within 110 units; the strike needs him right in front) is a target
  by rating.rs's per-level [RatingTargets] table (`is_target` made pub(crate): one word in rating.rs). Needs the rating
  feature's table loaded (the rating plugin part on); without it nothing is refused.
- Sedated tracking by GROUP NAME too (`sd_is_sedated_name`), cleared on a new mission. For F5 / F9 (saves.rs is the
  saves session's, locked): exports `c47menu_sedated_name(i, out)` (save each) and `c47menu_sedate_restore(name)`
  (after a load; `0` = clear). The saves session should call them; not wired here.
- rating.rs (rating session): sedated deaths must never count as kills - with TargetPolicy=0 a target can't be
  sedated, so only non-targets need the rule they already added; for TargetPolicy=1 the target kill stays a kill.

Tests to run (with the game): test_syringe.py (non-target victim: sedated, 1 dose left) + a new case: a target in
front (C1_1 RedDragon_ChiefNegotiator via a PoisonInjection copy, or C5_1 with [RatingTargets] C5_1=SP_BathRoom
pointed at the test victim) -> refused, 2 doses left, victim alive. Write when slots are free.

## 2026-12-02 (later) - Contracts takedown animations: converter (stage 3 + variants), static checks PASS

`tools/anm_takedown_port.py` (new): appends Contracts takedown pairs to a C47 level's Pack.ANM - 47's clip into
Skeleton_01 (set 0), the victim's into Skeleton_07 (guards) - reusing anm_crouch_port's retarget / encoders /
"only append" rule; retarget references: Walk_Forward (47) and Walk (Reg_Male / Skeleton_07); frame WINDOWS + a blend
at splices; root motion kept (or `--root zero`); clips missing from the default Contracts scene are taken from
another scene (Meatcleaver_Behind: C00-1). Output only in git-ignored local folders (game data, AGENTS rule 2).
`tools/apply_takedowns.py` (new): runs it over an INSTALLED game folder (like apply_crouch.py). Feature
`takedown_anims = no` in features.ini; the installer step (like c47rr_install.py crouch_step) is not wired yet.

Pairs (10 pairs, 20 clips; all checks PASS on C1_1 and C5_1, every frame within 1 deg of the source):
| pair | 47 clip (frames) | victim clip (frames) | C47 templates |
|---|---|---|---|
| syringe | RR_Kill_Syringe 90 = Kill_Syringe 0-56 + 248-280, 6-frame blend (grab, jab, kneel, stand up) | RR_Die_Syringe 65 (0-64: grabbed, falls, still) | Poison / Die_Poison |
| wire | RR_Carrot 146, RR_Carrot_Quick 25, RR_Carrot_Alt_01..03 156 / 241 / 106 | RR_Die_Carrot 141, RR_Die_Carrot_Quick 36, RR_Die_Carrot_Alt_01..03 156 / 201 / 106 | Carrot / Die_Carrot |
| knife | RR_Knife_Alt_01..03 179 / 166 / 264 | RR_Die_Knife_Alt_01..03 154 / 148 / 189 | Cut_Throat / Die_Throat_Cut |
| cleaver | RR_Cleaver_Behind 89 | RR_Die_Cleaver 89 | Cut_Throat / Die_Throat_Cut |
(Contracts 281-frame Kill_Syringe timeline: grab + jab 0-30, the victim falls 30-60 and lies still, 47 kneels with
the body to ~250, stands up 250-280; 47's root ends ~75 cm forward-left: he follows the victim.)

**Not done (next, needs the game):** playing them - the plugin points 47's handle (+0x2e25 Poison / +0x2e21 Carrot /
+0x2e41 Cut_Throat, vfunc 0x690 lookups like the crouch swap) at the RR_ clips, picks a variant per strike, and the
victim's clip (hit chooser 0x0fd9c1f0 returns "Die_Poison" / "Die_Carrot"; a renamed record or a hook there); the
strike lock-out (40.0 / 100.0 frames pushed in 0x0fde7db0) patched to the new lengths; the pair's relative placement
(C47 puts the victim 50-60 units in front) checked on screen; the victim clips copied to the other NPC skeletons
(only Skeleton_07 gets them; rr_frisk_anim way).

### Tests to run
- Static, no game (already PASS here): `python tools/tests/test_takedown_port.py` (skips if no Contracts copy).
- With the game later: an apply_takedowns run on a TEST install + a level load (the clips exist: TrackLinkObj.PlayAnim
  by name on a guard / hero), before any plugin side.

## 2026-12-02 - sedative syringe, stages 1 (shop, partial) + 2 (plugin) - built and compile-checked, NOT run in the game

Feature `syringe` (features.ini, default **no**) -> c47menu.ini `[Syringe] Enabled / Uses=2 / Name=` and the laptop
shop step.

- **Plugin, `plugins/c47menu/src/sedative.rs`** (new; lib.rs: module + `sd_init` next to `dh_init` + `sd_tick` in the
  worker list; overlay.rs: 2 toast texts): the player class's prepare / strike vtable slots (0x0fec9eb4 +0x8b8 =
  0x0fde8280, +0x8b4 = 0x0fde7db0; thiscall(player, item), ret 4; checked against this game version) point at
  stubs. Only items whose group name matches "*Poison*" (the engine's own syringe test, 0x0feed7b0) and `Name` if
  set. A hit = the strike set the busy bit 0x8000000 at player +0x3034 (a miss doesn't): one use gone ("One dose
  left" toast at the last one); with none left the prepare is refused ("The syringe is empty": no armed state, so
  the strike does nothing). Uses refill when a new mission's CUI appears. Sedated: dead flags (+0x76e of the
  track-link objects) snapshotted on the game thread just before a hit; the first character dead within 4 s that
  wasn't before = sedated (`sd_is_sedated(tlo)`, `sd_sedated_count()`, export `c47menu_syringe`). The victim still
  dies the engine's way (Die_Poison): a body you can drag / undress, guards find it - the design in re-nonlethal.md.
- **Data, `tools/rr_syringe.py`** (new; build_mod.py laptop branch + ini text): `shop_zip` sets the syringe's shop
  bit 0x100 in a laptop's StateEquipment close-combat mask (4th value after the class block) ONLY where the laptop
  has the PoisonInjection item group; `report` lists them. Stock: only C5_1 / C5_2 (and the C5_1 laptop, mask 0x0)
  carry the item, so today this makes the C5_1 shop sell it. Report (clean GOG): close-combat masks C1_x 0x6, C2_x /
  C3_1 / C4_1 0x5, C4_2 / C4_3 / C5_1 0x0 (the FIXES C1_1 value 6 confirms the index).

**Open (next):**
1. Copy the item into the other laptops and mission levels (item group + inventory-list entry + Full / Empty item
   states + model + textures, object refs remapped; c47spk / c47_transplant) - needs a game run to verify.
2. rating.rs: don't count `sd_is_sedated` deaths as kills (rating.rs is the rating session's; it may also want
   "sedated" as a stat). Scripts that fail a mission on a death (C1_4 HerbShopOwner, C2_1 Ivan ...) still fire.
3. Uses across saves (saves.rs keeps scene values only): the count resets on load / respawn today.
4. The `Die_Poison` clip exists only for Skeleton 07 / 10: copy it to the other NPC skeletons (rr_frisk_anim technique).

### Tests to run (game slots needed; RUN_ALONE)
- New: `python tools/tests/run_all.py syringe` (`--stock` = the main checkout's c47menu.asi, must FAIL).
  **PASS 2026-12-02** on main + nonlethal (hit, 1 dose left, victim sedated). The first runs failed on the test, not
  the plugin:
  - C5_1's intro cutscene ate the menu input and put 47 back at the start.
  - The bathroom attendant walks his rounds.
  The test now skips the intro and moves 47 live next to the still TV-room patient ("Madman - Tv2"), trying 8
  sides.
  - **Plugin fix found by it:** a run that hit but never counted the victim. The "sedated" pick waited a hard-coded
    4 s of wall-clock time for the first death, but the death animation runs in game time, slower when frames drop.
  - Now the character in front at the hit (`nearest_in_front`, the same 110 cm pick as the target check) is the only
    one that counts. The window is `[Syringe] SedateMs` (default 10000), and the full scan is used only if nobody
    was found.
- Regression for the touched files: `garrote_real garrote_action quick_items` (the same hero close-kill path, now
  through the stubs) and any toast test (overlay.rs toast list).
- Build check: `python tools/build_mod.py` with `syringe = yes` logs "syringe in the shop" for C5_1_LapTop.zip and
  writes `[Syringe] Enabled=1`; with the default `no` nothing changes.
