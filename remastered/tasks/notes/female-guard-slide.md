# Female guard's pistol has no slide (playtest 013, FIXES "Characters / models"), 2026-12-20

Owner (013): "The female guard (the one who shot at 47) has a pistol with no slide."

## Which pistol
- C1_4 has three female bodyguards (Characters/AsianBodyguardF*, suit AsianBodyguard_Female): AsianBodyguardF_sf_strg_Lobby2
  and AsianBodyguardF_sf_brothel_Brothel2Ptrl carry GunBeretta92, AsianBodyguardFLobbyPatrol an Uzi (SubUzi, no slide).
  Read from the TLO's `Weapon` ZGEOMREF (the item group PullWeapon makes the guard's gun from, disarm-pickup.md).
- The guard's gun is a copy of the same item group 47's Beretta uses: `Item` > `Beretta92` frame + sibling
  `Beretta92_SlideMatPos_Activate` (live, lockstep: both children of her "Item" once she draws).

## Cause
Same as 47's Beretta (pistol-slides.md, fp-re.md): the engine draws the moving Activate slide only after the gun has
fired (its state mask is 0x20), and the hand-made hi-res Beretta frame carries no slide of its own. A guard who has just
drawn showed a gun without a slide; it appeared only while she fired. Nothing is specific to the female model: male
Beretta guards (AsianBodyguard_sf_strg_HallRoomCorr4, ...) had it too; the owner met it on the female who shot at him.

## Already fixed
`pistol_slide_at_rest = yes` (37a4e91, merged 6cc916d) gives the Activate slide the frame's state mask (every state,
so NPC-held guns too) and keeps no baked copy in the frame. Checked on the current build:
- static: both female Beretta groups pass the slides-at-rest checks (0 frame triangles on the slide, doubling 0.17, slide
  drawn at rest); on a stockified C1_4 (test_pistol_slides.stockify) the same check FAILs (624 triangles, doubling 0.94,
  not at rest).
- live: a lobby female made to PullWeapon at spawn holds Item > Beretta92 + Beretta92_SlideMatPos_Activate, the slide at
  the frame's own position (16.13, 0.89, -0.51; delta 0).
No code change needed. Not judged by eye: the screenshots of her hanging gun (crops in tools/test-results/, 70x85 px
at 1.3 m) are too small to see a slide; the owner may confirm in a playtest.

## Test
`tools/tests/test_female_guard_slide.py` (static on the TEST install's C1_4 + 2 live games; `--stock` = expected FAIL).
The live set-up patches C1_4_BodyGuardGuard.sdl's constructor in a private C1_4 copy to call TrackLinkObj.PullWeapon()
(she normally draws only when alarmed) and places 47 1.3 m in front of her post (193.3, 100, 1657.4).
