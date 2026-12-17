"""Static test (instant, no game): every game-facing plugin's module() only returns a game DLL once the Windows loader
has finished it (playtests 016 / 016b / 017 first-launch crash: c47gfx sysi read HitmanDlc's unbound import slot,
c47menu write faulted after VirtualProtect - Windows event log 1000, 2026-12-06; see test_first_launch.py).

Checks in plugins/<p>/src/lib.rs for c47menu, c47gfx, c47turn, c47hud:
  - loader_done() reads LDR_DATA_TABLE_ENTRY Flags (+0x34) bit 19 (0x8_0000, ProcessAttachCalled) or no entry point;
  - module() calls it before returning a non-.asi module;
  - c47gfx sysi() rejects an import slot value below 0x400000 (an unbound slot holds an RVA).
`--stock` = check main's sources (J:\\GameDev\\C47) instead: expected FAIL.   exit 0 = pass
"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))

def main():
    root = r"J:\GameDev\C47" if "--stock" in sys.argv else ROOT
    bad = []
    for p in ("c47menu", "c47gfx", "c47turn", "c47hud"):
        s = open(os.path.join(root, "plugins", p, "src", "lib.rs"), encoding="utf-8").read()
        okfn = re.search(r"fn loader_done\(e: \*const u8\) -> bool \{ rd32\(e\.add\(0x34\)\) & 0x8_0000 != 0", s)
        m = re.search(r"fn module\(name: &\[u8\]\)[^{]*\{(.*?)\n\}", s, re.S)
        used = m and "!loader_done(e)" in m.group(1) and 'ends_with(b".asi")' in m.group(1)
        print("%-8s loader_done %s, used in module() %s" % (p, bool(okfn), bool(used)))
        if not (okfn and used): bad.append(p)
    g = open(os.path.join(root, "plugins", "c47gfx", "src", "lib.rs"), encoding="utf-8").read()
    m = re.search(r"unsafe fn sysi\(\) -> usize \{(.*?)\n\}", g, re.S)
    sysi_ok = bool(m and "p < 0x0040_0000" in m.group(1))
    print("c47gfx sysi checks the import slot: %s" % sysi_ok)
    ok = not bad and sysi_ok
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
