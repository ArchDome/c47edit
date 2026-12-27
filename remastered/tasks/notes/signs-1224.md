# Signs and the restaurant dirt: the owner's picks of 2026-12-24 (branch signs-1224)

## 1. The picks are the default (features.ini: fine_dirt = yes, smooth_signs = yes; both still need hd_textures = yes)
- `smooth_signs` is now a table, one line per texture: SIGNS in tools/c47_tex_options.py. "smooth" = the alternative from the sheet, "original" = the PNG is taken
  out of the build's copy of the pack, so the game's own texture shows. A sign that is not in the table stays as the pack has it (square pixels).
- Alternative: C3_AreaSign_01a (pool women), C3_RoadSign_02 (street name), C3_Sign_01a (EXIT).
- Original: C1_Sign_01 + 01a + 01b + 01c (the restaurant sign is one board of four squares; the sheet showed the first), Calligraphy_01 (banner), Sign_04 (street sign),
  Posters_01, Posters_02 (wall posters), C3_SignNotice_04 (door notice), C3_TrafficSign_03 (lorry, 8 m).
- No answer from the owner: C3_HotelSign_01 (row 6). It stays as it is now, like every sign that was not on the sheet (the other pool / area signs too).
- Watch: Calligraphy_01 is also a curtain in C1_4. Playtest 017 found those curtains see-through, and the pack's file has the fix (tools/c47_tex_fixups.py, solid
  alpha). With the original texture that fix is gone for this one. The owner picked the original from the C1_2 banner; look at C1_4 in the next playtest.
- Found on the way: the packaged installer holds no textures, and make_playtest.py copied the bare pack into a playtest, so the three switches could never reach one.
  build_mod.py and make_playtest.py now both use c47_tex_options.fill().
- Test: tools/tests/test_sign_choices.py (no game; --stock FAILs). test_textures_v2 now tests the pack as the build ships it.

## 2. The white fringe and the "digging" corner pixels
- Cause: `smooth()` in tools/c47_tex_options.py, both of its steps. Lanczos and, much more, the wide unsharp mask overshoot at a hard edge: a line lighter than the paper
  outside a black letter, a darker one inside it, strongest at corners. Traffic sign: 23 % of the edge pixels too light, the worst 1 % by 58 levels or more. The door notice's paper is
  already almost white, so there it is mostly the original's own green / purple edge pixels, which the sharpening made stronger.
- Fix: the result is held between the lowest and highest value the original has in the 3 x 3 texels around each pixel. Fringe 0 % on every sign; the edges stay sharp, the contrast goes back to the original's.
- The three signs the owner picked keep the exact picture he saw (SIGNS "smooth"): the fix makes the street name visibly paler, so that is his call. "clean" in the table = with the fix.
- Checker: `python tools/c47_tex_fringe.py [PACK]` measures every texture of a pack against its original (light areas at least 3 texels wide beside a dark one).
- **The pack that ships does not have this fault.** Its signs are square pixels (measure 0), and its 40 Lanczos textures with hard edges are under 4 %.
  The fault was only in the alternative. Signs it hits there (share of edge pixels too light, before the fix):
  Ship_Sign_01_galley 29, C1_Sign_02 28, C3_TrafficSign_03 23, C3_Sign_06 23, Sign_04 19, Sign_06 18, Sign_08 18, Posters_01 17, Ship_sign_02_Funnel 17, C5_Sign_01 16,
  C4_Poster_01 15, C2_Sign_01b 14, C3_Sign_03a 14, Poster_02a 14, C3_Newspaper_01 12, C5_Sign_02 12, C3_Sign_03 11, C1_Sign_01 11, C2_Poster 11, C3_RoadSign_02 11,
  C3_Sign_04 8, C3_Sign_10 8, C1_Sign_01c 8, C3_HotelSign_01 8; 26 more at 1 to 7.
- Something that looks a bit like it, from Real-ESRGAN itself (it draws rims brighter than the original): 40 of 1397 textures with hard edges are at 8 % or more:
  Checker 46, C2_Metal_05 38, C3_Wall_11c 33, KonsolMarble_01 32, Bar_02 29, C1_Sun_03 26, Dresser_02a 24, Wrhs_Lamp_03 22, Cooking_Device_01b 20,
  C3_Metal_02 17, C0_MAPSymbol_05 17, PA3Pumpgun_Hirez_04 16, C3_Vacuum_02 16, C4_Metal_01 16, C0_MAPSymbol_09 15, C3_Vacuum_01 15, C3_Floor_03 15,
  MicroWave_Owen_01 14, C3_Couch_02 14, Dresser_02 14, Sntrm_rubbercelllamp01 14, C3_Fridge_02c 13, ship_toilet_zinkbottom 13, MetalPole_05 13,
  C2_Asphalt_01a 13, Door_22Strip 12, BathroomWhite_01 12, C5_Syringe_05a 12, Wheel_Dish_Cart_01 11, Stuffed_Owl_base_01 11, jars_10 11, C3_Chair_03b
  11, C4_Couch_01b 10, Hospital-Bed-Frame_01_C 10, jars_02 10, C4_Wall_03h 9, Water_11 9, C4_Couch_01 8, Floor_53a 8, Airvent_01 8.
  No change made to them: the owner has not complained about these, and holding them to the original also dulls them (second sheet). C0_MAPSymbol_05 and _09 (map symbols) gain most.
- Sheets: tools/test-results/owner-1224/round2/fringe_signs_before_after.png and fringe_other_textures_before_after.png.
- run_all sends a worktree to the owner's laptop first (tools/remote.py): use C47_REMOTE=0 when nothing may leave this PC.

## 3. Redraws: DRAWN AND LOOKED AT 2026-12-24, waiting for the owner's pick
`python tools/c47_tex_redraw.py` (about 25 s) writes 19 files to mod/assets/textures_redraw (not in git). Each one was looked at enlarged and small. The game still uses the originals.
To use one: run the tool, set the sign in SIGNS (tools/c47_tex_options.py) to "redraw", "redraw_b" or "redraw_c", and move it in test_sign_choices (which checks that none is on by itself).
Owner sheets, made by tools/scratch/signs-1224/owner_sheets.py, in J:/GameDev/C47/tools/test-results/owner-1224/round2: signs_new_1_restaurant.png, signs_new_2_street_door_traffic.png,
signs_new_3_red_poster.png, signs_new_4_other_posters.png. "Game size" there is the texture shrunk to the sign's proportions in the level (street sign 46 x 160 cm), not a game picture.
Changed after looking: thinner strokes (four characters were clogged), gold lit from the top left (it was upside down), sharp frames, dragons with clean outlines, torn paper and folds,
no half-hidden columns of text, no pale rags round the posters. The "_b" versions of board and banner (traced from the original's pixels) looked frayed and are gone.
Still from the original's pixels, enlarged: background colours and light, the banner's dragons and torn edge, the soot round the posters.

Readings. Method: by eye, then every one of the 5401 common traditional characters drawn at the original's size and compared (tools/scratch/signs-1224).
- C1_Sign_01, a, b, c: 王 福 飯 店. Sure, all four readable. "Wong Fook Restaurant" (飯店 is also "hotel").
- Calligraphy_01: 瑞景瓊樓開錦繡. Sure, all seven readable. About: "auspicious view, the jade tower opens on splendour".
- Calligraphy_02a (curtain, not on the owner's sheet): 動靜叶清音知水仁山隨所會. Nearly sure; 知 may be 智 (the foot is unclear). About: "movement and rest sound in clear harmony; water for
  the wise, hills for the kind, each finds what suits".
- Sign_08 (C1_1): read right to left 健康皮膚專科 "healthy skin, specialist clinic". 皮 膚 專 科 sure (膚 and 皮 came first of 5401, 科 2nd, 專 7th); 健 康 likely, from the meaning.
- Sign_06 (C1_1): 痔瘺 "piles and fistulas", a clinic. 痔 likely (1st of 5401); 瘺 fairly likely (3rd to 8th; others 慮, 虞). A second reading for the lower one: 瘡 or 漏, both match badly.
- Sign_07 (C1_1, neon): 2nd 中 and 3rd 國 by eye ("China"), the 4th maybe 賓 or 宮, the 1st and 5th can't be read. Not redrawn.
- Sign_04 (the street sign): JAPANESE, 綾瀬幼稚園通り商店会 "Ayase Kindergarten Street, shopkeepers' association", so probably from a photo of a street in Japan. Seen only once the texture was stretched as in the
  level (each texel 1.74 times as tall as wide); the earlier test knew Chinese characters only. Whole phrase 0.60 against at most 0.45 for 150 random ones with り in the same place (three fonts alike); the two Chinese
  inventions 0.23 to 0.30. Alone, of 2972 characters: 綾 1st, 瀬 2nd, 稚 10th, 通 12th, but 幼 37th and 園 far down. So 綾瀬 and 通り商店会 nearly sure, 幼稚園 fits by eye and by meaning only (other fillings score the same).
  Versions: (a) those words; (b) 跌打醫館專治筋骨痛症 "bonesetter's clinic, treats muscle and bone pain"; (c) 永興堂參茸海味藥材行 "Wing Hing Tong, ginseng, antler, dried seafood and herbs". b and c are inventions.
- Posters_01, paper strip: only the top left 中 is likely; the rest (5 pixels a character) can't be read. Red sheet with the white design: no character fits (dozens tie at 0.7 to 0.8); by eye 福 is closest.
  Read the strip's right column first. All inventions:
  a: design 福 "good fortune" with 恭賀新禧 "Happy New Year"; strip 專治跌打損傷 中醫骨科診所 "treats sprains and injuries, Chinese bone clinic".
  b: design the bauhinia, Hong Kong's flower, and 1997; strip 慶祝香港回歸 中西區街坊會 "celebrate Hong Kong's return, Central and Western district neighbours' association".
  c: design a leaping carp over waves (lucky picture); strip 恭祝各界同胞 中秋佳節快樂 "wishing everyone a happy Mid-Autumn Festival".
- Posters_02: the white and the yellow sheet are the notice of C1_Sign_03 made small (red frame, heading, fields, black WARNING bar): likely. Its two fields show names there; here "restricted material" and
  "case no. 47", made up. The violet sheet can't be read, inventions: a 招租啟事 "room to let" (本樓吉屋出租 交通十分方便 有意請洽樓下: vacant flat in this building, good transport, ask downstairs),
  b 街坊通告 "neighbourhood notice" (本月初八日晚 本街酬神演戲 敬請街坊參加: evening of the 8th, opera for the gods in this street, all welcome),
  c 招聘工人 "workers wanted" (誠聘男女工人 無須工作經驗 薪金福利面議: men and women, no experience needed, pay by agreement).
- C3_SignNotice_04 (English) and C3_TrafficSign_03 (no lorries over 8 m long): sure.
Fonts: TW-Kai 98.1 (CNS11643, Fonts_Kai.zip from cns11643.gov.tw, OFL 1.1 or the Taiwan open data licence), now in J:/GameDev/C47/source-art/fonts (not in git). The rest are Windows fonts:
YaHei Bold, Yu Gothic Bold, Arial, Bahnschrift. Windows here has no brush font for traditional characters.

Next: (1) the owner picks. (2) set SIGNS, then shots in the game with tools/c47_tex_spots.py from the same cameras: C1_2 (restaurant sign, banner, street sign, posters), C3_1 (notice, traffic sign), with
C47_ALONE=0 C47_REMOTE=0. (3) Not on any sheet yet: the curtain Calligraphy_02a and the clinic signs Sign_06 and Sign_08 (C1_1); redrawn too, but Sign_08's rails and board edges are still soft.
Weak: the violet sheet (dense dark print where the original has sparse marks) and the carp (looks more like a modern print than the original's rough shape).
