def go(p,rs):
    b=open(p,"rb").read(); crlf=b"\r\n" in b; s=b.decode("utf-8").replace("\r\n","\n")
    for a,c in rs: assert s.count(a)==1,a; s=s.replace(a,c)
    open(p,"wb").write((s.replace("\n","\r\n") if crlf else s).encode())
go("plugins/c47menu/src/courses.rs",[("    if h == 0 || !ok(h, 0x50) { return 0; }\n    let it = u32at(h + 0x4c);\n    if !ok(it, 0xbd) { return 0; }\n","    let it = crate::checkpoint::hand_item(nv, h);\n    if !ok(it, 0xbd) { return 0; }\n")])
go("tools/run_statics.py",[('    "test_guards_045_static.py": ["build_mod.patch_level"],\n',''),
 ('    # build_mod.patch_level on C1_4, each with every script switch on (job R3: one after the other, so two builds of the\n    # same level never run at once; test_guards_045_static\'s temp files go to build/tmp)\n    "test_guards_045_static.py": ["build_mod.patch_level C1_4"],\n    "test_dock_alert_static.py": ["build_mod.patch_level C1_4"],\n',
  '    # build_mod.patch_level on C1_4 with every script switch on (job R3): never two builds of the same level at once\n    "test_guards_045_static.py": ["build_mod.patch_level"],\n    "test_dock_alert_static.py": ["build_mod.patch_level"],\n')])
