# Owner's wishes: summary (2026-12-31)

Full table: TABLE.md (same folder). 155 game wishes (W118 is an empty slot), groups A to I. Reading only, no game run.
045 = 615173dbb + playtest023. 046 = e516fe40d + playtest025_10p + pro_reload yes, died_page no, look_after_load no.

Counts by state: IN 045 23 | IN 046 39 | BUILT, SWITCH OFF, NEVER SEEN 37 | HALF BUILT 41 | NOT BEGUN 14 | DROPPED 1 (W73).
So 61 of 155 reach a playtest; 37 more are built but have never been switched on in a package.

Checks made while merging the four reader tables:
- W97: b11's play statistics page draws a pie with a legend (play_page_pure.rs, play_page.rs, a2-play-stats-2 e62c1f90b).
  The "bar per rating" reading came from the play_stats_page label in b11's features.ini, which is stale text.
- The CD reader used 80a99a921 + playtest024_trial. Every switch its rows name has the same 046 value in playtest025_10p
  (ab/eff_new.txt). None of its rows touch hd_textures, sharp_theatre_walls or deal_load.
- second_wind_beat: the 046 preset sets it under [fixes], the base file has it under [levels] (no). build_mod.py reads keys
  across sections, the later one wins, so it is yes. The installer's own lookups take the first section: worth tidying.
- W131 is in work on a2-track-prizes; the item wheel rework (W94) is in work on a2-ioi-wheel.

## (a) Nobody began these (warmest or most repeated first)
1. W24 alarm helicopter with searchlight and gunner in C2_2, one in C4_1, doubled on Professional (asked 3 times; paper only).
2. W28 C2_1 intro film: boat, landing, ladder (storyboards only).
3. W75 campaign stakes that grow mission by mission with the same rules.
4. W138 a three-level Kim Bo arc in Copenhagen (place survey only).
5. W147 white suit details: slanted striped tie, white gloves.
6. W150 a Die Hard style cheat with 80s one-liners.
7. (W153 moved: the death film case was cured in 19306ab15, see TABLE.)
8. Asked once: W15 bridge in C4_1, W21 Ivan boss fight, W47 ragdoll arm flailing, W132 sword fight
   with Lee Hong, W139 three bonus missions, W148 monologue over the escape, W149 British briefing voice, W152 our own crouch.
Warm wishes that are begun but far from done: W116 cleanup mode, W120 cleaner van and ghost-town rating, W135 freelance mode.

## (b) Built differently from the words
1. W37: the Owner wanted no "guard just recognises him" shortcuts; recognise_disguise (same outfit, full meter = attack) still ships yes.
2. W152: the wish is our own crouch; crouch_walk plays Contracts' crouch clips from the player's own install.
3. W92: the mode page sits on the title after the profile pick, not behind the home laptop; the game does not boot into the hideout.
4. W128: one shared picture was asked for SA, SO SA and BA; each rating card has its own view.
5. W119: past papers are read at the desk and wall, not picked up as flyer objects.
6. W74: only the second wind song distorts near death, not all sounds (switch off).
7. W46: the sync fix mouth_sync is off; the older talk_anims, which caused the complaint, ships.
8. W122: the mission clock stops during the 9 s van film; the wish says it never stops.
9. W141: the ending film opens floor shutters into white, not a pavement hatch into sunlight.
10. W111: C2_2's stock car bomb in a truck can still be found, though the car bomb was to be shop-only.
11. W134: twelve walkthrough notes, not one document. W5: the garden label still says 24 rocks; the code builds 7.

## (c) Wishes that contradict each other, with a way to settle each
1. W71 vs W99 (hold E): built as a split, blend when a guard eyes the disguise, else the action menu (blend_in off).
   Settle: Owner plays blend_in once and confirms the split; lean-E from the pad never counts (gp_pure rule).
2. Jaguar fine vs small animal fee (W115, W67): built as two rows, a large fine for the jaguar, a small fee per other animal.
   Settle: keep it; the jaguar is the named exception. Owner confirms the 80/100/150 % of pay.
3. W124 vs W126: BA halving (badass = 50) is still on in 046; the later par-scaling words never mention BA.
   Settle: Owner says keep, or set badass = 100 in mod/economy.txt.
4. W143 vs Contracts parts on by default: crouch_walk yes, leehong_voice yes, contracts_walk yes in the 046 preset.
   Settle: the later "keep what we have" keeps them; Owner decides only leehong_voice, which uses Contracts voice files.
5. W142 vs W141 and W143 (Italy ending): later words win: Italy only as a secret, no other game's map, a prerendered film.
6. W58 and W152 vs own-work rule: the whip already uses 47's own chop; settle the crouch by building our own (W152).
7. W18 vs W76: tips may name keys, never the way; key_tips already works so. Keep that line for every new tip.
8. W4 vs W5: fewer, bigger rocks won (7 built); only the stale label is left to fix.
9. W33 vs W34, W110 vs W111, W103 vs W104, W25, W137: settled in the build already, nothing to decide.
