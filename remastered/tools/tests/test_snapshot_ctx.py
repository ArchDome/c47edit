"""Automated headless test: the GL context is not deleted under the frame-grab copy thread (c47menu playtest.rs pt_delete_ctx;
plugin audit 2026-12-24).

With PlaytestDebug=1 a thread copies the frame out of a mapped GL pixel buffer every 2 s. Deleting the context (a display
mode change) takes the mapping away: an access violation in that thread. C1_2, in one go on the game thread: a stand-in
copy of 500 ms is started (c47menu_pt_test_copy), then RenderOpenGL.dll's own wglDeleteContext import is called, the way the
renderer calls it, with context 0 (which Windows refuses, so the game keeps its context). Not through remote.call: that
suspends every other thread of the game, the copy too, for as long as the call takes.
Pass = the copy ran when the call was made (state 2) and was over when it returned (state 3); the game then plays on and
still grabs frames. Without the hook the call returns at once: state 2. Not covered: a real display mode change.
"""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
from pe_util import Bin
from test_death_wait import ASI

RUN_ALONE = True      # wall-clock plugin timing
MUTATE = [("ini", "c47menu", "Menu", "PlaytestDebug", "0")]     # no debug mode: nothing hooked, the call does not wait

def main():
    d = os.path.join(TOOLS, "test-results", "snapshot_ctx"); os.makedirs(d, exist_ok=True)
    asi = os.path.join(d, "c47menu.asi"); shutil.copy2(ASI, asi)
    with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]\nPlaytestDebug=1\n")
    b = Bin(os.path.join(headless.GAME, "RenderOpenGL.dll"))
    rva = [va - b.base for va, (dll, fn) in b.imports.items() if fn == "wglDeleteContext"][0]
    g = headless.Game("C1_2", cmds=["god 1"], lock=True, timeout=150, plugins=[asi])
    ok = False
    try:
        tc.run(g, 6.0)
        copy = lambda k: g.plugin_call(asi, "c47menu_pt_test_copy", (k,)); grabs = lambda: g.plugin_call(asi, "c47menu_pt_grabs")
        for _ in range(200):                                  # a real grab may be under way: let it finish
            if copy(0) == 0: break
            g.step(1)
        n0 = grabs()
        slot = {k.lower(): v for k, v in g.p.modules().items()}["renderopengl.dll"] + rva
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        fn = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_pt_test_copy\0")))
        P = lambda v: struct.pack("<I", v); res = g.remote.alloc(struct.pack("<3i", -1, -1, -1))
        code = b"\x60"                                        # pushad; three stdcalls of one argument, eax -> res[i]; popad; ret 4
        for i, (f, a) in enumerate(((fn, 1), (g.p.u32(slot), 0), (fn, 0))):
            code += b"\x68" + P(a) + b"\xb8" + P(f) + b"\xff\xd0" + b"\xa3" + P(res + 4 * i)
        g.game_thread_call(g.remote.alloc(code + b"\x61\xc2\x04\x00"), 0)
        for _ in range(20):
            if struct.unpack("<i", g.p.read(res + 8, 4))[0] != -1: break
            g.step(1)
        before, r, after = struct.unpack("<3i", g.p.read(res, 12))
        tc.run(g, 6.0); n1 = grabs()
        print("copy state when wglDeleteContext was called %d (want 2), when it returned %d (want 3), its result %d; frame grabs %#x -> %#x; alive %s"
              % (before, after, r, n0, n1, g.alive()))
        ok = before == 2 and after == 3 and (n1 & 0xffff) + (n1 >> 16) >= (n0 & 0xffff) + (n0 >> 16) + 2 and g.alive()
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
