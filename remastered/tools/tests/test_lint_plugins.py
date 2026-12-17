"""Static test (no game): tools/lint_plugins.py catches deliberately bad samples of every bug class it knows
(array too small for the longest table, duplicate ids, a lone percent in a %-formatted ini string, raw NUL bytes,
duplicate mod / tick calls, conflict markers), stays quiet on good samples, and the real tree is clean.
Time: under 3 s."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import lint_plugins as L

BAD_ARRAY = "const PAGE_MOD: [Opt; 17] = [x];\nstatic mut PG_IDX: [usize; 16] = [0; 16];\n"
GOOD_ARRAY = "const PAGE_MOD: [Opt; 17] = [x];\nstatic mut PG_IDX: [usize; 24] = [0; 24];\n"
BAD_IDS = "const L_A: u8 = 10; const L_B: u8 = 11; const L_C: u8 = 10;\nconst R_X: usize = 4; const R_Y: usize = 4;\n"
GOOD_IDS = "const L_A: u8 = 10; const L_B: u8 = 11;\nconst R_X: usize = 4; const R_Y: usize = 5;\n"
# the real bug: a lone percent in an ini comment, string %-formatted with one argument
BAD_PCT = 'x = "[Noise]\\n; (30 % at the edge)\\nEnabled=%d\\n" % on("noise")\n'
GOOD_PCT = 'x = "[Noise]\\n; (30 %% at the edge)\\nEnabled=%d\\n" % on("noise")\ny = "%s=%d" % (a, b)\n'
BAD_DUP = "mod menu;\nmod laptop;\nmod menu;\nfn f() { fp3_tick(t()); ca_tick(); lean_tick(); fp3_tick(t()); }\n"
GOOD_DUP = "mod menu;\nmod laptop;\nfn f() { fp3_tick(t()); ca_tick(); lean_tick(); }\n"
BAD_MARK = "fn a() {}\n<<<<<<< HEAD\nx\n=======\ny\n>>>>>>> branch\n"

def main():
    res = {}
    res["array too small flagged"] = len(L.check_array_sizes("t.rs", BAD_ARRAY)) == 1
    res["array ok quiet"] = L.check_array_sizes("t.rs", GOOD_ARRAY) == []
    res["duplicate L_/R_ ids flagged (2)"] = len(L.check_duplicate_ids("options.rs", BAD_IDS)) == 2
    res["unique ids quiet"] = L.check_duplicate_ids("options.rs", GOOD_IDS) == []
    res["lone percent flagged"] = len(L.check_percent("tools/build_mod.py", BAD_PCT)) == 1
    res["percent before a letter flagged"] = len(L.check_percent("tools/build_mod.py", 'x = "a 10% wider\\nE=%d\\n" % on("n")\n')) == 1
    res["doubled percent quiet"] = L.check_percent("tools/build_mod.py", GOOD_PCT) == []
    res["NUL flagged"] = len(L.check_nul("t.rs", b'let a = b"x\x00";\nlet b = b"y\x00";\n')) == 2
    res["no NUL quiet"] = L.check_nul("t.rs", b'let a = b"x\\0";\n') == []
    res["duplicate mod + call flagged (2)"] = len(L.check_duplicates("lib.rs", BAD_DUP)) == 2
    res["unique mods quiet"] = L.check_duplicates("lib.rs", GOOD_DUP) == []
    res["conflict markers flagged (3)"] = len(L.check_markers("t.rs", BAD_MARK)) == 3
    a = {"plugins/a/src/x.rs": "// hook at 0x0fdb_1234: write\nlet s = 0xfd9b030; // patch\n",
         "plugins/b/src/y.rs": "unsafe { write(0xfdb1234 as *mut u8, patch) }\nlet t = 0xfd9b030; // patch chained\n"}
    new, known = L.check_patch_collisions(a)
    res["patch collision found, chained one allowed"] = len(new) == 1 and "0xfdb1234" in new[0] and known == []
    res["real tree clean"] = L.lint() == []
    for k, v in res.items(): print("%-36s %s" % (k, "ok" if v else "FAIL"))
    if not res["real tree clean"]:
        for p in L.lint(): print("  ", p)
    ok = all(res.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
