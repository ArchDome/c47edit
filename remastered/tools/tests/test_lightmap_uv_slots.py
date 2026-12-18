"""Static test (no game): no mesh in the built install writes its lightmap UVs where they don't belong.

The engine's level loader (EngineData, 2026-12-03) gives every face whose lightmap field (6-u16 face record, f[3]) is
nonzero 8 floats at its mesh's uv2 offset in the UV buffer (PUVC); for 0xFFFF ("default lightmap", every hi-res
weapon model) it WRITES 0,0 1,0 1,1 0,1 there. A mesh appended without that space (c47_transplant before the fix)
had the engine write past the UV buffer into the PEXC copy behind it - C1_1's briefing laptop crashed the game on
Ok (hitmandlc+0xf76e0: the chief negotiator's skin, PEXC offset 0, was overwritten) - or over the next mesh's UVs
(the C1_4 / C2_2 / C3_1 / C4_3 shop previews). c47mesh.uv2_overruns checks every mesh of every built level and
laptop: the slots stay inside the UV buffer and off every other mesh's UVs.
Also: the clean install passes (the rule matches the stock data), and a transplant into C1_1's hand-made laptop
(the M16A2 preview, rr_laptop_hires) passes.
"""
import glob, os, shutil, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import c47spk as S, c47mesh as M

def levels(root):
    out = []
    for z in sorted(glob.glob(os.path.join(root, "C*", "*.zip"))):
        if os.path.basename(z).startswith("rrtest_"): continue      # other tests' private level copies (gone mid-scan under run_all)
        try:
            if any(n.lower() == "pack.spk" for n in zipfile.ZipFile(z).namelist()): out.append(z)
        except zipfile.BadZipFile: pass
    return out

def scan(root, label):
    bad = {}
    for z in levels(root):
        b = M.uv2_overruns(S.Level(z))
        if b: bad[os.path.basename(z)] = b
    print("%s: %d levels / laptops, %s" % (label, len(levels(root)), "clean" if not bad else "OVERRUNS"))
    for k, v in bad.items(): print("   %s: %s" % (k, v[:3]))
    return not bad and bool(levels(root))

def main():
    import headless
    fresh = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
    if not os.path.isdir(fresh): fresh = r"J:\GameDev\C47\Hitman Codename 47 GOG FRESH"
    checks = {"the clean install": scan(fresh, "clean install"),
              "the built install": scan(headless.GAME, "built install (%s)" % headless.GAME)}
    hm = os.path.join(C47, "mod", "handmade", "C1_HongKong", "C1_1_Laptop.zip")
    if os.path.exists(hm):
        from rr_laptop_hires import add_hires
        work = tempfile.mkdtemp(prefix="uv2_", dir=os.path.join(C47, "build"))
        try:
            out = os.path.join(work, "C1_1_Laptop.zip")
            added = add_hires(hm, out, fresh, log=lambda m: None)
            checks["C1_1 laptop transplant adds the M16A2 preview"] = "RifleM16A2" in (added or [])
            checks["C1_1 laptop transplant: slots in place"] = bool(added) and not M.uv2_overruns(S.Level(out))
        finally:
            shutil.rmtree(work, ignore_errors=True)
    ok = all(checks.values())
    for k, v in checks.items(): print("  %-50s %s" % (k, "ok" if v else "FAIL"))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
