"""Research (patrol-face): the bytecode at the start of C2_2's Enemy.sPatrol (nCurPointIx++ first), Enemy.Wait,
Enemy.sRunToGuardPoint. VM: +0x51 state records (+0 code offset, +4 id) / +0x59 count, +0x5d name records (id, name)
/ +0x65 count, +0xd3 code begin (re-saves-engine.md 1.1)."""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_alert as ta
import test_saves_all_levels as al
ASI = tc.ASI

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    try:
        al.to_level(g, 10, True)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.press("esc"); tc.run(g, 5.0)
        tc.run(g, 8.0)
        cs = tc.chars(g)
        done = set()
        for nm, t in sorted(cs.items()):
            st = ta.state(g, t) or ""
            if not st.startswith("Enemy."): continue
            vm = g.p.u32(t + 0xa43)
            b = g.p.u32(vm + 0xe0)
            names = {}
            for i in range(g.p.u32(vm + 0x65)):
                r = g.p.u32(g.p.u32(vm + 0x5d) + 4 * i)
                try: names[g.p.u32(r)] = g.p.cstr(g.p.u32(r + 8), 96)
                except OSError: pass
            code = g.p.u32(vm + 0xd3)
            print("%s %s: block %#x, idx word 0x608 = %d, code %#x, %d states" % (nm, st, b, g.p.u32(b + 0x608), code, g.p.u32(vm + 0x59)))
            if done: continue
            print("   state recs raw:", g.p.read(g.p.u32(vm + 0x51), 48).hex(" "))
            print("   name ids:", {hex(k): v for k, v in list(names.items())[:200] if "Enemy." in v})
            for sid, n in names.items():
                if n.startswith("Enemy.") or n in ("Guard.Guard", "Being.DialogEnd"):
                    print("   %-30s id %#x: %s" % (n, sid, g.p.read(code + sid, 96).hex(" ")))
            done.add(nm)
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)

if __name__ == "__main__":
    main()
