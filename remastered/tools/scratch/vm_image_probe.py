"""Differential experiment (re-h2-saves.md section 7): the gsc VM image of patrol-chain members at three moments in C4_1:
  C = fresh start (3 s into the level), A = just before F5 (after 12 s), B = 3 s and 14 s after F9.
Prints, per member: state, IP (+0xe8), frame base (+0xf0), run mode (+0xff), wake time (+0xfb), +0x25 / +0x31, handler depth (+0x3d),
and which dwords of VM +0x20..+0x120 differ A vs B (after 14 s). Read-only. RUN_ALONE; real menu route, one game.
  python tools/scratch/vm_image_probe.py [--level C4_1]"""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, os.path.join(TOOLS, "tests", "walkthrough"))
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as A

MEMBERS = tuple(os.environ.get("MEMBERS", "Patrol_01,Patrol_02,Patrol_03,Delegation,LimoDriver").split(","))


def vm_of(g, t):
    return g.p.u32(t + 0xa43)


def image(g, t):
    vm = vm_of(g, t)
    raw = g.p.read(vm + 0x20, 0x100)
    u = lambda o: struct.unpack_from("<I", raw, o - 0x20)[0]
    mb = g.p.u32(vm + 0xe0); me = g.p.u32(vm + 0xe4)
    mem = g.p.read(mb, min(me - mb, 2048)) if 0 < me - mb <= 8192 else b""
    return dict(refs=refnames(g, mem), mem=mem, raw=raw, ip=u(0xe8), fb=u(0xf0), mode=raw[0xff - 0x20], wake=struct.unpack_from("<f", raw, 0xfb - 0x20)[0],
                w25=u(0x25), w31=u(0x31), hd=u(0x3d), state=A.ta.state(g, t) if hasattr(A, "ta") else "")


def refnames(g, mem):
    out = {}
    for o in range(0, len(mem) - 3, 4):
        v = struct.unpack_from("<I", mem, o)[0]
        if 0x40000 <= v < 0x04000000:
            try:
                ob = g.obj(v)
                if ob:
                    sp = g.p.u32(ob + 0x34)
                    nm = g.p.read(sp, 40).split(bytes([0]))[0].decode("latin1") if sp else "?"
                    out[o] = nm[-34:]
            except Exception: pass
    return out


def snap(g):
    cs = tc.chars(g)
    return {nm: (t, image(g, t)) for nm, t in cs.items() if nm.startswith(MEMBERS) and A.dead(g, t) is False}


def show(tag, s, names):
    print("--", tag)
    for nm in names:
        if nm not in s: continue
        i = s[nm][1]
        print("  %-24s ip %#x fb %#x mode %d wake %.2f w25 %#x w31 %#x hdepth %d" % (nm, i["ip"], i["fb"], i["mode"], i["wake"], i["w25"], i["w31"], i["hd"]))


def main():
    level = "C4_1"
    if "--level" in sys.argv: level = sys.argv[sys.argv.index("--level") + 1]
    row = A.ROW[level]
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[A.ASI])
    call = lambda name, *a: g.plugin_call(A.ASI, name, a)
    manual = [0]
    try:
        A.to_level(g, row, A.has_laptop(level))
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.press("esc"); tc.run(g, 5.0)
        tc.run(g, 3.0)
        C = snap(g)
        names = sorted(C)
        tc.run(g, 9.0)
        Aa = snap(g)
        g.press("f5"); tc.run(g, 1.5)
        import numpy as np
        sp = np.array(g.hero_pos())
        for k in ("forward", "back", "left", "right"):
            g.hold(k, 2.5); tc.run(g, 0.5)
            if np.linalg.norm(np.array(g.hero_pos()) - sp) > 100: break
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9"); tc.run(g, 0.3)
        A.wait_load(g, call, loads0, level, A.has_laptop(level), manual)
        tc.run(g, 1.0); g._hero = 0
        tc.run(g, 3.0); B1 = snap(g)
        tc.run(g, 11.0); B2 = snap(g)
        show("C fresh (3 s)", C, names); show("A before F5", Aa, names); show("B 3 s after F9", B1, names); show("B 14 s after F9", B2, names)
        print("-- dwords of VM +0x20..+0x120 differing A vs B(14 s):")
        for nm in names:
            if nm in Aa and nm in B2:
                a, b = Aa[nm][1]["raw"], B2[nm][1]["raw"]
                d = [(0x20 + o, struct.unpack_from("<I", a, o)[0], struct.unpack_from("<I", b, o)[0]) for o in range(0, 0x100, 4) if a[o:o + 4] != b[o:o + 4]]
                print("  %-24s %d differ: %s" % (nm, len(d), " ".join("+%x:%x>%x" % x for x in d[:14])))
        print("-- member block ints differing A vs B(14 s) (offset: A > B), Delegation_*:")
        for nm in names:
            if nm.startswith("Delegation_S") and nm in Aa and nm in B2:
                a, b, c = Aa[nm][1]["mem"], B2[nm][1]["mem"], C[nm][1]["mem"]
                d = [(o, struct.unpack_from("<I", a, o)[0], struct.unpack_from("<I", b, o)[0], struct.unpack_from("<I", c, o)[0]) for o in range(0, min(len(a), len(b), len(c)) - 3, 4) if a[o:o+4] != b[o:o+4]]
                print("  %-22s n=%d: %s" % (nm, len(d), " ".join("%x:%x>%x(f%x)" % x for x in d[:24])))
        print("-- small-int members (offset:value) for S01 (walks) vs S03 (frozen) at B 14 s, and S03 at A:")
        for nm, S in (("Delegation_Soldier_01", B2), ("Delegation_Soldier_03", B2), ("Delegation_Soldier_03", Aa), ("LimoDriver", C), ("LimoDriver", Aa), ("LimoDriver", B2)):
            if nm not in S: continue
            m = S[nm][1]["mem"]
            print("  %s: %s" % (nm, " ".join("%x:%x" % (o, struct.unpack_from("<I", m, o)[0]) for o in range(0, len(m) - 3, 4) if 0 < struct.unpack_from("<I", m, o)[0] < 0x40)))
        import numpy as np
        for nm in ("Delegation_Soldier_01", "Delegation_Soldier_03"):
            print("  pos", nm, "A", np.round(np.array(g.char_pos(Aa[nm][0])) if False else 0))
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)


if __name__ == "__main__":
    main()
