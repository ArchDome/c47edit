# nonlethal session notes (newest first)

Research: `tasks/notes/re-nonlethal.md` (branch `re-objectives`): the syringe's engine path, shop table, Contracts
takedowns, staged plan.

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
- New: `python tools/tests/run_all.py syringe` (`--stock` = the main checkout's c47menu.asi, must FAIL). The
  placement behind the C5_1 bathroom attendant may need `--behind N` / `--forward` tuning on the first run.
- Regression for the touched files: `garrote_real garrote_action quick_items` (the same hero close-kill path, now
  through the stubs) and any toast test (overlay.rs toast list).
- Build check: `python tools/build_mod.py` with `syringe = yes` logs "syringe in the shop" for C5_1_LapTop.zip and
  writes `[Syringe] Enabled=1`; with the default `no` nothing changes.
