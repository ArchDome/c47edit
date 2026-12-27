"""Static test (no game run) for the level editor's edit operations and save gate (tools/c47lvl.py, c47lvl_check.py).

python tools/tests/test_level_edit_ops.py           PASS if every check holds
python tools/tests/test_level_edit_ops.py --stock   the saved level is then broken the two ways older tools broke
                                                    levels (lightmap ids shifted like c47spk's old Pack.LGT "remap",
                                                    scene face count too low): the gate must refuse it -> expected FAIL

On the clean C1_1 (base) it: imports C3_1's front-door "Security scanner" (group + 10 parts, one with a texture
animation) next to 47's start, rotates it 45 degrees, duplicates it, deletes one lamp of the copy, checks that
deleting 47 is refused (other objects refer to him), saves through the gate (c47lvl.save with base=), reloads and
compares: object count, every copied mesh byte-equal to C3_1's, every copied texture equal to its source, the
rotation, and every old reference still pointing at the same object (the gate's compare).
"""
import os, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import c47lvl as L, c47lvl_check as C, c47spk as S, c47mesh as M

FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
BASE = os.path.join(FRESH, "C1_HongKong", "C1_1.zip")
DONOR = os.path.join(FRESH, "C3_BudapestHotel", "C3_1.zip")
SCANNER = "C3_BudapestHotel/C3_1_Facade.zip/C3-1_Facade/Security scanner"
OUT = os.path.join(TOOLS, "re", "headless_runs", "test_level_edit_ops.zip")
STOCK = "--stock" in sys.argv   # the saved level broken like the old tools did: the gate must refuse it
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 6 notes: tasks/notes/test-audit-antigravity.md)


def build(out):
    """The edit sequence; returns (level, imported top, duplicate top, notes)."""
    dst, src = L.open_level(BASE), L.open_level(DONOR)
    hero = L.find_path(dst, "Characters/Hero"); hp = L.get_pos(dst, hero)
    new = L.import_subtree(dst, src, L.find_path(src, SCANNER), L.find_path(dst, "Characters"),
                           pos=(hp[0] + 300, hp[1], hp[2]), missing="null")
    L.set_rot(dst, new, L.euler_to_rows(0, 45, 0))
    dup = L.duplicate(dst, new)
    L.set_pos(dst, dup, (hp[0] - 300, hp[1], hp[2]))
    L.delete(dst, L.find_path(dst, "Characters/%s/LampOff" % dup.name))
    refused = False
    try: L.delete(dst, hero)
    except L.RefError: refused = True
    return dst, src, new.name, dup.name, refused


def tex_bytes(lv, tid):
    for k, p in L.packs(lv).items():
        for c in p.subchunks:
            if len(c.maindata) >= 4 and struct.unpack_from("<I", c.maindata, 0)[0] == tid:
                return k, c.maindata[4:], tuple(c.multidata)
    return None


def break_like_old_tools(path):
    """Shift Pack.LGT texture ids >= 200 by one (what c47spk's remap did after an insert at id 200) and lower the
    scene header's face count by 100 (c47_smooth_head's old count rule)."""
    tmp = path + ".stock"
    with zipfile.ZipFile(path) as zi, zipfile.ZipFile(tmp, "w") as zo:
        for info in zi.infolist():
            d = zi.read(info.filename)
            if info.filename.lower() == "pack.lgt":
                r = S.read_chunk(d)
                for c in reversed(r.subchunks):
                    if c.tag == S.tag("PALN"):
                        i = struct.unpack_from("<I", c.maindata, 0)[0]
                        if i >= 200: c.maindata = struct.pack("<I", i + 1) + c.maindata[4:]
                d = bytes(S.write_chunk(r, bytearray()))
            elif info.filename.lower() == "pack.spk":
                r = S.read_chunk(d)
                a, b = struct.unpack_from("<2I", r.maindata, 0)
                r.maindata = struct.pack("<2I", a, b - 100) + r.maindata[8:]
                d = bytes(S.write_chunk(r, bytearray()))
            zo.writestr(info, d)
    os.replace(tmp, path)


def main():
    stock = STOCK
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    checks = []
    def check(name, ok, detail=""):
        checks.append(ok); print("%-4s %s %s" % ("ok" if ok else "BAD", name, detail))

    # rotation encode / decode
    worst = 0.0
    for e in [(0, 0, 0), (0, 45, 0), (10, -120, 33), (-80, 170, -5), (0, 180, 0), (30, 0, -90)]:
        rows = L.euler_to_rows(*e)
        w = L.rot_words(rows)
        lv_rows = None
        # decode the words the same way get_rot does
        ws = struct.unpack("<4i", w); mc = [x / L.Q for x in ws]
        import math
        r2 = [mc[0], mc[1], math.copysign(math.sqrt(max(0, 1 - mc[0] ** 2 - mc[1] ** 2)), -1 if ws[0] & 1 else 1)]
        r1 = [mc[2], mc[3], math.copysign(math.sqrt(max(0, 1 - mc[2] ** 2 - mc[3] ** 2)), -1 if ws[2] & 1 else 1)]
        back = [L._cross(r1, r2), r1, r2]
        worst = max(worst, max(abs(back[i][j] - rows[i][j]) for i in range(3) for j in range(3)))
    check("rotation round trip", worst < 1e-5, "(max error %.2g)" % worst)

    dst, src, nname, dname, refused = build(OUT)
    check("deleting 47 refused (referenced)", refused)
    n_expected = len(L.open_level(BASE).objects) + 11 + 11 - 1
    L.save(dst, OUT, base=BASE)                    # raises SaveRefused if the gate finds anything
    check("saved through the gate", os.path.exists(OUT), "warnings: %s" % dst.lvl_warnings)
    if stock:
        break_like_old_tools(OUT)
    errs = C.validate(OUT, game_dir=FRESH)
    known = set(C.validate(BASE, game_dir=FRESH))
    errs = [e for e in errs if e not in known] or C.compare(BASE, OUT)
    check("gate on the saved file", not errs, "; ".join(errs[:3]))

    out = L.open_level(OUT); out.lvl_packs = None
    check("object count", len(out.objects) == n_expected, "%d (want %d)" % (len(out.objects), n_expected))
    sc = L.find_path(src, SCANNER)
    src_sub = L.subtree(src, sc)
    new = L.find_path(out, "Characters/" + nname)
    new_sub = L.subtree(out, new)
    same_mesh = same_tex = True; ntex = 0
    for a, b in zip(src_sub, new_sub):
        if a.name != b.name: same_mesh = False; break
        if not M.has_mesh(src, a): continue
        ma, mb = M.mesh_raw(src, a), M.mesh_raw(out, b)
        if (ma["verts"], ma["quads"], ma["tris"], ma["uv1"]) != (mb["verts"], mb["quads"], mb["tris"], mb["uv1"]): same_mesh = False
        fa = [struct.unpack_from("<6H", ma["ftx"], i * 12) for i in range(len(ma["ftx"]) // 12)]
        fb = [struct.unpack_from("<6H", mb["ftx"], i * 12) for i in range(len(mb["ftx"]) // 12)]
        for x, y in zip(fa, fb):
            for slot, mask in ((2, 0x30), (3, 0xC0)):
                if x[0] & mask and x[slot] not in (0, 0xFFFF) and not x[slot] & 0x8000:
                    ta, tb = tex_bytes(src, x[slot]), tex_bytes(out, y[slot]); ntex += 1
                    if ta is None or ta != tb: same_tex = False
    check("copied meshes equal the donor's", same_mesh and len(src_sub) == len(new_sub), "(%d objects)" % len(new_sub))
    check("copied textures + lightmaps equal the donor's", same_tex, "(%d face texture slots)" % ntex)
    e = L.rows_to_euler(L.get_rot(out, new))
    check("rotation saved", abs(e[1] - 45) < 0.01 and abs(e[0]) < 0.01 and abs(e[2]) < 0.01, "(%.3f %.3f %.3f)" % e)
    dup = L.find_path(out, "Characters/" + dname)
    check("duplicate lost its lamp only", dup is not None and len(L.subtree(out, dup)) == 10)
    ok = all(checks)
    print("level edit ops: %d/%d checks; %s" % (sum(checks), len(checks), "PASS" if ok else "FAIL"))
    try: os.remove(OUT)
    except OSError: pass
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
