"""Shared set-up for the fibre-wire tests (not a test itself): the real fibre-wire kill in a private C1_4 copy.

47 starts right behind the Red Dragon guard at the top of the HQ stairs, facing the same way (place_behind). In game:
"giveall", to_wire picks the Fibre wire from the item menu, then the fire button is held, then released (the kill
finishes ~5 s later with the strangle animation).
add_check: TEST-ONLY drag set-up for the tests that need 47 dragging a body (test_garrote_camera, test_disguise_drag,
test_sprint_modifier). The victim's being.sdl sends "DragdeadBody" after the strangle (the engine's character message
handler, message slot +0x971 -> Drag(body), vtable slot +0x934 - what the action key on a body does), prints
"RRDRAG <ref>", and 1 s later "RRDRAGGING <0|1>" = TrackLinkObj.IsDraggingBody(iRefHitman). This was the dropped
garrote_drag feature (owner 2026-12-20: no auto-drag for players); here it is only a quick way to get a drag.
Used by: test_garrote_camera, test_garrote_full, test_disguise_drag, test_sprint_modifier, test_fp_wire_view,
nexus_shots.py.
"""
import os, re, shutil, struct, sys, zipfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import testcopy, c47spk as S

DONOR = "RedDragonMemberTriadHQStairsUp"
WIRE_INDEX = 14          # (old) PageDown presses to the wire in C1_4's giveall menu - since daf41e6 (M16 / Persuader / sword rows) use to_wire
CHECK = """
			sleep(1.0);
			if (TrackLinkObj.IsDraggingBody(iRefHitman)) { System.print("RRDRAGGING 1"); } else { System.print("RRDRAGGING 0"); }"""
MEMBER = "\tint\t\t iRRStrangled;\t// test-only: killed by strangulation -> 47 drags the body at once\n"

def to_wire(g, most=40):
    """PageDown until the item menu's highlight is on the fibre wire (rows differ per build: inventory_rows adds some)."""
    import types, walklib
    w = types.SimpleNamespace(g=g); seen = []
    for _ in range(most):
        g.press("pagedown"); g.step(3)
        try: bar = walklib.Walk.item_bar(w) or ""
        except Exception: continue
        if walklib.same_item(bar, "PianoWire"): return
        if bar not in seen: seen.append(bar)
    raise RuntimeError("fibre wire not in the item menu (it showed %s)" % seen)

def place_behind(path, behind, flip, keep=True):
    lv = S.Level(path); W = testcopy.world_positions(lv)
    d = [o for o in lv.objects if o.name == DONOR and o.path == ["Characters"]][0]
    m = W[d.id]; fwd = m[2, :3] * (-1 if flip else 1)
    pos = m[3, :3] - fwd * behind + np.array([0, 5.0, 0])
    testcopy.place_hero(path, pos)
    lv = S.Level(path)
    hero = [o for o in lv.objects if o.name == "Hero" and o.path == ["Characters"]][0]
    heads = bytearray(lv.phea.maindata)
    struct.pack_into("<I", heads, hero.hoff + 12, lv.header(d.hoff)[3])        # same facing as the guard
    lv.phea.maindata = bytes(heads); lv.dirty.add(lv.objects[0])
    tmp = path + ".t.zip"; lv.save(tmp); shutil.move(tmp, path)
    if keep: keep_at_post(path)                   # keep=False: his round stays (test_garrote_round)
    return pos

ROUND = re.compile(r'(if \(szNameThis\.contains\("HQStairsUp"\)\) \{\s*iRRWay = )(\d+);')
def keep_at_post(path):
    """mansion_patrols (rr_mansion_patrols.py) sends this guard on a round 10 s into every 80 s: he had left the spot
    47 is put behind before the wire was out (trial 12-26: no strangle in garrote_full / garrote_action / disguise_drag).
    His round is switched off in the copy (iRRWay 0 = the stock routine: he stands at his post). No-op without the round.
    Returns True if it was switched off."""
    z = zipfile.ZipFile(path)
    names = [n for n in z.namelist() if n.replace("\\", "/").lower().endswith("c1_4_triadleaderguard.sdl")]
    text = z.read(names[0]).decode("latin-1") if names else ""; z.close()
    new, k = ROUND.subn(lambda m: m.group(1) + "0;", text)
    if not k: return False
    testcopy.make(path, path, drop=("",), scripts={names[0]: new.encode("latin-1")})
    return True

def drag_being(text):
    """being.sdl (base script of every character): Strangulated() notes the strangle; Dead() then sends DragdeadBody."""
    nl = "\r\n" if "\r\n" in text else "\n"
    m = re.search(r"\n\tint\s+iDead;[^\n]*\n", text); assert m, "iDead member"
    text = text[:m.end()] + MEMBER.replace("\n", nl) + text[m.end():]
    m = re.search(r'\n([ \t]*)system\.print\("strangulate end " # iPlayAnimId\);', text); assert m, "strangulate end"
    text = text[:m.end()] + nl + m.group(1) + "iRRStrangled = 1;" + text[m.end():]
    text, k = re.subn(r'(\n([ \t]*)iDead\s*=\s*0;)', lambda m: m.group(1) + nl + m.group(2) + "iRRStrangled = 0;", text)
    assert k >= 1, "iDead reset"
    m = re.search(r'\n([ \t]*)GeomObj\.SendCommand_i\(iRefHitman,\s*"ActorDeadRef",\s*tmp\);', text); assert m, "ActorDeadRef"
    ind = nl + m.group(1)
    add = (ind + "if (iRRStrangled == 1) {" + ind + "\tSystem.print(\"RRDRAG \" # tmp);" + ind +
           "\tGeomObj.SendCommand_i(iRefHitman, \"DragdeadBody\", tmp);" + ind + "}")
    return text[:m.end()] + add + text[m.end():]

def add_check(path):
    """Test-only: the strangled body goes into 47's hands, and 1 s later print whether 47 is dragging."""
    z = zipfile.ZipFile(path)
    being = [n for n in z.namelist() if n.replace("\\", "/").lower().endswith("std/being.sdl")][0]
    b = z.read(being).decode("latin-1"); z.close()
    b = drag_being(b)
    nl = "\r\n" if "\r\n" in b else "\n"
    m = re.search(r'GeomObj\.SendCommand_i\(iRefHitman, "DragdeadBody", tmp\);', b); assert m, "drag set-up missing"
    b = b[:m.end()] + CHECK.replace("\n", nl) + b[m.end():]
    testcopy.make(path, path, drop=("",), scripts={being: b.encode("latin-1")})
