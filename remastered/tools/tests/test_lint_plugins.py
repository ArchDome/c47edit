"""Static test (no game): tools/lint_plugins.py catches deliberately bad samples of every bug class it knows
(array too small for the longest table, duplicate ids, a lone percent in a %-formatted ini string, raw NUL bytes,
duplicate mod / tick calls, conflict markers, export names passed with a trailing \\0), stays quiet on good samples, and the real tree is clean.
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
# the real bug (options.rs, 2026-12-21): c47menu's export() wants the bare name, a b"...\\0" never matches
BAD_EXP = 'let a = export(module(b"x.dll"), b"Foo\\0");\nlet c = gfx_fn(b"c47gfx_preset\\0");\n'
GOOD_EXP = 'let a = export(module(b"x.dll"), b"Foo");\nlet c = gfx_fn(b"c47gfx_preset");\nlet d = export(k, b"Q\\0".split_last().unwrap().1);\n'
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
    res["export name with \\0 flagged (2)"] = len(L.check_export_nul("t.rs", BAD_EXP, True, {"gfx_fn"})) == 2
    res["bare export names quiet"] = L.check_export_nul("t.rs", GOOD_EXP, True, {"gfx_fn"}) == []
    res["NUL-stripping crate quiet"] = L.check_export_nul("t.rs", BAD_EXP, False, {"gfx_fn"}) == []
    res["c47menu: bare, gfx_fn a wrapper"] = L.crate_conventions("plugins/c47menu/src/options.rs")[0] and \
        "gfx_fn" in L.crate_conventions("plugins/c47menu/src/options.rs")[1]
    res["conflict markers flagged (3)"] = len(L.check_markers("t.rs", BAD_MARK)) == 3
    # j. a call hidden at the end of a comment (playtest.rs GetCursorInfo, 3ba83a77 .. a3-hunt 12-24): flagged; a
    # whole-line comment that quotes code, a doc comment, a // inside a string and plain prose stay quiet
    bad_c = ("    let mut ci = [0u32; 6]; ci[0] = 20;   // size 20 core::mem::transmute::<usize, FnFlCursor>(f[2])(ci.as_mut_ptr());\n"
             "    let a = 1; // was: X.store(now, SeqCst);\n")
    good_c = ("    // core::mem::transmute::<FnX>(f)(a);\n/// put32(p, 1);\nlet s = \"//x put32(a, 1);\";\n"
              "    let x = 2; // stored as now.max(1) (Q55)\n")
    res["call inside an end-of-line comment flagged (2)"] = len(L.check_code_in_comment("t.rs", bad_c)) == 2
    res["comments that only quote code quiet"] = L.check_code_in_comment("t.rs", good_c) == []
    a = {"plugins/a/src/x.rs": "// hook at 0x0fdb_1234: write\nlet s = 0xfd9b030; // patch\n",
         "plugins/b/src/y.rs": "unsafe { write(0xfdb1234 as *mut u8, patch) }\nlet t = 0xfd9b030; // patch chained\n"}
    new, known = L.check_patch_collisions(a)
    res["patch collision found, chained one allowed"] = len(new) == 1 and "0xfdb1234" in new[0] and known == []
    # Q55: a stamp of the current tick | 1 (flagged), not now.max(1), a deadline | 1, a comment or another name
    bad = "X.store(now as usize | 1, SeqCst);\nLOOK_AT = now | 1;\nP.store(t() as usize | 1, S);\nTr { rel: t | 1 };\n"
    good = ("X.store(now.max(1) as usize, SeqCst);\nU.store(now.wrapping_add(150) as usize | 1, S);\n"
            "let h = h | 1;\nA = 3; // was now | 1\n")
    res["tick | 1 stamps flagged (4)"] = len(L.check_tick_stamps("t.rs", bad)) == 4
    res["max(1), deadlines, comments quiet"] = L.check_tick_stamps("t.rs", good) == []
    res["real tree clean"] = L.lint() == []
    for k, v in res.items(): print("%-36s %s" % (k, "ok" if v else "FAIL"))
    if not res["real tree clean"]:
        for p in L.lint(): print("  ", p)
    ok = all(res.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
