"""Scratch: wire FastForward (features.ini switch fast_forward, c47menu.ini keys, README, checklist, FIXES, soak)."""
import os
C47 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")

def sub(rel, old, new, enc="utf-8"):
    p = os.path.join(C47, rel); raw = open(p, "rb").read(); crlf = b"\r\n" in raw
    s = raw.decode(enc).replace("\r\n", "\n")
    assert s.count(old) == 1, (rel, old[:60], s.count(old)); s = s.replace(old, new, 1)
    if crlf: s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode(enc))

sub("mod/features.ini", "quick_items = yes\n",
    "quick_items = yes\n"
    "; fast forward (Phantom Pain's cigar): hold T in a mission and time runs 4x faster - waiting for a patrol, a target\n"
    ";   to move. Key and speed in scripts\\c47menu.ini (FastForwardKey, FastForwardSpeed). Same plugin (scripts\\c47menu.asi)\n"
    "fast_forward = yes\n")
sub("tools/build_mod.py",
    'if on("ingame_graphics") or on("laptop_keys") or on("menu_keys") or on("first_person") or on("quick_items"):',
    'if on("ingame_graphics") or on("laptop_keys") or on("menu_keys") or on("first_person") or on("quick_items") or on("fast_forward"):')
sub("tools/build_mod.py",
    '                        ";   items in a mission and takes the one you stop on 0.7 s after the last notch.\\n"\n',
    '                        ";   items in a mission and takes the one you stop on 0.7 s after the last notch.\\n"\n'
    '                        "; FastForwardKey: hold it in a mission and time runs FastForwardSpeed times faster (Windows\\n"\n'
    '                        ";   virtual key code, 84 = T; 0 = off; speed 2-8).\\n"\n')
sub("tools/build_mod.py",
    '"Quick3Key=54\\nQuick3=Sub*,Rifle*,GunSawnOffShotgun\\nQuick4Key=0\\nQuick4=\\nWheelItems=1\\n"\n'
    '                        % (on("ingame_graphics"), on("laptop_keys"), on("menu_keys"), on("first_person"), on("quick_items")))',
    '"Quick3Key=54\\nQuick3=Sub*,Rifle*,GunSawnOffShotgun\\nQuick4Key=0\\nQuick4=\\nWheelItems=1\\n"\n'
    '                        "FastForwardKey=%d\\nFastForwardSpeed=4\\n"\n'
    '                        % (on("ingame_graphics"), on("laptop_keys"), on("menu_keys"), on("first_person"), on("quick_items"),\n'
    '                           84 if on("fast_forward") else 0))')
sub("tools/build_mod.py",
    '("first person", "first_person"), ("quick items", "quick_items")) if on(k)))',
    '("first person", "first_person"), ("quick items", "quick_items"), ("fast forward", "fast_forward")) if on(k)))')
sub("mod/handmade/README - Remastered and Restored.txt",
    "  Mouse wheel      in a mission: step through your items; the one you stop on is taken after a moment\n",
    "  Mouse wheel      in a mission: step through your items; the one you stop on is taken after a moment\n"
    "  T (hold)         in a mission: fast forward - time runs 4x faster while held\n", enc="latin-1")
sub("mod/handmade/README - Remastered and Restored.txt",
    "  steps through all your items the same way. Same plugin.\n",
    "  steps through all your items the same way. Same plugin.\n"
    "- Fast forward (like Phantom Pain's cigar): hold T and time runs 4x faster - for waiting out a patrol.\n", enc="latin-1")
sub("tasks/PLAYTEST CHECKLIST.txt",
    "   - Mouse wheel: steps through all your items; stop and the highlighted one is taken after ~0.7 s.\n",
    "   - Mouse wheel: steps through all your items; stop and the highlighted one is taken after ~0.7 s.\n"
    "   - Hold T: time runs 4x faster (your \"Phantom Pain cigar\" idea); release for normal speed.\n")
p = os.path.join(C47, "tasks", "FIXES.md"); s = open(p, encoding="utf-8").read()
anchor = "### Customisation\n"
add = ("### From your Levels.xlsx (checked 2026-11-29; items not listed above)\n"
       "- [x] \"Phantom Pain like cigar to fast forward time\" -> hold T (switch `fast_forward`, c47menu FastForward: the\n"
       "      engine's time-step scale ZSysInterface +0x398d = 4.0 while held; back to 1.0 on release, focus loss, a menu,\n"
       "      the laptop or the console; test `tests/test_fast_forward.py`: 4.0x held, 1x released, no effect in the console).\n"
       "- [x] \"New binds? number key to equip weapon\" -> quick item keys 3/4/6 + mouse wheel (switch `quick_items`).\n"
       "- [x] \"Flyer still has default crosshairs\" -> item crosshair (small crosshair for held items).\n"
       "- [x] \"typo his planes crash (a) few days ago\" -> C4_1 briefing typo fixed. \"give Tzun a deagle\" -> done.\n"
       "- [ ] Not started yet: first-shot accuracy script; lower C1_1 rooftop railings; Diana explaining rules (C1_1);\n"
       "      C1_2 bulletproof vest / kitchen side entrance / crane sniping; C1_3 toilet key droppable, disappearing\n"
       "      knife, shutter shadows; C1_4 derringer audio, Agent Smith run + skippable breakout, skippable Lei Ling\n"
       "      cutscenes, safe location, leave in the car, wider sea, guard tower walls; suit-only routes; C4_1 suit\n"
       "      illegal / tribesmen vs officers / suit map marker / idol / chief textures / tree aliasing; C4_2 jaguar;\n"
       "      economy rework; Oyabun knife grip; more F1 camera angles; more disguises; cut pre-mission briefing;\n"
       "      C0_1 agility intro, crates, \"holding Ctrl for dual wielding\" message.\n")
assert s.count(anchor) == 1
s = s.replace(anchor, add + anchor, 1); open(p, "w", encoding="utf-8").write(s)
p = os.path.join(C47, "tools", "re", "soak.py"); s = open(p, encoding="utf-8").read()
old = '''        names = list(actions); weights = [6, 3, 2, 5, 2, 3, 3, 1, 1, 1, 1, 2]'''
assert s.count(old) == 1
s = s.replace(old, '''            "fastfwd": lambda: (g.key_down("t"), g.advance(rnd.uniform(0.5, 2.0)), g.key_up("t"), g.step(2)),
        }
        actions.pop("__end__", None)
        names = list(actions); weights = [6, 3, 2, 5, 2, 3, 3, 1, 1, 1, 1, 2, 1]''')
s = s.replace('''                               for _ in range(rnd.randint(1, 4))], pause(1.2)),
        }''', '''                               for _ in range(rnd.randint(1, 4))], pause(1.2)),''')
s = s.replace("import headless\n", "import headless\nheadless.Game.KEYS[\"t\"] = (0x54, 0x14)\n", 1)
open(p, "w", encoding="utf-8").write(s)
print("ok")
