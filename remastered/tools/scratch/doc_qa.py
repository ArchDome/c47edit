"""Scratch: FIXES.md notes - quick items in all levels; crouch side-view attempt; enforcer generalisation question."""
import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tasks", "FIXES.md")
s = open(p, encoding="utf-8").read()
old = "    (wire, knives), Gun* (pistols + GunSawnOffShotgun), Sub*, Rifle* (incl. snipers, blowgun, minigun).\n"
assert s.count(old) == 1
s = s.replace(old, old +
    "    All 13 levels checked (`scratch/quick_all_levels.py`, giveall, 3 3 4 4 6 6): right category every time, menu\n"
    "    closed; C5_1 has no wire/knife (its close-up tools are `Stun` and `PoisonInjection` - not in slot 1 yet).\n"
    "    HitmanDlc loads at another base in C2_1 / C5_1: the plugin relocates its vtables (tests must too).\n")
old = "    bone height to see what that slot really drives.\n"
assert s.count(old) == 1
s = s.replace(old, old +
    "    Side view tried 2026-11-29 (`scratch/crouch_side.py`: turn 47 by writing his rotation at +0x8c4, screenshot a\n"
    "    frame later): no visible turn - the renderer uses the interpolated copy (written by +a2a02), so that needs\n"
    "    both copies or the debug free camera. Renamed slot still shows no pose change from behind. Parked.\n")
old = "  - Other WoA features, roughly easiest first:"
assert s.count(old) == 1
s = s.replace(old,
    "  - [ ] Enforcers in every level? (question for you) Guard.sdl already knows each guard's own outfit\n"
    "    (`sGuardDress = GetSuit(iRefThis)`), so \"guards in the same outfit as your disguise get suspicious within 4 m\n"
    "    after ~5 s\" is a small generic patch. But in C47 you walk among same-outfit guards for long stretches (C2\n"
    "    sailors, C4 soldiers, C5 SWAT), so this would make those levels much harder - WoA only lets a few named\n"
    "    enforcer roles see through. Your call: all same-outfit guards / only officers (per level list) / leave as is.\n"
    + old)
open(p, "w", encoding="utf-8").write(s)
print("ok")
