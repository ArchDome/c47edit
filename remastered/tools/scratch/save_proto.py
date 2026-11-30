"""Scratch: save system milestones c/d prototype (Python, headless) - can a fresh level load be brought back to a
saved state with the engine calls found so far?  C1_2:
  game 1: walk 47, kill the 2 nearest NPCs (Die native 0xfe009c0), set health 90 -> SAVE {47 pos + 3x3 matrix,
          health/armour, dead NPCs: object name + body position}
  game 2: fresh boot -> LOAD (47: vfunc 0x5a0(matrix, pos) + health; each dead one: Die + vfunc 0x5a0 to the saved
          body position) -> compare. Prints distances / flags; screenshots both."""
import os, sys, struct, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
LEVEL = "C1_HongKong/C1_2.zip"
DIE = 0xfe009c0

def chars(g):
    """Characters other than 47: {object name (+ index for duplicates): pointer}."""
    out, seen = {}, {}
    for t in g.characters():
        if t == g.hero(): continue
        try: nm = g.p.cstr(g.p.u32(t + 0x34), 60) or "?"
        except OSError: nm = "?"
        seen[nm] = seen.get(nm, 0) + 1
        out["%s#%d" % (nm, seen[nm])] = t
    return out

def move(g, obj, matrix36, pos):
    bm = g.remote.alloc(matrix36 + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(obj) + 0x5a0), (bm, bp), this=obj)

def save(g):
    h = g.hero()
    st = {"pos": list(g.hero_pos()), "mtx": g.p.read(h + 0x8c4, 36).hex(),
          "health": struct.unpack("<i", g.p.read(h + 0x3024, 4))[0], "armour": struct.unpack("<i", g.p.read(h + 0x3028, 4))[0],
          "dead": {}}
    for nm, t in chars(g).items():
        if g.p.read(t + 0x76e, 1)[0]:
            st["dead"][nm] = {"pos": list(g.char_pos(t)), "mtx": g.p.read(t + 0x8c4, 36).hex()}
    return st

def load(g, st):
    h = g.hero()
    move(g, h, bytes.fromhex(st["mtx"]), st["pos"]); g.advance(0.3)
    g.p.write(h + 0x3024, struct.pack("<i", st["health"])); g.p.write(h + 0x3028, struct.pack("<i", st["armour"]))
    cs = chars(g); die = g.p.modules()["hitmandlc.dlc"] + (DIE - 0x0fcc0000)
    for nm, d in st["dead"].items():
        t = cs.get(nm)
        if not t: print("  load: no", nm); continue
        g.remote.call(die, (), this=t); g.advance(0.5)
        move(g, t, bytes.fromhex(d["mtx"]), d["pos"])
    g.advance(3)

shots = []
g = headless.Game(LEVEL, lock=True, cmds=["god 1", "invisible 1"])
try:
    g.advance(2); g.press("esc"); g.advance(1)
    g.hold("forward", 2.0); g.advance(0.5)
    hp = np.array(g.hero_pos()); move(g, g.hero(), g.p.read(g.hero() + 0x8c4, 36), hp + np.array([300.0, 10.0, 150.0])); g.advance(1.0)
    h = np.array(g.hero_pos())
    near = sorted(chars(g).items(), key=lambda kv: np.linalg.norm(np.array(g.char_pos(kv[1])) - h))[:2]
    die = g.p.modules()["hitmandlc.dlc"] + (DIE - 0x0fcc0000)
    for nm, t in near: g.remote.call(die, (), this=t)
    g.advance(4)
    g.p.write(g.hero() + 0x3024, struct.pack("<i", 90))
    st = save(g); shots.append(g.shot())
    print("SAVED: 47 at %s, health %d, dead %s" % ([round(v) for v in st["pos"]], st["health"], {k: [round(v) for v in d["pos"]] for k, d in st["dead"].items()}))
finally:
    g.close()
json.dump(st, open(os.path.join(TOOLS, "test-results", "save_proto.json"), "w"), indent=1)

g = headless.Game(LEVEL, lock=True, cmds=["god 1", "invisible 1"])
try:
    g.advance(2); g.press("esc"); g.advance(1)
    load(g, st)
    st2 = save(g); shots.append(g.shot())
    dp = float(np.linalg.norm(np.array(st2["pos"]) - np.array(st["pos"])))
    print("LOADED: 47 %.0f cm from the save, health %d (saved %d), dead %s" % (dp, st2["health"], st["health"], sorted(st2["dead"])))
    for nm, d in st["dead"].items():
        if nm in st2["dead"]:
            print("  %s body %.0f cm from the saved spot" % (nm, float(np.linalg.norm(np.array(st2["dead"][nm]["pos"]) - np.array(d["pos"])))))
        else:
            print("  %s NOT dead after load" % nm)
finally:
    g.close()
from PIL import Image
s = Image.new("RGB", (1280, 480))
for i, im in enumerate(shots): s.paste(im.resize((640, 480)), (640 * i, 0))
s.save(os.path.join(TOOLS, "test-results", "save_proto.png"))
