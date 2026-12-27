"""Automated headless test: the fibre-wire strangle plays through to its end (c47turn Garrote section, c47turn.ini
[Garrote] PlayThrough=1; playtest 004: "mid-strangle you could pick up the victim's pistol and skip the rest").

The real kill of test_garrote_camera (C1_4 stairs guard, wire from the item menu, fire held and released), but in the
PLAYER's set-up: no drag in the level copy (test_garrote_camera adds garrote_setup's test-only drag, and the drag
starting at once hid this). The wire plays 47's clip "Carrot" (145 frames at 25 fps = 5.8 s); stock, the strangle bit
(hero+0x3034 0x8000000) is cleared at clip frame 100 (end callback registered at 0xfde8198), and the last 1.8 s play
with 47 free.
A  no input: the bit lasts (stock ~120 game frames, fixed ~172 = the clip's end), and 47's current animation
   ([[hero+0x1f6]+0x28]+0x7c -> name at +0x7c) stays "Carrot" that long.
B  action key at frame 130 (in the stock tail; the AK the victim dropped lies at 47's feet): stock the action replaces
   Carrot at once; fixed Carrot still plays to frame >= 165 and the action is refused (c47turn counters).
C  forward held from frame 100: stock 47 walks off ~frame 120, fixed not before ~170.
Pass = in A, B and C Carrot plays >= 165 frames and 47 doesn't move before frame 165, the bit lasts >= 165 frames in A,
and the end frame the plugin uses is ~143. --stock: without c47turn (expected FAIL).   exit 0 = pass
"""
import os, struct, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
MUTATE = [("ini", "c47turn", "Garrote", "PlayThrough", "0")]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = "timing"  # lockstep frame counts like the other garrote tests
os.environ["C47_CRASHLOG"] = "0"   # c47turn's counters stay 0 with the crash catcher attached (HEADLESS.md)
import test_garrote_camera as C
import garrote_setup as T
from pe_util import Bin

STRANGLE = 0x8000000

def level():
    """C1_4 copy with 47 behind the stairs guard, NO drag set-up (as players get it)."""
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    def build(p):
        shutil.copy2(src, p); T.place_behind(p, 60.0, True)
    path, rel = headless.cached_level("C1_HongKong", build, key=("garrote_nodrag", 60.0, True),
        depends=[src, os.path.abspath(T.__file__), os.path.join(TOOLS, "re", "testcopy.py"), os.path.join(TOOLS, "c47spk.py")])
    return path, rel.replace("\\", "/")

def anim_name(g, hero):
    a = g.p.u32(g.p.u32(hero + 0x1f6) + 0x28)
    if not a or not g.p.read(a + 0x88, 1)[0]: return ""
    return g.p.read(g.p.u32(a + 0x7c) + 0x7c, 40).split(b"\0")[0].decode("latin-1")

def export(g, name, n):
    b = Bin(C.plugins(False)[0]); exp = b.exports[name] - b.base
    return struct.unpack("<%dI" % n, g.p.read(g.p.modules()["c47turn.asi"] + exp, 4 * n))

def run(stock, what):
    rec = {"anim": [], "pos": [], "bit": [], "end": None, "cnt": None}
    def f(g, fr, state):
        hero = g.hero()
        if what == "action" and fr == 130: g.key_down("action")
        if what == "action" and fr == 135: g.key_up("action")
        if what == "walk" and fr == 100: g.key_down("forward")
        if what == "walk" and fr > 100 and fr % 3 == 0:
            headless.u32.PostMessageW(g.hwnd, 0x0100, 0x57, 1 | (0x11 << 16) | (1 << 30))
        rec["anim"].append(anim_name(g, hero)); rec["pos"].append(g.obj_pos(hero)); rec["bit"].append(bool(state() & STRANGLE))
        if fr == 1 and not stock: rec["end"] = [struct.unpack("<f", struct.pack("<I", v))[0] for v in export(g, "c47turn_garrote_end", 4)[1:]]
        if fr == 230:
            if what == "walk": g.key_up("forward")
            if not stock: d = export(g, "c47turn_garrote", 7); rec["cnt"] = (d[2], d[6])
    saved = C.level; C.level = level
    try: start, s, lines = C.strangle(stock, f, frames=240)
    finally: C.level = saved
    carrot = 0
    for a in rec["anim"]:
        if a != "Carrot": break
        carrot += 1
    p0 = rec["pos"][0]; moved = next((i for i, p in enumerate(rec["pos"]) if abs(p[0] - p0[0]) + abs(p[2] - p0[2]) > 30), None)
    after = sorted({a for a in rec["anim"][carrot:carrot + 30] if a})
    return {"start": start, "carrot": carrot, "bit": sum(rec["bit"]), "moved": moved, "after": after,
            "end": rec["end"], "cnt": rec["cnt"]}

def main():
    stock = "--stock" in sys.argv
    res = {w: run(stock, w) for w in ("none", "action", "walk")}
    for w, r in res.items():
        print("%-6s: strangle started %s frames after the release; Carrot played %d frames, strangle bit %d frames, "
              "47 moved >30 cm at frame %s; then %s" % (w, r["start"], r["carrot"], r["bit"], r["moved"], r["after"]))
    print("end frames used (Carrot, Carrot_Dummy, Poison): %s; counters (actions dropped, pickups refused): %s" % (
        res["none"]["end"], res["action"]["cnt"]))
    ok = all(r["carrot"] >= 165 and (r["moved"] is None or r["moved"] >= 165) for r in res.values())
    ok = ok and res["none"]["bit"] >= 165
    ok = ok and (stock or abs(res["none"]["end"][0] - 143.0) < 0.5)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
