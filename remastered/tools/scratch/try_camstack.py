"""Scratch: deep stack at the MouseConCam-shift crash (insert at child 0 of Camera in C1_4).
Prints the plausible return addresses (module + rva) found on the crashing thread's stack."""
import os, sys, copy, time, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, c47spk as S
from mem import Proc

def hook(pid, ev):
    p = Proc(pid); mods = p.modules()
    esp = ev["regs"].get("Esp", 0)
    raw = p.read(esp, 0x1800)
    spans = sorted((base, name) for name, base in mods.items())
    out = []
    for i in range(0, len(raw) - 3, 4):
        v = struct.unpack_from("<I", raw, i)[0]
        for base, name in spans:
            if name.split(".")[0] in ("hitmandlc", "enginedata", "system", "zmath", "globals", "renderopengl", "hitman") \
                    and base <= v < base + 0x300000:
                try:
                    if p.read(v - 5, 1) == b"\xe8" or p.read(v - 6, 2)[0] == 0xff or p.read(v - 3, 1) == b"\xff" or p.read(v - 2, 1) == b"\xff":
                        out.append((i, name, hex(v - base)))
                except OSError: pass
    return out

path, rel = headless.private_level("C1_HongKong")
crash = []
try:
    lv = S.Level(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"))
    z = [o for o in lv.objects if o.classname == "ZGROUP" and not o.chunk.subchunks and o.dbl.entries
         and o.get("Routs") == "" and o.get("Create") == 0][0]
    lv.insert_object(lv.byid[2285], "RRDummyGroup", list(lv.header(z.hoff)), copy.deepcopy(z.dbl), (0.0, 0.0, 0.0), bytes(16), index=0)
    lv.dirty.add(lv.objects[0]); lv.save(path)
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, crash=crash, crash_hook=hook, timeout=60)
        g.advance(5); g.close()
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
    if e.get("extra"):
        print("crash at", hex(e["addr"]), "regs", {k: hex(v) for k, v in e["regs"].items() if not k.startswith("[")})
        for x in e["extra"] if isinstance(e["extra"], list) else [e["extra"]]: print("  ", x)
        break
