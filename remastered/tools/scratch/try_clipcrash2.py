"""Scratch: at the clip-insert crash, where are the camera-control objects (class 0x1fd728) in the object table,
and what does the bad ref 0x411d6 (index 4566) point at? Compared with a normal run."""
import os, sys, copy, time, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, c47spk as S
from mem import Proc
from pe_util import Bin

GB = Bin(os.path.join(headless.GAME, "Globals.dll"))
SM_RVA = GB.exports["?g_pSysMem@@3PAVZSysMem@@A"] - GB.base

def cams(pid, mods_hint=None):
    p = Proc(pid); mods = p.modules(); dlc = mods["hitmandlc.dlc"]
    sm = p.u32(mods["globals.dll"] + SM_RVA)
    raw = np.frombuffer(p.read(p.u32(sm + 0xd), 0x8000 * 4), dtype="<u4")
    out = []
    for i, ptr in enumerate(raw):
        if not ptr or ptr == 0xffffffff: continue
        try:
            if p.u32(int(ptr)) - dlc == 0x1fd728:
                nm = p.cstr(p.u32(int(ptr) + 0x34), 40)
                out.append((i, nm, hex(p.u32(int(ptr) + 0x54))))
        except OSError: pass
    return out

def hook(pid, ev): return cams(pid)

mode = sys.argv[1] if len(sys.argv) > 1 else "insert"
path, rel = headless.private_level("C1_HongKong")
crash = []
try:
    lv = S.Level(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"))
    if mode == "insert":
        z = [o for o in lv.objects if o.classname == "ZGROUP" and not o.chunk.subchunks and o.dbl.entries
             and o.get("Routs") == "" and o.get("Create") == 0][0]
        tops = [o for o in lv.objects if o.path == ["<clip>"] and o.chunk.subchunks and o.classname == "ZGROUP"]
        lv.insert_object(tops[-1], "RRDummyGroup", list(lv.header(z.hoff)), copy.deepcopy(z.dbl), (0.0, 0.0, 0.0), bytes(16))
    lv.dirty.add(lv.objects[0]); lv.save(path)
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, crash=crash if mode == "insert" else None, crash_hook=hook, timeout=60)
        g.advance(2); print("normal run cameras:", cams(g.pid)[:14]); g.close()
    except Exception as e:
        print("game:", type(e).__name__)
    time.sleep(0.5)
finally:
    for _ in range(30):
        try:
            if os.path.exists(path): os.remove(path)
            break
        except PermissionError: time.sleep(1)
for e in crash:
    if e.get("extra"): print("at crash: ref in struct", hex(e["regs"].get("[Esi]", [0])[0]), "cameras:", e["extra"] if isinstance(e["extra"], str) else e["extra"][:14]); break
