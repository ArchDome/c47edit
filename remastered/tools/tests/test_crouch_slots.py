"""Automated headless test: crouching swaps the engine's measured slot data too ([Menu] CrouchSlotData=1, c47menu
crouch.rs measure_slots; tasks/notes/re-animation.md "Why the crouch walk's leg breaks").

A movement slot of 47 is 0xa4 bytes: the clip handle (= the clip record) at +0, then data hero vfunc 0x80c measures
from that clip at set-up (root motion copied to slot +0x28..+0x30 from record +0x70, foot data after it). With
CrouchSlotData=0 the crouch handle sits over the SNEAK clip's measurements: slot +0x28 still holds Sneak_Forward's
root motion (z -105.7) under RR_Crouch_Forward (z -68.8).

C1_2 with the crouch clips (tools/anm_crouch_port.py, cached like test_crouch), own c47menu.ini:
  1. CrouchSlotData=1: hold Ctrl -> plugin bit 17 (slots measured); sneak-forward slot +0x28 = RR_Crouch_Forward's
     record root motion (+0x70) and NOT Sneak_Forward's; walk 3 s crouched, screenshots every 0.2 s
     (test-results/crouch_slots_NN.png - look at the right leg as it swings forward); release -> all 6 measured
     slots byte-identical to before the press.
  2. CrouchSlotData=0 (as before): hold Ctrl -> slot +0x28 still Sneak_Forward's (shows the stale data).
Needs the owner's Contracts install (SKIP without). `--stock` = main's c47menu.asi: step 1 must FAIL.
exit 0 = pass"""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_crouch as tcr

RUN_ALONE = False     # lockstep, own plugin folder and level copy, keys posted to its own window, nothing shared (12-24)
MUTATE = [("ini", "c47menu", "Menu", "CrouchSlotData", "0")]
ASI = os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi")
STOCK_ASI = r"J:\GameDev\C47\mod\assets\plugins\c47menu.asi"
OUT = os.path.join(TOOLS, "test-results")
MEASURED = [0x2711, 0x27b5, 0x2859, 0x28fd, 0x20a9, 0x214d]   # vfunc 0x808 measures these (flag 1); not +0x1001


def run(level_rel, slot_data, stock, shots):
    plug = os.path.join(OUT, "crouch_slots_plugin_%d" % slot_data)
    os.makedirs(plug, exist_ok=True)
    asi = os.path.join(plug, "c47menu.asi")
    shutil.copy2(STOCK_ASI if stock else ASI, asi)
    with open(os.path.join(plug, "c47menu.ini"), "w") as f:
        f.write("[Menu]\nCrouchKey=17\nCrouchSlotData=%d\n" % slot_data)
    g = headless.Game(level_rel, lock=True, cmds=["god 1", "invisible 1"], plugins=[asi])
    r = {}
    try:
        g.advance(2); g.press("esc"); g.advance(1); h = g.hero()
        rm = lambda rec: struct.unpack("<3f", g.p.read(rec + 0x70, 12))
        before = {o: g.p.read(h + o, 0xa4) for o in MEASURED}
        r["sneak_rm"] = rm(struct.unpack("<I", before[0x2711][:4])[0])
        g.key_down("ctrl"); g.step(3)
        held = g.p.read(h + 0x2711, 0xa4)
        r["handle"] = g.p.cstr(struct.unpack("<I", held[:4])[0], 30)
        r["crouch_rm"] = rm(struct.unpack("<I", held[:4])[0])
        r["slot_rm"] = struct.unpack("<3f", held[0x28:0x34])
        if shots:
            g.key_down("forward")
            for i in range(15):
                g.advance(0.2); g.shot(os.path.join(OUT, "crouch_slots_%02d.png" % i))
            g.key_up("forward")
        g.key_up("ctrl"); g.step(3)
        r["restored"] = all(g.p.read(h + o, 0xa4) == before[o] for o in MEASURED)
        r["dbg"] = g.plugin_call(asi, "c47menu_crouch")
    finally:
        g.close()
    return r


def close(a, b): return max(abs(x - y) for x, y in zip(a, b)) < 0.05


def main():
    stock = "--stock" in sys.argv
    if not os.path.exists(tcr.CONTRACTS):
        print("SKIP: no Hitman: Contracts install (%s)" % tcr.CONTRACTS); sys.exit(0)
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
    _, rel = headless.cached_level("C1_HongKong", tcr.build, key=("crouch", 1),
                                   depends=[src, os.path.join(TOOLS, "anm_crouch_port.py")])
    rel = rel.replace("\\", "/")
    a = run(rel, 1, stock, shots=True)
    b = run(rel, 0, stock, shots=False)
    print("CrouchSlotData=1: %r" % a); print("CrouchSlotData=0: %r" % b)
    checks = {
        "crouch clip in the sneak-forward slot": a["handle"] == "RR_Crouch_Forward",
        "slots measured (plugin bit 17)": bool(a["dbg"] & (1 << 17)),
        "slot root motion = the crouch clip's": close(a["slot_rm"], a["crouch_rm"]) and not close(a["slot_rm"], a["sneak_rm"]),
        "released: measured slots byte-identical": a["restored"],
        "CrouchSlotData=0: sneak data stays (stale)": close(b["slot_rm"], b["sneak_rm"]) and b["restored"],
    }
    for k, v in checks.items(): print("%-46s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values())
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
