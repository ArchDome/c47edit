"""Automated headless test: the "go bananas" cheat (c47menu cheats.rs; features `cheats` + `banana_cheat`, default off;
owner idea 2026-12-12, tasks/FIXES.md "BANANA CHEAT").

C1_2 with tools/rr_banana.py applied (a hidden RR_Banana item group carrying mod/assets/models/Banana.glb) in place of
the TEST build's C1_HongKong/C1_2.zip for the run (backed up, put back after; a straight level load has no mission
laptop, so the real menu route: test_checkpoint.to_mission); own c47menu.ini [Cheats] Enabled=1.
  1. giveall (screenshot test-results/banana/banana_before.png; the shots show no gun in hand - the banana in
     47's hand was checked by eye in scratch/banana_swap.py runs).
  2. Esc (mission laptop), type "go bananas", Esc: every Beretta92 mesh object now has the banana's 7 mesh fields,
     the slide parts have 0 vertices, the GunBeretta92 Items template has DamageMul 0 (screenshot banana_on.png).
  3. typed again: all of it is back as it was (banana_off.png).
"""
import ctypes, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_checkpoint as tc
import test_cheats as tch
MUTATE = [("feature_off", "cheats")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True    # it swaps C1_2.zip in the SHARED test install: no other game may load C1_2 meanwhile

RUN_ALONE = True
OUT = os.path.join(TOOLS, "test-results", "banana")
FIELDS = (0x5c, 0x60, 0x64, 0x68, 0x74, 0x78, 0x88)

def objects(g):
    raw = g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4)
    objs = {}
    for (p,) in struct.iter_unpack("<I", raw):
        if p in (0, 0xffffffff): continue
        try:
            nm = g.p.read(g.p.u32(p + 0x34), 40).split(b"\0")[0]
            par = g.p.read(g.p.u32(g.p.u32(p + 0x44) + 0x34), 16).split(b"\0")[0]
        except OSError: continue
        objs.setdefault(nm, []).append((p, par))
    return objs

def state(g, objs):
    fld = lambda p, offs: tuple(g.p.u32(p + o) for o in offs)
    ban = [p for p, par in objs[b"Beretta92"] if par.startswith(b"RR_Banana")][0]
    mesh = [fld(p, FIELDS) for p, par in objs[b"Beretta92"] + objs.get(b"Beretta92Silenced", []) if p != ban]
    slide = [fld(p, (0x5c, 0x74)) for p, par in objs.get(b"Beretta92_Slide", []) if not par.startswith(b"RR_Banana")]
    tmpl = [p for p, par in objs[b"GunBeretta92"] if par == b"Items"][0]
    dm = struct.unpack("<f", g.p.read(tmpl + 0x14c, 4))[0]
    return fld(ban, FIELDS), mesh, slide, dm

def main():
    import rr_banana
    os.makedirs(OUT, exist_ok=True)
    zip_out = os.path.join(OUT, "C1_2.zip")
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
    if not os.path.exists(zip_out) or os.path.getmtime(zip_out) < os.path.getmtime(rr_banana.GLB):
        print(rr_banana.apply_zip(src, zip_out))
    bak = src + ".bananatest"
    if not os.path.exists(bak): shutil.copy2(src, bak)
    shutil.copy2(zip_out, src)
    plug = os.path.join(OUT, "plugin"); os.makedirs(plug, exist_ok=True)
    shutil.copy2(tc.ASI, os.path.join(plug, "c47menu.asi"))
    open(os.path.join(plug, "c47menu.ini"), "w").write("[Cheats]\nEnabled=1\n[Menu]\nDamageMulAllRanges=1\n")
    asi = os.path.join(plug, "c47menu.asi")
    checks = {}
    try:
        g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[asi])
    except BaseException:
        shutil.copy2(bak, src); os.remove(bak); raise
    try:
        tc.to_mission(g); tc.run(g, 2.0)
        g.cmd("god 1"); g.cmd("invisible 1"); g.cmd("giveall"); tc.run(g, 1.0)
        objs = objects(g)
        b0, m0, s0, dm0 = state(g, objs)
        print("before: %d Beretta mesh objects, %d slides, DamageMul %.2f" % (len(m0), len(s0), dm0))
        checks["banana model loaded, differs from the Beretta"] = all(m != b0 for m in m0) and len(m0) > 0
        g.shot(os.path.join(OUT, "banana_before.png"))
        g.press("esc"); tc.run(g, 1.0)
        tch.type_phrase(g, "go bananas"); tc.run(g, 0.3)
        g.shot(os.path.join(OUT, "banana_typed.png"))
        g.press("esc"); tc.run(g, 2.5)
        from pe_util import Bin
        bn = Bin(asi); base = g.p.modules()["c47menu.asi"] - bn.base
        print("cheat state", struct.unpack("<4I", g.p.read(base + bn.exports["c47menu_cheat_state"], 16)),
              "banana state %#x" % g.p.u32(base + bn.exports["c47menu_banana_state"]))
        b1, m1, s1, dm1 = state(g, objs)
        print("on: mesh = banana %d/%d, slides hidden %d/%d, DamageMul %.2f" % (sum(m == b1 for m in m1), len(m1),
              sum(s == (0, 0) for s in s1), len(s1), dm1))
        checks["Berettas are bananas"] = all(m == b1 for m in m1)
        checks["slides hidden"] = all(s == (0, 0) for s in s1)
        checks["no damage"] = dm1 == 0.0
        g.shot(os.path.join(OUT, "banana_on.png"))
        for k in range(3): g.click(); g.advance(0.4)         # firing a banana must not crash
        g.press("esc"); tc.run(g, 1.0)
        tch.type_phrase(g, "gobananas"); tc.run(g, 0.3)
        g.press("esc"); tc.run(g, 2.5)
        b2, m2, s2, dm2 = state(g, objs)
        print("off: mesh restored %s, slides restored %s, DamageMul %.2f" % (m2 == m0, s2 == s0, dm2))
        checks["off: all back"] = m2 == m0 and s2 == s0 and dm2 == dm0
        g.shot(os.path.join(OUT, "banana_off.png"))
        checks["alive"] = g.alive()
    finally:
        g.close()
        shutil.copy2(bak, src); os.remove(bak)
    for k, v in checks.items(): print("%-48s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()) and bool(checks); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
