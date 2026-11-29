"""Scratch: wire quick_items (features.ini, build_mod's c47menu.ini, README controls, FIXES.md)."""
import os
C47 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")

def sub(rel, old, new, enc="utf-8"):
    p = os.path.join(C47, rel); raw = open(p, "rb").read(); crlf = b"\r\n" in raw
    s = raw.decode(enc).replace("\r\n", "\n")
    assert s.count(old) == 1, (rel, old[:60], s.count(old)); s = s.replace(old, new, 1)
    if crlf: s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode(enc))

sub("mod/features.ini", "first_person = yes\n",
    "first_person = yes\n"
    "; quick item keys: 3 = fibre wire, then knives (press again for the next one), 4 = pistols (silenced first),\n"
    ";   6 = SMGs / rifles / shotguns - the item menu flicks open and takes it, like picking it yourself.\n"
    ";   Keys and item lists in scripts\\c47menu.ini (Quick1..4). Same plugin (scripts\\c47menu.asi)\n"
    "quick_items = yes\n")

sub("tools/build_mod.py",
    'if on("ingame_graphics") or on("laptop_keys") or on("menu_keys") or on("first_person"):',
    'if on("ingame_graphics") or on("laptop_keys") or on("menu_keys") or on("first_person") or on("quick_items"):')
sub("tools/build_mod.py",
    '                        ";   (less forward or drop can show the inside of 47\'s head while he walks).\\n"\n',
    '                        ";   (less forward or drop can show the inside of 47\'s head while he walks).\\n"\n'
    '                        "; QuickItems=1: number keys pick items in a mission (the item menu opens and takes it).\\n"\n'
    '                        ";   QuickNKey = Windows virtual key code (51 = \'3\', 52 = \'4\', 54 = \'6\'; 0 = off), QuickN = item\\n"\n'
    '                        ";   object names in order (\'*\' at the end = any name starting so, \'-\' = never). Pressing the\\n"\n'
    '                        ";   key again takes the next one you carry.\\n"\n')
sub("tools/build_mod.py",
    '                        "ShoulderDrop=40\\nFirstPersonPitch=1\\nPitchSpeed=8\\nPitchMax=50\\n"\n'
    '                        % (on("ingame_graphics"), on("laptop_keys"), on("menu_keys"), on("first_person")))',
    '                        "ShoulderDrop=40\\nFirstPersonPitch=1\\nPitchSpeed=8\\nPitchMax=50\\n"\n'
    '                        "QuickItems=%d\\nQuick1Key=51\\nQuick1=CloseCombatPianoWire,CloseCombat*\\n"\n'
    '                        "Quick2Key=52\\nQuick2=GunBeretta92Silenced,GunHardBaller,-GunSawnOffShotgun,Gun*\\n"\n'
    '                        "Quick3Key=54\\nQuick3=Sub*,Rifle*,GunSawnOffShotgun\\nQuick4Key=0\\nQuick4=\\n"\n'
    '                        % (on("ingame_graphics"), on("laptop_keys"), on("menu_keys"), on("first_person"), on("quick_items")))')
sub("tools/build_mod.py",
    '("menu keys", "menu_keys"), ("first person", "first_person")) if on(k)))',
    '("menu keys", "menu_keys"), ("first person", "first_person"), ("quick items", "quick_items")) if on(k)))')

sub("mod/handmade/README - Remastered and Restored.txt",
    "  Mouse up/down    first person: look up and down (shots follow)\n",
    "  Mouse up/down    first person: look up and down (shots follow)\n"
    "  3 / 4 / 6        in a mission: fibre wire or knife / pistol (silenced first) / SMG, rifle or shotgun;\n"
    "                   press again for the next one you carry (keys and items in scripts\\c47menu.ini)\n", enc="latin-1")

p = os.path.join(C47, "tasks", "FIXES.md"); s = open(p, encoding="utf-8").read()
old = "    hotkeys, mission objectives/HUD prompts via HUD messages,"
assert s.count(old) == 1
s = s.replace(old, "    hotkeys (done, see below), mission objectives/HUD prompts via HUD messages,")
anchor = "- **Nexus release**:"
add = ("  - [x] Quick item keys (done 2026-11-29, switch `quick_items`, c47menu, test `tests/test_quick_items.py`): 3 = fibre\n"
       "    wire then knives, 4 = pistols (silenced first), 6 = SMGs / rifles / shotguns; pressing again takes the next one\n"
       "    carried; ini Quick1..4 / Quick1Key..4 (item object names, '*' prefix match, '-' exclude). How: the item menu\n"
       "    (ZWindows list `InventoryList`, vtable 0xfeb41c8) has no pointer - PageDown/PageUp move a highlight bar\n"
       "    (+0xd4 = row y + 4; writing it only moves the picture), the fire button takes the row; rows are ZBUTTON\n"
       "    children named after the item objects, only owned ones shown (+ InvNothing = holster, InvCancel), and the\n"
       "    first PageDown opens it with the bar on the item in hand; the bar wraps at both ends. The plugin posts\n"
       "    PageDown, reads rows + held item, steps the bar the shorter way (one press per ~50 ms, re-reading the bar\n"
       "    every step, so a dropped press is just retried), then a left click. Nothing of that kind carried = the\n"
       "    menu closes on the item in hand. Gameplay keys are window messages (only system.dll's key query reads\n"
       "    GetAsyncKeyState), checked with RR_NO_KEYTAB=1 too. Item names seen across levels: CloseCombat*/Closecombat*\n"
       "    (wire, knives), Gun* (pistols + GunSawnOffShotgun), Sub*, Rifle* (incl. snipers, blowgun, minigun).\n")
assert s.count(anchor) == 1
s = s.replace(anchor, add + anchor, 1)
open(p, "w", encoding="utf-8").write(s)
print("ok")
