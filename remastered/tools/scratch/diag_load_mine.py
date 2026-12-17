"""Copy of the walkthrough worktree's re/headless_runs/diag_load.py (RE session: 47 frozen after loading the C1_4
flyer checkpoint), pointed at this worktree's c47menu.asi (env C47_WALK_ASI overrides)."""
import os, sys, shutil
WT = r"J:\GameDev\C47-wt\walkthrough\tools"; HERE = os.path.join(WT, "re", "headless_runs")
sys.path.insert(0, os.path.join(WT, "re")); sys.path.insert(0, os.path.join(WT, "tests"))
MINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import numpy as np, walk_c1_4 as W, walklib as L
if os.environ.get("FLYER_DIR"): W.OUT = os.environ["FLYER_DIR"]
W.ASI = os.environ.get("C47_WALK_ASI") or os.path.join(os.path.dirname(MINE), "mod", "assets", "plugins", "c47menu.asi"); g, call = W.start_game()
try:
    w = W.Walk(g, call); w.run(2)
    def st(tag):
        h = g.hero(); print(tag, "pos", np.round(w.pos()), "yaw %.1f" % g.hero_yaw(), "flags %#x" % g.p.u32(h + 0x3034), "hand", w.held(), "outfit", w.dress())
    st("fresh  ")
    if os.environ.get("TELE"):
        import test_checkpoint as tc
        dx, dz = (float(v) for v in (os.environ["TELE"] + ",0").split(",")[:2])
        tc.move(g, g.hero(), np.array([-1609.0 + dx, 114.0, 3938.0 + dz])); w.run(2); st("teleported")
        g.hold("forward", 1.0); st("tele W  "); w.look(600); g.hold("forward", 1.0); st("tele turnW"); raise SystemExit
    L.save(w, call)
    for f in L.quicksave_files():
        src = os.path.join(W.OUT, "flyer" + os.path.splitext(f)[1])
        if os.path.exists(src): shutil.copy2(src, f)
    if os.environ.get("SKIP"): print("skip mask", os.environ["SKIP"]); call("c47menu_sv_skip", int(os.environ["SKIP"]))
    L.load(w, call); st("loaded ")
    for e in ("c47menu_sv_level_items", "c47menu_sv_level_orig", "c47menu_sv_items"):
        try: print("  %s = %#x" % (e, call(e)))
        except KeyError: pass
    print("  inventory after the load:", w.inventory())
    vt = g.p.modules()["hitmandlc.dlc"] + g.HERO_VTABLE
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    hs = [int(p) for p in raw[raw != 0] if (lambda q: (lambda: g.p.u32(q) == vt))(int(p))() ] if False else []
    for p in raw[raw != 0]:
        try:
            if g.p.u32(int(p)) == vt: hs.append(int(p))
        except OSError: pass
    print("hero objects:", [hex(h) for h in hs], [np.round(g.obj_pos(h)) for h in hs])
    if os.environ.get("V894"):
        h = g.hero(); r = g.remote.call(g.p.u32(g.p.u32(h) + 0x894), (int(os.environ["V894"]),), this=h); print("vfunc 0x894(%s) ->" % os.environ["V894"], r)
    if os.environ.get("NUDGE"):
        import test_checkpoint as tc
        h = g.hero(); tc.move(g, h, np.array(g.obj_pos(h)) + np.array([0.0, float(os.environ["NUDGE"]), 0.0])); print("nudged up", os.environ["NUDGE"])
    w.run(2); st("+2 s   ")
    g.hold("forward", 1.0); st("W 1 s  ")
    print("after W:", [np.round(g.obj_pos(h)) for h in hs])
    w.look(600); st("turned ")
    g.hold("forward", 1.0); st("W 1 s  ")
    g.press("esc"); w.run(1); g.press("esc"); w.run(1); g.hold("forward", 1.0); st("esc W  ")
    g.shot(os.path.join(MINE, "test-results", "diag_load.png"))
finally:
    g.close()
