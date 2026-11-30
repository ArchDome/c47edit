import os
C47 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
def sub(rel, old, new, enc="utf-8"):
    p = os.path.join(C47, rel); raw = open(p, "rb").read(); crlf = b"\r\n" in raw
    s = raw.decode(enc).replace("\r\n", "\n")
    assert s.count(old) == 1, (rel, old[:60], s.count(old)); s = s.replace(old, new, 1)
    if crlf: s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode(enc))
sub("mod/features.ini", "fast_forward = yes\n",
    "fast_forward = yes\n"
    "; first-shot accuracy (modern Hitman): a shot taken after a short pause (0.8 s) goes exactly where you aim; quick\n"
    ";   follow-up shots get the weapon's normal spread. 47 only - guards shoot as before. Same plugin (scripts\c47menu.asi)\n"
    "first_shot_accuracy = yes\n")
sub("tools/build_mod.py",
    'or on("quick_items") or on("fast_forward"):',
    'or on("quick_items") or on("fast_forward") or on("first_shot_accuracy"):')
sub("tools/build_mod.py",
    '                        ";   virtual key code, 84 = T; 0 = off; speed 2-8).\n"\n',
    '                        ";   virtual key code, 84 = T; 0 = off; speed 2-8).\n"\n'
    '                        "; FirstShotAccurate=1: 47\'s first shot after FirstShotPauseMs (ms) without firing has no spread.\n"\n')
sub("tools/build_mod.py",
    '                        "FastForwardKey=%d\nFastForwardSpeed=4\n"\n',
    '                        "FastForwardKey=%d\nFastForwardSpeed=4\nFirstShotAccurate=%d\nFirstShotPauseMs=800\n"\n')
sub("tools/build_mod.py",
    '                           84 if on("fast_forward") else 0))',
    '                           84 if on("fast_forward") else 0, on("first_shot_accuracy")))')
sub("mod/handmade/README - Remastered and Restored.txt",
    "- Fast forward (like Phantom Pain's cigar): hold T and time runs 4x faster - for waiting out a patrol.\n",
    "- Fast forward (like Phantom Pain's cigar): hold T and time runs 4x faster - for waiting out a patrol.\n"
    "- First-shot accuracy (modern Hitman): a shot taken after a short pause goes exactly where you aim; quick\n"
    "  follow-up shots spread as before. Guards are unchanged.\n", enc="latin-1")
sub("tasks/PLAYTEST CHECKLIST.txt",
    "   - Hold T: time runs 4x faster (your \"Phantom Pain cigar\" idea); release for normal speed.\n",
    "   - Hold T: time runs 4x faster (your \"Phantom Pain cigar\" idea); release for normal speed.\n"
    "   - First-shot accuracy: pause a moment, then shoot - it hits exactly the crosshair; rapid shots still spread.\n")
p = os.path.join(C47, "tasks", "FIXES.md"); s = open(p, encoding="utf-8").read()
old = "- [x] \"New binds? number key to equip weapon\""
add = ("- [x] \"Make a first shot increased accuracy script\" -> switch `first_shot_accuracy` (c47menu FirstShotAccurate, test\n"
       "      `tests/test_first_shot.py`): the shot code holds the weapon's spread in st0 at HitmanDlc 0xfdb07fc with ebx = the\n"
       "      held Item and [Item+0x48] = its holder; a hook zeroes the spread when the holder is 47 and his previous shot is\n"
       "      >= 0.8 s of game time ago. Measured (silenced Silverballer, first person, shots 1.5 s apart): shots 2-5 within\n"
       "      0.02-0.06 deg of each other (the view's own drift) vs 0.27-0.6 deg with spread. NPC shots untouched.\n")
assert s.count(old) == 1
s = s.replace(old, add + old, 1); open(p, "w", encoding="utf-8").write(s)
sub("tasks/FIXES.md", "- [ ] Not started yet: first-shot accuracy script; lower C1_1 rooftop railings;",
    "- [ ] Not started yet: lower C1_1 rooftop railings;")
print("ok")
