"""test_death_music under death_rec.py; before every kill it prints the new 47's item message ids, the message
manager the engine would ask between frames (where the test's kill runs) and the one it asks inside the mission's
own frame (camera-set site), and what each answers for MSG_PUSHBUTTON (startup-death helper, 12-24).
The crash at hitmandlc+0xe5254: the death routine's "ActorDeadRef" got the number of 47's MSG_PUSHBUTTON, so his
item handler read the message's parameter as a block.
    python tools/scratch/triage1224/death_ids.py [inscene]     inscene: the kill runs at the camera-set site instead
"""
import os, sys, struct
D = os.path.dirname(os.path.abspath(__file__)); T = os.path.dirname(os.path.dirname(D))
sys.path.insert(0, os.path.join(T, "re")); sys.path.insert(0, os.path.join(T, "tests")); sys.path.insert(0, D)
import test_death_wait as W, test_death_music as M, test_checkpoint as tc
P = lambda v: struct.pack("<I", v)
INSCENE = "inscene" in sys.argv
def hook(g):
    if getattr(g, "_sd", None): return g._sd
    dlc = g.p.modules()["hitmandlc.dlc"]; site = dlc + g.CAM_SITE; slot = dlc + 0x1f000c
    assert g.p.read(site, 6) == g.CAM_ORIG, "camera site already hooked"
    cell = g.remote.alloc(bytes(16))                       # +0 manager seen at the site, +4 kill flag, +8 hero, +12 kills done
    code = (b"\x60\x9c" + b"\xa1" + P(slot) + b"\x8b\x00\x8b\x40\x59" + b"\xa3" + P(cell)       # pushad; pushfd; eax=[[slot]]; eax=[eax+0x59]
            + b"\x83\x3d" + P(cell + 4) + b"\x00" + b"\x74\x2a"                                   # cmp [flag],0; je skip
            + b"\xc7\x05" + P(cell + 4) + P(0) + b"\xff\x05" + P(cell + 12)                       # flag = 0; kills++
            + b"\x8b\x0d" + P(cell + 8) + b"\xc7\x81" + P(0x3024) + P(0)                          # ecx = hero; health = 0
            + b"\x6a\x01" + b"\x8b\x01" + b"\xff\x90" + P(0x920)                                  # push 1; call [vt+0x920]
            + b"\x9d\x61" + g.CAM_ORIG)                                                           # skip: popfd; popad; (orig)
    assert code[code.index(b"\x74\x2a") + 2 + 0x2a:][:2] == b"\x9d\x61", "jump length"
    stub = g.remote.alloc(code + bytes(5)); j = stub + len(code)
    g.patch_memory(j, b"\xE9" + struct.pack("<i", site + 6 - (j + 5)))
    g.patch_memory(site, b"\xE9" + struct.pack("<i", stub - (site + 5)) + b"\x90")
    g._sd = (cell, slot); return g._sd
import headless
SEEN = []; NK = [0]; SHOTS = os.environ.get("SD_SHOTS", "")
_take = headless.Game.take_log
def take_log(self):
    out = _take(self); SEEN.extend(l for l in out if "cene" in l or "aptop" in l); return out
headless.Game.take_log = take_log
old = W.kill
def kill(g):
    cell, slot = hook(g); c0 = g.p.u32(cell); g.p.write(cell, P(0)); tc.run(g, 0.2); g.take_log(); NK[0] += 1
    print("KILL %d. scene lines since the last one:" % NK[0]); [print("        " + l.strip()[:150]) for l in SEEN[-14:]]; del SEEN[:]
    print("      camera-set site ran in the last 0.2 s: %s" % (g.p.u32(cell) != 0)); 
    if not g.p.u32(cell): g.p.write(cell, P(c0))
    if SHOTS:
        try: g.shot(os.path.join(SHOTS, "sd_kill%d.png" % NK[0]), blank_ok=True)
        except Exception as e: print("      shot failed: %r" % e)
    g._hero = 0; h = g.hero()
    ids = struct.unpack("<8I", g.p.read(h + 0x2f8, 32))
    now = g.p.u32(g.p.u32(g.p.u32(slot)) + 0x59); inframe = g.p.u32(cell)
    name = g.remote.alloc(b"MSG_PUSHBUTTON\0"); file = g.remote.alloc(b"probe\0")
    ans = {}
    for m in {now, inframe}:
        try: ans[m] = g.remote.call(g.p.u32(g.p.u32(m) + 0xf8), (name, file, 0), this=m)
        except Exception as e: ans[m] = repr(e)
    print("KILL: 47 at %08x, his item ids %s" % (h, " ".join("%x" % v for v in ids)))
    print("      manager between frames %08x -> MSG_PUSHBUTTON = %s; manager inside the mission's frame %08x -> %s" % (
        now, ans[now] if not isinstance(ans[now], int) else "%x" % ans[now], inframe, ans[inframe] if not isinstance(ans[inframe], int) else "%x" % ans[inframe]), flush=True)
    if not INSCENE: return old(g)
    g.p.write(cell + 8, P(h)); g.p.write(cell + 4, P(1)); g.step(2)
    print("      killed at the camera site: %d" % g.p.u32(cell + 12), flush=True)
W.kill = kill; M.kill = kill
import runpy
runpy.run_path(os.path.join(D, "death_rec.py"), run_name="__main__")
