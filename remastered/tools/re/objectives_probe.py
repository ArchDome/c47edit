"""Probe (rating, re-objectives): read the engine's mission objective list and kill table live.

How the engine keeps them (tasks/notes/re-objectives.md): LevelControl's CreateObjective / ObjectiveCompleted /
ObjectiveUncompleted / KillPerson handlers write two tables held in the GLOBAL store ([ZSysInterface+0x59] vfunc 0x2c):
  lGlobalStatusReftab = objectives in creation order, entry {char *name; char *status} (status = the localised
                        Laptop_Misc "Accomplished" / "NotAccomplished" text)
  lGlobalKillsReftab  = kill counts, entry {int iDNACode; int count} (KillPerson sends the dead being's iDNACode)
HitmanDlc 0x0fd23720 (fastcall ecx=buf, edx=size; buf 0 = return the size needed) is the engine's own save
serializer for both: "name\\0status\\0" ... "\\0" then (dna, count) int pairs ... terminated by -1. The laptop
(FUN 0x0fd23c30) copies the same blob into the global store as strObjectiveInfo_Data.

`objectives_probe.py [--names] [level] [seconds]` (default C1_HongKong/C1_4.zip, 8 s of play). Also prints the live
LevelControl (class, state +0x144, bodies +0x14c); --names lists every character's object name, dead flag and any
script path found in its object (to tie C5_1 "Kovacs" = ProfAss.sdl and C5_2 Ort-Meyer = Scientist.sdl to object
names). Read-only: changes nothing.
"""
import os, struct, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import headless

PREF = 0x0fcc0000
SERIALIZE = 0x0fd23720


def call_fastcall(g, func, ecx, edx):
    r = g.remote; res = r.alloc(bytes(4))
    code = b"\xB9" + struct.pack("<I", ecx) + b"\xBA" + struct.pack("<I", edx)          # mov ecx; mov edx
    code += b"\xB8" + struct.pack("<I", func) + b"\xFF\xD0"                              # mov eax, func; call eax
    code += b"\xA3" + struct.pack("<I", res) + b"\xC2\x04\x00"                           # mov [res], eax; ret 4
    return r._run(code, res, 60)


def read_tables(g):
    dlc = g.p.modules()["hitmandlc.dlc"]
    fn = dlc + SERIALIZE - PREF
    need = call_fastcall(g, fn, 0, 0)
    if not (0 < need < 0x8000): return None, None, need
    buf = g.remote.alloc(bytes(need + 16))
    call_fastcall(g, fn, buf, need + 16)
    blob = g.p.read(buf, need)
    objs = []; i = 0
    while i < len(blob) and blob[i] != 0:
        n = blob.index(b"\0", i); s = blob.index(b"\0", n + 1)
        objs.append((blob[i:n].decode("latin-1"), blob[n + 1:s].decode("latin-1"))); i = s + 1
    i += 1; kills = []
    while i + 4 <= len(blob):
        k = struct.unpack_from("<i", blob, i)[0]
        if k == -1: break
        kills.append((k, struct.unpack_from("<i", blob, i + 4)[0])); i += 8
    return objs, kills, need


LC_VTABLES = dict(C0_1=0x0feb209c, C1_1=0x0feb2184, C1_2=0x0feb22cc, C1_3=0x0feb23b4, C1_4=0x0feb249c,
                  C2_1=0x0feb2584, C2_2=0x0feb266c, C3_1=0x0feb2854, C4_1=0x0feb293c, C4_2=0x0feb2a8c,
                  C4_3=0x0feb2b74, C5_1=0x0feb2c5c, C5_2=0x0feb2d44)   # _ZT1OBJ_LevelControlX_Y -> vtable


def find_level_control(g):
    """The live LevelControl: a heap object whose first dword is one of the 13 per-level vtables (scan of private
    memory; a plugin would take it from the TerminateLevel hook's `this` instead). Returns (level, address) or None."""
    import mem
    dlc = g.p.modules()["hitmandlc.dlc"]
    want = {struct.pack("<I", dlc + v - PREF): k for k, v in LC_VTABLES.items()}
    for base, size, typ in mem.regions(g.p):
        if typ != 0x20000 or size > 0x4000000: continue                # MEM_PRIVATE (heap)
        try: d = g.p.read(base, size)
        except OSError: continue
        for pat, lvl in want.items():
            i = d.find(pat)
            while i >= 0:
                if i % 4 == 0 and i + 0x1e0 <= len(d):
                    st = struct.unpack_from("<i", d, i + 0x144)[0]
                    if 1 <= st <= 6: return lvl, base + i
                i = d.find(pat, i + 1)
    return None


def list_characters(g):
    """Every scripted character: object name ([[tlo+0x44]+0x34], the name 0x0fd07180 uses for `b<Name>`), the dead
    flag (+0x76e, rating.md) and any field of the first 0xa00 bytes that points at a "...\\<Script>.sdl" string (to tie
    an object name to its script; speculative: the offset is not known)."""
    p = g.p
    for t in g.characters():
        try: name = p.cstr(p.u32(p.u32(t + 0x44) + 0x34), 64)
        except OSError: name = "?"
        try: dead = p.read(t + 0x76e, 1)[0]
        except OSError: dead = -1
        scripts = []
        try: blob = p.read(t, 0xa00)
        except OSError: blob = b""
        for off in range(0, len(blob) - 3, 4):
            v = struct.unpack_from("<I", blob, off)[0]
            if v < 0x10000: continue
            try: s = p.cstr(v, 96)
            except OSError: continue
            if s and s.lower().endswith(".sdl"): scripts.append("+%#x %s" % (off, s.split("\\")[-1]))
        print("   %-34s dead %d  %s" % (name, dead, " ".join(scripts[:3])))


def main():
    if "--names" in sys.argv:                       # objectives_probe.py --names <level>: characters + script names
        sys.argv.remove("--names"); names = True
    else: names = False
    level = sys.argv[1] if len(sys.argv) > 1 else "C1_HongKong/C1_4.zip"
    secs = float(sys.argv[2]) if len(sys.argv) > 2 else 8.0
    g = headless.Game(level, lock=True)
    try:
        g.advance(4)
        end = time.time() + secs
        while time.time() < end: g.step(1); time.sleep(0.02)
        objs, kills, need = read_tables(g)
        print("serialized size", need)
        print("objectives:", len(objs or []))
        for n, s in objs or []: print("   %-28s %s" % (n, s))
        print("kills (iDNACode, count):", kills)
        lc = find_level_control(g)
        if lc:
            lvl, a = lc; p = g.p
            print("LevelControl %s at %#x: state(+0x144) %d  bodies(+0x14c) %d  objective order(+0x148) %d  "
                  "cheat flag(+0x1d0) %d" % (lvl, a, p.u32(a + 0x144), p.u32(a + 0x14c), p.u32(a + 0x148),
                                             p.read(a + 0x1d0, 1)[0]))
        else:
            print("LevelControl not found")
        if names:
            print("characters:"); list_characters(g)
    finally:
        g.close()


if __name__ == "__main__":
    main()
