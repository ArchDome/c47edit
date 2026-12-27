"""Headless test: with the default settings a guard whom a wall holds back is drawn as in playtest 042: walking on along the engine's path,
never standing on one spot (owner 2026-12-24; [Npc] NpcDrawnWhereHeld=0, feature guards_drawn_where_held; tasks/notes/npc-collision.md).

Measured from outside the plugin, in the scene of test_hunt_walls (C1_4, 47 hunted by the lobby's guards) at three start delays. Every frame,
for every character, patches in the game's memory note three places:
  ENGINE  where the engine has put him when the frame's camera is set, before the plugin's own hook there;
  DRAWN   where he is when the renderer sets its last texture / ends its last polygon of the frame;
  KEPT    where he is when the frame is over (g.char_pos).
Held = the engine is 1-10 m ahead of KEPT and walks on. A stand = DRAWN stays within 40 cm of one spot meanwhile and the engine gets at least 1 m on.
Pass, each start: at least 500 held frames (> 30 cm: else nothing was measured), 99 % of them drawn at the engine's spot, no stand over 900 ms.
Numbers 2026-12-24: 042's plugin 100 %, 0 stands; NpcDrawnWhereHeld=1: 0 %, stands of 1367 / 0 / 1767 ms (two in a row, 3 s together).
--held: NpcDrawnWhereHeld=1, expected FAIL. --asi=<file>: another plugin. --delay=0.37: one start only.
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path[:0] = [HERE, TOOLS, os.path.join(TOOLS, "re")]
ARGS = sys.argv[1:]; sys.argv = sys.argv[:1] + [a for a in ARGS if a.startswith("--asi=")]     # (test_hunt_walls reads sys.argv when imported)
import numpy as np
import headless, test_hunt_walls as W
from pe_util import Bin

HELD = "--held" in ARGS
MUTATE = [("const", "HELD", True)]
DELAYS = [float(a[8:]) for a in ARGS if a.startswith("--delay=")] or [0.0, 0.37, 0.74]
STAND_MS, NEAR, AHEAD, FAR = 900, 40.0, 100.0, 1000.0
GL = ("glEnd", "glBindTexture", "glDepthMask")                     # called for every polygon / surface (glDrawElements: never in this game)
R = {}

def install(g, chars):
    n = len(chars); P = lambda v: struct.pack("<I", v & 0xffffffff); lst = g.remote.alloc(b"".join(P(t) for t in chars))
    def stub(target, out):
        """copies every character's place ([[t + 0x44] + 8], 3 floats) to out, then goes on at target"""
        return g.remote.alloc(b"\x60\x9c\xbe" + P(lst) + b"\xbf" + P(out) + b"\xb9" + P(n) + b"\x8b\x06\x8b\x40\x44\x85\xc0\x74\x11\x8b\x50\x08\x89\x17"
                              b"\x8b\x50\x0c\x89\x57\x04\x8b\x50\x10\x89\x57\x08\x83\xc6\x04\x83\xc7\x0c\x49\x75\xdd\x9d\x61\x68" + P(target) + b"\xc3")
    m = g.p.modules(); site = m["hitmandlc.dlc"] + (0x0fce7ea9 - 0x0fcc0000); b = g.p.read(site, 7)      # camera.rs CG_SITE
    if b[0] == 0xe9: go = site + 5 + struct.unpack("<i", b[1:5])[0]                                      # the plugin's hook: ours first, then it
    else:
        assert b.hex() == "508d85fcfeffff", b.hex(); go = g.remote.alloc(b + b"\x68" + P(site + 7) + b"\xc3")
    pre, drawn = g.remote.alloc(bytes(12 * n)), g.remote.alloc(bytes(12 * n))
    s = stub(go, pre); g.patch_memory(site, b"\xe9" + struct.pack("<i", s - site - 5))
    r = Bin(os.path.join(headless.GAME, headless.RENDER_FILES["renderopengl.dll"]))
    for va, (_, f) in r.imports.items():
        if f in GL: slot = m["renderopengl.dll"] + (va - r.base); g._write_ptr(slot, stub(g.p.u32(slot), drawn))
    R.update(chars=chars, at=(pre, drawn), E=[], D=[], K=[], t=[], hero=[], names=[W.T.name_of(g, t) or "?" for t in chars])

characters0, step0 = headless.Game.characters, headless.Game.step
def characters(g):
    c = characters0(g)
    if not R: install(g, [t for t in c if t != g.hero()])
    return c
def step(g, frames=1, timeout=60):
    if not R: return step0(g, frames, timeout)
    n = len(R["chars"])
    for _ in range(frames):
        step0(g, 1, timeout); kept = np.full((n, 3), np.nan, "f4")
        for i, t in enumerate(R["chars"]):
            try:
                if not g.p.read(t + 0x76e, 1)[0]: kept[i] = g.char_pos(t)          # (a body stays nan: it is not measured)
            except OSError: pass
        for k, a in zip("ED", R["at"]): R[k].append(np.frombuffer(g.p.read(a, 12 * n), "<f4").reshape(n, 3))
        R["K"].append(kept); R["t"].append(g.time()); R["hero"].append(g.hero_pos())

def stands(E, X, held, t):
    """[(s, first frame, last frame)] in which X stays within NEAR of one spot while held; a gap of up to 0.1 s does not end one"""
    out, a = [], None
    for f in np.flatnonzero(held):
        if a is None or t[f] - t[l] > .101 or np.abs(X[f, [0, 2]] - X[a, [0, 2]]).max() > NEAR:
            if a is not None: out.append((t[l] - t[a], a, l))
            a = f
        l = f
    if a is not None: out.append((t[l] - t[a], a, l))
    return [s for s in out if np.hypot(*(E[s[2]] - E[s[1]])[[0, 2]]) >= 100]

def judge(delay):
    E, D, K = (np.array(R[k]) for k in "EDK"); t = np.array(R["t"]); H = np.array(R["hero"])
    d = lambda a, b: np.hypot(a[..., 0] - b[..., 0], a[..., 2] - b[..., 2])
    gap = np.nan_to_num(d(E, K)); walks = np.zeros(gap.shape, bool)
    for k in range(1, 4): walks[k:] |= d(E[k:], E[:-k]) > 1
    off = (gap > 30) & (gap < FAR); held = (gap > AHEAD) & (gap < FAR) & walks
    at = 100.0 * (d(D, E)[off] < 5).mean() if off.any() else 0.0
    st = sorted(((s * 1000, d(K[a, i], H[a]) / 100, R["names"][i], t[a]) for i in range(E.shape[1]) for s, a, _ in stands(E[:, i], D[:, i], held[:, i], t)), reverse=True)
    long = [s for s in st if s[0] > STAND_MS]
    print("start +%.2f s: %d frames, %d of them held (guard frames, > 30 cm), %.1f %% drawn at the engine's spot; longest drawn stand %.0f ms, over %d ms: %d"
          % (delay, len(t), off.sum(), at, st[0][0] if st else 0, STAND_MS, len(long)))
    for ms, far, name, when in long: print("   %s stands %.0f ms at %.1f s, %.0f m from 47" % (name, ms, when, far))
    return off.sum() >= 500 and at >= 99 and not long

def main():
    if HELD: assert "NpcDrawnWhereHeld=1" in W.INI
    else: W.INI = W.INI.replace("NpcDrawnWhereHeld=1\n", ""); assert "NpcDrawnWhereHeld" not in W.INI            # not named at all: the plugin's own default
    headless.Game.characters, headless.Game.step = characters, step; ok = True
    for delay in DELAYS:
        R.clear(); W.DELAY = delay; W.main(); ok &= bool(judge(delay))
    import build_mod
    default = build_mod.load_features(os.path.join(W.C47, "mod", "features.ini")).get("guards_drawn_where_held")
    if default is not False: print("mod/features.ini: guards_drawn_where_held is %r, the owner wants it off" % default); ok = False
    print("PASS" if ok else "FAIL"); return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
